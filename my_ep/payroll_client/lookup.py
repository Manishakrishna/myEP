from pathlib import Path
import yaml

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent


with open(f'{get_project_root_path()}/config.yaml') as fp:
    config = yaml.safe_load(fp)


tgt_schema = config['TGT_SCHEMA']
ep_analytics_schema = config['EP_ANALYTICS_SCHEMA']
ep_canada_schema = config['EP_CANADA_SCHEMA']

ep_analytics_client_tab = config['EP_ANALYTICS_CLIENT_TAB']
ep_canada_client_tab = config['EP_CANADA_CLIENT_TAB']
master_region_country_descriptions_tab = config['MASTER_REGION_COUNTRY_DESCRIPTIONS_TAB']



def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent.parent.parent


with open(f'{get_project_root_path()}/config/config_timeinterval.yaml') as fp:
    config_timinterval = yaml.safe_load(fp)

time_zone = config_timinterval['TIME_ZONE']
interval = config_timinterval['MY_EP_INTERVAL']

SELECT_QUERY_USA = f"""
    SELECT 
        TRIM(CAST(c.client_id AS VARCHAR(15))) AS Payroll_Client_id,
        TRIM(REPLACE(c.Production_Name, '"', ' ')) AS client_name,
        TRIM(REPLACE(c.Production_company_Name, '"', ' ')) AS Production_Company_Name,
        TRIM(c.business_Type) AS Client_Type_Code,
        CASE 
            WHEN c.business_Type = 'CM' THEN 'Commercial'
            WHEN c.business_Type = 'CS' THEN 'Casting'
            WHEN c.business_Type = 'MS' THEN 'Music'
            WHEN c.business_Type = 'PP' THEN 'Production'
            WHEN c.business_Type = 'RS' THEN 'Residuals'
            ELSE 'Unknown'
        END AS Client_Type_Description,
        TRIM(REPLACE(c.client_address1, '''', ' ')) AS Client_Address_line_1,
        TRIM(COALESCE(REPLACE(c.client_address2, '''', ' '), '')) AS Client_Address_line_2,
        TRIM(COALESCE(REPLACE(REPLACE(c.client_address3, '''', ' '), ',', ' '), '')) AS Client_Address_line_3,
        TRIM(REPLACE(REPLACE(c.client_City, '''', ' '), ',', ' ')) AS Client_Address_City,
        SUBSTR(TRIM(c.client_state), 1, 10) AS Client_address_Province, -- In prod its code not a name. 
        TRIM(REPLACE(REPLACE(c.client_postal_Code, '''', ''), ',', '.')) AS Client_address_postal_code,
        TRIM(mrcd.country_alt_name) AS Client_Address_Country_Code,
        TRIM(COALESCE(REPLACE(REPLACE(c.payroll_email, '"', '.'), ',', '.'), '')) AS Client_email,
        TRIM(COALESCE(REPLACE(REPLACE(c.payroll_Phone, '"', '.'), ',', '.'), '')) AS Client_Office_Phone,
        CASE
            WHEN c.payroll_source = 'EP USA' THEN 'EP'
            ELSE c.payroll_source
        END AS primary_src_system,
        TIMEZONE('UTC'::TEXT, NOW()) AS change_ts
    FROM {ep_analytics_schema}.{ep_analytics_client_tab} c
    left join(select distinct country_alt_name,country_description
       from {ep_analytics_schema}.{master_region_country_descriptions_tab}) mrcd
       on c.client_country = trim(mrcd.country_description)
    WHERE c.change_ts > CURRENT_TIMESTAMP AT TIME ZONE '{time_zone}' - INTERVAL '{interval}'
        AND c.Production_name NOT LIKE 'DO NOT USE%'
        and trim(c.payroll_source)='EP USA'
;
"""
# print(SELECT_QUERY_USA)

SELECT_QUERY_CANADA = f"""
    SELECT 
        TRIM(CAST(c.Client_id AS VARCHAR(15))) AS Payroll_Client_id,
        TRIM(REPLACE(c.Prod_Name, '"', ' ')) AS client_name,
        TRIM(REPLACE(c.Prod_co_Name, '"', ' ')) AS Production_Company_Name,
        TRIM(c.Client_Type) AS Client_Type_Code, 
        TRIM(c.Client_Type_Desc) AS Client_Type_Description,
        TRIM(REPLACE(c.Billto_Addr1, '''', ' ')) AS Client_Address_line_1,
        TRIM(COALESCE(REPLACE(c.Billto_Addr2, '''', ' '), '')) AS Client_Address_line_2,
        TRIM(COALESCE(REPLACE(REPLACE(c.Billto_Addr3, '''', ' '), ',', ' '), '')) AS Client_Address_line_3,
        TRIM(REPLACE(REPLACE(c.Billto_City, '''', ' '), ',', ' ')) AS Client_Address_City,
        TRIM(c.Billto_Region_id) AS Client_address_Province,
        TRIM(REPLACE(REPLACE(c.Billto_postal_Code, '''', ''), ',', '.')) AS Client_address_postal_code,
        TRIM(mrcd.country_alt_name) AS Client_Address_Country_Code,
        TRIM(COALESCE(REPLACE(REPLACE(c.Billto_EMAIL, '"', '.'), ',', '.'), '')) AS Client_email,
        TRIM(COALESCE(REPLACE(REPLACE(c.Billto_Phone, '"', '.'), ',', '.'), '')) AS Client_Office_Phone,
        c.primary_src_system,
        TIMEZONE('UTC'::TEXT, NOW()) AS change_ts
    FROM {ep_canada_schema}.{ep_canada_client_tab} c
    left join(select distinct country_alt_name,trim(region_alt_nam) as region_alt_nam,country_id
       from {ep_analytics_schema}.{master_region_country_descriptions_tab}) mrcd
       on c.billto_region_id = mrcd.region_alt_nam
       and c.billto_country_id = mrcd.country_id::varchar
    WHERE c.change_ts > current_date --CURRENT_TIMESTAMP AT TIME ZONE '{time_zone}' - INTERVAL '{interval}'
    and trim(c.primary_src_system)='EPCN'
;
"""

# print(SELECT_QUERY_CANADA)
