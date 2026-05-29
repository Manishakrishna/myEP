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
isam_schema = config['ISAM_SCHEMA']

ep_analytics_employee_tab = config['EP_ANALYTICS_EMPLOYEE_TAB']
isam_prm_tab = config['ISAM_PRM_TAB']
ep_canada_employee_tab = config['EP_CANADA_EMPLOYEE_TAB']
ep_analytics_master_region_country_descriptions_tab= config['EP_ANALYTICS_MASTER_REGION_COUNTRY_DESC_TAB']
ep_canada_emp_address_tab = config['EP_CANADA_EMP_ADDRESS_TAB']
ep_canada_ee_corp_tab = config['EP_CANADA_EE_CORP_TAB']

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent.parent.parent


with open(f'{get_project_root_path()}/config/config_timeinterval.yaml') as fp:
    config_timinterval = yaml.safe_load(fp)

time_zone = config_timinterval['TIME_ZONE']
interval = config_timinterval['MY_EP_INTERVAL']

SELECT_QUERY_USA = f"""
WITH emp_type AS (
    SELECT * FROM (
        SELECT 1 AS emp_type_id, 'CORP' AS emp_type_code, 'Corporation' AS description
        UNION
        SELECT 2 AS emp_type_id, 'BENE' AS emp_type_code, 'Beneficiary' AS description
        UNION
        SELECT 3 AS emp_type_id, 'REG' AS emp_type_code, 'Regular Employee' AS description
    ) x
)
SELECT
        REPLACE(SUBSTR(COALESCE(e.payroll_employee_id, '0000'), 1, 4), '.', '0')::INTEGER AS Prt_co_id,
        TRIM(SUBSTR(e.payroll_employee_id, 6, 20)) AS pwe_employee_id,
        TRIM(COALESCE(e.First_Name, '')) AS PWE_FIRST_NAME,
        TRIM(COALESCE(e.middle_Name, '')) AS PWE_middle_Name,
        TRIM(COALESCE(e.Last_Name, '')) AS PWE_Last_Name,
        '' AS PWE_Name_Prefix,
        '' AS PWE_Name_Suffix,
        TRIM(COALESCE(e.resident_address_1, '')) AS pwe_Address_Line_1,
        TRIM(COALESCE(e.resident_address_2, '')) AS pwe_Address_Line_2,
        TRIM(COALESCE(e.resident_address_3, '')) AS pwe_Address_Line_3,
        TRIM(COALESCE(e.resident_city, '')) AS pwe_Address_City,
        TRIM(COALESCE(e.resident_State_code, '')) AS pwe_Address_Province,
        TRIM(COALESCE(e.resident_Postal_Code, '')) AS pwe_Address_Postal_Code,
        TRIM(COALESCE(e.resident_country_code, '')) AS pwe_Address_Country_Code,
        CASE 
            WHEN UPPER(e.employee_type) = UPPER('Corporation') THEN 'CORP'
            WHEN UPPER(e.employee_type) = UPPER('Beneficiary') THEN 'BENE'
            ELSE 'REG'
        END AS pwe_Type_code,
        TRIM(COALESCE(e.employee_type, '')) AS pwe_type_description,
        CASE 
            WHEN et.emp_type_id = 2 THEN TRIM(COALESCE(e.ssn, '')) 
            ELSE '' 
        END AS Bene_Tax_Id,
        CASE 
            WHEN et.Emp_Type_Id = 2 THEN TRIM(COALESCE(First_Name, '')) || ' ' || TRIM(COALESCE(middle_Name, '')) || ' ' || TRIM(COALESCE(Last_Name, ''))
            ELSE '' 
        END AS Bene_Name,
        TRIM(COALESCE(e.corporation_fein, '')) AS Corp_fein_Id,
        TRIM(COALESCE(p.corp_name, '')) AS Corp_name,
        TRIM(COALESCE(e.email, '')) AS PWE_EMAIL,
        TRIM(COALESCE(e.phone, '')) AS PWE_HOME_PHONE,
        '' AS PWE_Mobile_Phone,
        '' AS PWE_Facebook_Account,
        '' AS PWE_Twitter_Account,
        'EP' AS primary_src_system,
timezone('UTC'::text, now()) as change_ts
    FROM {ep_analytics_schema}.{ep_analytics_employee_tab} e
    JOIN emp_type et ON UPPER(et.description) = UPPER(e.employee_Type)
    join (select corp_name, LPAD(group_no::varchar , 4, '0') || '-' || emp_id as payroll_emp_id 
        from {isam_schema}.{isam_prm_tab}) p 
    	on e.payroll_employee_id  = p.payroll_emp_id
    WHERE e.change_ts >= CURRENT_TIMESTAMP AT TIME ZONE '{time_zone}' - INTERVAL '{interval}'
        AND TRIM(SUBSTR(e.payroll_employee_id, 6, 20)) <> ''
;
"""
# print(SELECT_QUERY_USA)

SELECT_QUERY_CANADA = f"""
WITH emp_type AS (
    SELECT * FROM (
        SELECT 1 AS emp_type_id, 'CORP' AS emp_type_code, 'Corporation' AS description
        UNION
        SELECT 2 AS emp_type_id, 'BENE' AS emp_type_code, 'Beneficiary' AS description
        UNION
        SELECT 3 AS emp_type_id, 'REG' AS emp_type_code, 'Regular Employee' AS description
    ) x
)
    SELECT
        xe.ep_group_no AS Prt_co_id,
        xe.ep_emp_id AS pwe_employee_id,
        TRIM(COALESCE(xe.first_name, '')) AS PWE_FIRST_NAME,
        TRIM(COALESCE(xe.middle_Name, '')) AS PWE_middle_Name,
        TRIM(COALESCE(xe.Last_Name, '')) AS PWE_Last_Name,
        '' AS PWE_Name_Prefix,
        '' AS PWE_Name_Suffix,
        TRIM(COALESCE(xea.addr1, '')) AS pwe_Address_Line_1,
        TRIM(COALESCE(xea.addr2, '')) AS pwe_Address_Line_2,
        TRIM(COALESCE(xea.addr3, '')) AS pwe_Address_Line_3,
        TRIM(COALESCE(xea.city, '')) AS pwe_Address_City,
        TRIM(COALESCE(xea.region_code, '')) AS pwe_Address_Province,
        TRIM(COALESCE(xea.Postal_Code, '')) AS pwe_Address_Postal_Code,
        TRIM(COALESCE(mrcd.country_alt_name, '')) AS pwe_Address_Country_Code,
        TRIM(et.emp_type_code) AS pwe_Type_code,
        TRIM(COALESCE(et.description, '')) AS pwe_type_description,
        CASE 
            WHEN et.emp_type_id = 2 THEN TRIM(COALESCE(xe.soc_sec_number, '')) 
            ELSE '' 
        END AS Bene_Tax_Id,
        CASE 
            WHEN et.Emp_Type_Id = 2 THEN TRIM(COALESCE(xe.First_Name, '')) || ' ' || TRIM(COALESCE(xe.middle_Name, '')) || ' ' || TRIM(COALESCE(xe.Last_Name, ''))
            ELSE '' 
        END AS Bene_Name,
        TRIM(COALESCE(xe.ee_corp_tax_id, '')) AS Corp_fein_Id,
        TRIM(COALESCE(xec.Corp_Name, '')) AS Corp_name,
        TRIM(COALESCE(xe.email, '')) AS PWE_EMAIL,
        TRIM(COALESCE(xe.phone_number, '')) AS PWE_HOME_PHONE,
        '' AS PWE_Mobile_Phone,
        '' AS PWE_Facebook_Account,
        '' AS PWE_Twitter_Account,
        xe.primary_src_system,
timezone('UTC'::text, now()) as change_ts
    FROM {ep_canada_schema}.{ep_canada_employee_tab} xe
    LEFT JOIN emp_type et ON xe.emp_type = emp_type_id
    LEFT JOIN {ep_canada_schema}.{ep_canada_emp_address_tab} xea ON xea.employee_id = xe.employee_id AND xea.primary_src_system = xe.primary_src_system
    LEFT JOIN {ep_canada_schema}.{ep_canada_ee_corp_tab} xec ON xec.ee_corp_id = xe.ee_corp_id AND xec.primary_src_system = xe.primary_src_system
    LEFT JOIN (
        SELECT DISTINCT country_id, country_alt_name
        FROM {ep_analytics_schema}.{ep_analytics_master_region_country_descriptions_tab}
    ) mrcd ON xea.country_id = mrcd.country_id
    WHERE xe.change_ts > current_date --CURRENT_TIMESTAMP AT TIME ZONE '{time_zone}' - INTERVAL '{interval}'
;
"""

# print(SELECT_QUERY_CANADA)
