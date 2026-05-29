from pathlib import Path
import yaml

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent


with open(f'{get_project_root_path()}/config.yaml') as fp:
    config = yaml.safe_load(fp)


tgt_schema = config['TGT_SCHEMA']
isam_schema = config['ISAM_SCHEMA']
ep_analytics_schema = config['EP_ANALYTICS_SCHEMA']


ep_analytics_employer_tab = config['EP_ANALYTICS_EMPLOYER_TAB']
isam_prtnam_tab = config['ISAM_PRTNAM_TAB']


def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent.parent.parent


with open(f'{get_project_root_path()}/config/config_timeinterval.yaml') as fp:
    config_timinterval = yaml.safe_load(fp)

time_zone = config_timinterval['TIME_ZONE']
interval = config_timinterval['MY_EP_INTERVAL']

SELECT_QUERY = f"""
SELECT 
    SUBSTR(rf.fid, 6, 15) AS fid_id,
    TRIM(rf.dba_name) AS fid_name,
    '' AS fid_description,
    TRIM(rf.fid_company_fein) AS fid_fein,
    TRIM(rf.fid_company_name) AS fid_legal_name,
    TRIM(p.fid_acronym) AS fid_dba_name,
    CAST(rf.parent_company_id AS VARCHAR(10)) AS parent_company_id,
    rf.parent_company_name AS parent_company_name,
    TRIM(COALESCE(rf.Address1, '')) AS employer_address_line_1,
    TRIM(COALESCE(rf.Address2, '')) AS employer_address_line_2,
    TRIM(COALESCE(rf.Address3, '')) AS employer_address_line_3,
    TRIM(rf.City) AS employer_address_city,
    TRIM(rf.State) AS employer_address_province,
    TRIM(rf.postal_code) AS employer_address_postal_code,
    CASE 
        WHEN TRIM(rf.Country) = 'United Kingdom' THEN 'UK'
        ELSE TRIM(rf.Country) 
    END AS employer_address_country_code,
    '' AS employer_email,
    '' AS employer_office_phone,
    CASE 
        WHEN rf.payroll_source = 'EP USA' THEN 'EP'
        WHEN rf.payroll_source = 'EP CANADA' THEN 'EPCN'
        ELSE rf.payroll_source 
    END AS primary_src_system,
timezone('UTC'::text, now()) as change_ts
FROM 
    {ep_analytics_schema}.{ep_analytics_employer_tab} rf 
LEFT JOIN (
    SELECT 
        LPAD(group_no::VARCHAR, 4, '0') || '-' || fid_co_no AS fid, fid_acronym  
    FROM {isam_schema}.{isam_prtnam_tab} 
    WHERE site = 'CA') p 
        ON rf.fid = p.fid
WHERE 
    rf.change_ts > CURRENT_TIMESTAMP AT TIME ZONE '{time_zone}' - INTERVAL '{interval}';
"""
#print(SELECT_QUERY)
