from pathlib import Path
import yaml

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent

with open(f'{get_project_root_path()}/config.yaml') as fp:
    config = yaml.safe_load(fp)

tgt_schema = config['TGT_SCHEMA']
tgt_table = config['TGT_TABLE']
pwe_employment_detail_tab = config['PP_PWE_EMPLOYMENT_DETAIL_TAB']
pwe_demograpic_tab = config['PP_PWE_DMOGRAPHIC_TAB']
pwe_employer_tab = config['PP_PWE_EMPLOYER_TAB']
payroll_client_tab = config['PP_PAYROLL_CLIENT_TAB']


def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent.parent.parent.parent

with open(f'{get_project_root_path()}/config/config_timeinterval.yaml') as fp:
    config_timinterval = yaml.safe_load(fp)

time_zone = config_timinterval['TIME_ZONE']
interval = config_timinterval['MY_EP_INTERVAL']


PWE_DEMOGRAPHIC_KEY_UPDATE = f"""UPDATE {tgt_schema}.{tgt_table} cs
   SET
        pwe_demographic_key = e.pwe_demographic_key                               
        ,change_ts = timezone('UTC'::text, now())
    from (select pwe_employee_id,pwe_demographic_key 
            from {tgt_schema}.{pwe_demograpic_tab})e  
        where trim(cs.pwe_employee_id) = trim(e.pwe_employee_id) 
            and trim(cs.primary_src_system)=trim(e.primary_src_system)
            and cs.pwe_demographic_key is NULL
              and cs.change_ts > current_timestamp at time zone '{time_zone}' - interval '{interval}'
;
            """
# print(PWE_DEMOGRAPHIC_KEY_UPDATE)


PWE_EMPLOYMENT_DETAIL_KEY_UPDATE = f"""UPDATE {tgt_schema}.{tgt_table} cs
   SET
        pwe_employment_detail_key = emd.pwe_employment_detail_key
        ,change_ts = timezone('UTC'::text, now())
    from (select parent_company_id,fid_id,client_id,payroll_employee_id
                ,affiliation_code,union_local_id,primary_src_system,pwe_employment_detail_key
                from {tgt_schema}.{pwe_employment_detail_tab}) emd
    where (cs.prt_co_id || cs.fid_id || cs.client_id || cs.pwe_employee_id ||cs.affiliation_code ||cs.union_local_id ||cs.primary_src_system)
      = (emd.parent_company_id ||emd.fid_id ||emd.client_id ||emd.payroll_employee_id ||emd.affiliation_code ||emd.union_local_id ||emd.primary_src_system )
            and cs.pwe_employment_detail_key is NULL
            and cs.change_ts > current_timestamp at time zone '{time_zone}' - interval '{interval}'
    ;"""
# print(PWE_EMPLOYMENT_DETAIL_KEY_UPDATE)


PWE_EMPLOYER_KEY_UPDATE =f"""UPDATE {tgt_schema}.{tgt_table} cs
   SET
        pwe_employer_key = er.pwe_employer_key
        ,change_ts = timezone('UTC'::text, now())
    from {tgt_schema}.{pwe_employer_tab} er
     where cs.prt_co_id || cs.fid_id  = er.parent_company_id || er.fid_id 
     and trim(cs.primary_src_system)=trim(er.primary_src_system)
     and cs.pwe_employer_key is NULL
	and cs.change_ts > current_timestamp at time zone '{time_zone}' - interval '{interval}'
   ; """
# print(PWE_EMPLOYER_KEY_UPDATE)


PWE_PAYROLL_CLIENT_KEY_UPDATE = f"""UPDATE {tgt_schema}.{tgt_table} cs
   SET
        payroll_client_key = c.payroll_client_key
        ,change_ts = timezone('UTC'::text, now())
    from {tgt_schema}.{payroll_client_tab} c
      where cs.client_id  = c.payroll_client_id 
            and trim(cs.primary_src_system)=trim(c.primary_src_system)
            and cs.payroll_client_key is NULL
            and cs.change_ts > current_timestamp at time zone '{time_zone}' - interval '{interval}'
    ;"""
# print(PWE_PAYROLL_CLIENT_KEY_UPDATE)



# KEYS_UPDATE_QUERY = f"""select cs.pwe_check_id
# ,e.pwe_demographic_key as pwe_demographic_key
# ,emd.pwe_employment_detail_key as pwe_employment_detail_key
# ,er.pwe_employer_key as pwe_employer_key
# ,c.payroll_client_key as payroll_client_key
# ,current_timestamp as change_ts
# from {tgt_schema}.{tgt_table} cs
# left join (select pwe_employee_id,pwe_demographic_key
#             from {tgt_schema}.{pwe_demograpic_tab})e
#     on trim(cs.pwe_employee_id) = trim(e.pwe_employee_id)
# left join (select parent_company_id,fid_id,client_id,payroll_employee_id
#                 ,affiliation_code,union_local_id,primary_src_system,pwe_employment_detail_key
#                 from {tgt_schema}.{pwe_employment_detail_tab}) emd
#     on (cs.prt_co_id || cs.fid_id || cs.client_id || cs.pwe_employee_id ||cs.affiliation_code ||cs.union_local_id ||cs.primary_src_system)
#       = (emd.parent_company_id ||emd.fid_id ||emd.client_id ||emd.payroll_employee_id ||emd.affiliation_code ||emd.union_local_id ||emd.primary_src_system )
# left join {tgt_schema}.{pwe_employer_tab} er
#      on cs.prt_co_id || cs.fid_id  = er.parent_company_id || er.fid_id
# left join {tgt_schema}.{payroll_client_tab} c
#     on cs.client_id  = c.payroll_client_id
# where cs.change_ts > current_timestamp at time zone '{time_zone}' - interval '{interval}'
# and (cs.payroll_client_key is NULL or cs.pwe_employer_key is NULL or cs.pwe_employment_detail_key is NULL or cs.pwe_demographic_key is NULL)
# ;
# """
# print(KEYS_UPDATE_QUERY)


KEYS_UPDATE_QUERY= f"""WITH joined_data AS (
    SELECT 
        cs.pwe_check_id,
        e.pwe_demographic_key,
        emd.pwe_employment_detail_key,
        er.pwe_employer_key,
        c.payroll_client_key
    FROM {tgt_schema}.{tgt_table} cs
    LEFT JOIN {tgt_schema}.{pwe_demograpic_tab} e  
        ON trim(cs.pwe_employee_id) = trim(e.pwe_employee_id) 
        and trim(cs.primary_src_system)=trim(e.primary_src_system)
    LEFT JOIN {tgt_schema}.{pwe_employment_detail_tab} emd
        ON (cs.prt_co_id || cs.fid_id || cs.client_id || cs.pwe_employee_id || cs.affiliation_code || cs.union_local_id || cs.primary_src_system)
           = (emd.parent_company_id || emd.fid_id || emd.client_id || emd.payroll_employee_id || emd.affiliation_code || emd.union_local_id || emd.primary_src_system)
    LEFT JOIN {tgt_schema}.{pwe_employer_tab} er
        ON cs.prt_co_id || cs.fid_id = er.parent_company_id || er.fid_id 
        and trim(cs.primary_src_system)=trim(er.primary_src_system)
    LEFT JOIN {tgt_schema}.{payroll_client_tab} c
        ON cs.client_id = c.payroll_client_id 
        and trim(cs.primary_src_system)=trim(c.primary_src_system)
    WHERE cs.change_ts > current_timestamp at time zone '{time_zone}' - interval '{interval}'
      AND (cs.payroll_client_key IS NULL OR cs.pwe_employer_key IS NULL OR 
          cs.pwe_employment_detail_key IS NULL OR cs.pwe_demographic_key IS NULL)
)
UPDATE {tgt_schema}.{tgt_table} cs
SET 
    pwe_demographic_key = jd.pwe_demographic_key,
    pwe_employment_detail_key = jd.pwe_employment_detail_key,
    pwe_employer_key = jd.pwe_employer_key,
    payroll_client_key = jd.payroll_client_key
    --change_ts = timezone('UTC'::text, now())
FROM joined_data jd
WHERE cs.pwe_check_id = jd.pwe_check_id;
"""
# print(KEYS_UPDATE_QUERY)
