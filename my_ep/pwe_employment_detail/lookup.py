from pathlib import Path
import yaml

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent


with open(f'{get_project_root_path()}/config.yaml') as fp:
    config = yaml.safe_load(fp)


tgt_schema = config['TGT_SCHEMA']
tgt_table = config['TGT_TABLE']

ep_analytics_schema = config['EP_ANALYTICS_SCHEMA']
ep_canada_schema = config['EP_CANADA_SCHEMA']


ep_analytics_employer_tab = config['EP_ANALYTICS_EMPLOYER_TAB']
ep_analytics_client_tab = config['EP_ANALYTICS_CLIENT_TAB']
ep_analytics_employment_tab = config['EP_ANALYTICS_EMPLOYMENT_TAB']
ep_analytics_employee_tab = config['EP_ANALYTICS_EMPLOYEE_TAB']


def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent.parent.parent


with open(f'{get_project_root_path()}/config/config_timeinterval.yaml') as fp:
    config_timinterval = yaml.safe_load(fp)

time_zone = config_timinterval['TIME_ZONE']
interval = config_timinterval['MY_EP_INTERVAL']

SELECT_QUERY = f"""SELECT DISTINCT
    TRIM(COALESCE(esm.client_id, '0')) AS CLIENT_ID, 
    TRIM(COALESCE(c.production_Name, '')) AS CLIENT_NAME, 
    SUBSTR(TRIM(COALESCE(e.payroll_Employee_Id, '')), 6, 20) AS payroll_Employee_Id, 
    REPLACE(TRIM(COALESCE(e.First_Name, '')) || ' ' || TRIM(COALESCE(e.Middle_Name, '')) || ' ' || TRIM(COALESCE(e.Last_Name, '')), '''', ' ') AS Employee_Name,
    SUBSTR(TRIM(COALESCE(esm.fid, '0000-00000')), 6, 20) AS fid_id,
    TRIM(COALESCE(f.fid_company_name, '')) AS Fid_Name,
    TRIM(SUBSTR(COALESCE(esm.fid, '0000'), 1, 4)) AS Parent_Company_Id,
    f.parent_company_name AS Parent_Company_Name,
    TRIM(REPLACE(COALESCE(REPLACE(c.production_company_Name, ',', ''), ''), '''', ' ')) AS Production_Company_Name,
    TRIM(COALESCE(esm.affiliation, '')) AS affiliation_code,
    TRIM(REPLACE(COALESCE(esm.affiliation_description, ''), '''', ' ')) AS Affiliation_Description,
    TRIM(COALESCE(esm.local, '')) AS union_Local_id, 
    TRIM(REPLACE(COALESCE(esm.local_description, ''), '''', ' ')) AS union_local_name,
    COALESCE(CASE WHEN SUBSTR(esm.master_occupation_code_job_title, 1, 1) >= ' ' THEN esm.master_occupation_code_job_title ELSE NULL END, '') AS Job_Title,
    TRIM(COALESCE(esm.occupation_code, '')) AS occ_Code,
    TRIM(REPLACE(COALESCE(occupation_code_Job_Title, ''), '''', ' ')) AS occ_Description, 
    COALESCE(esm.hire_Date, '1900-01-01'::TIMESTAMP) AS Employment_Start_date,
    COALESCE(esm.termination_date, '2050-01-01'::TIMESTAMP) AS Employment_End_date, 
    COALESCE(esm.termination_date, '2050-01-01'::TIMESTAMP) AS Termination_Date,
    '' AS Termination_Code,    
    TRIM(COALESCE(esm.termination_reason, '')) AS Termination_Description, 
    'EP' AS primary_src_system,
timezone('UTC'::text, now()) as change_ts
FROM {ep_analytics_schema}.{ep_analytics_employment_tab} esm  
JOIN {ep_analytics_schema}.{ep_analytics_client_tab} c
    ON esm.client_id = c.client_id 
JOIN {ep_analytics_schema}.{ep_analytics_employee_tab} e
    ON esm.payroll_employee_id = e.payroll_employee_id  
JOIN {ep_analytics_schema}.{ep_analytics_employer_tab} f
    ON f.fid = esm.fid 
WHERE esm.change_ts > CURRENT_TIMESTAMP AT TIME ZONE '{time_zone}' - INTERVAL '{interval}';
 """

# print(SELECT_QUERY)
