from pathlib import Path
import yaml

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent

with open(f'{get_project_root_path()}/config.yaml') as fp:
    config = yaml.safe_load(fp)

tgt_schema = config['TGT_SCHEMA']
tgt_table = config['TGT_TABLE']

isam_schema = config['ISAM_SCHEMA']
isam_prhbnk_tab = config['ISAM_PRHBNK_TAB']

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent.parent.parent.parent

with open(f'{get_project_root_path()}/config/config_timeinterval.yaml') as fp:
    config_timinterval = yaml.safe_load(fp)

time_zone = config_timinterval['TIME_ZONE']
interval = config_timinterval['MY_EP_INTERVAL']



# """maintain seperate misc update for check_status_code and check_status_description
# ----pick only outstanding check_status_desc and do 2 update queries
# 1. misc on check_code and check_description with current tax_year for all outstanding descriptions with same logic joining with prhbnk date
# 2.misc update for tax_year less than 2 years with pwe_check_id combination(trans_no,check_no,tax_year).
# ----------------------"""

SELECT_CHECK_SATUS_UPDATE = f"""
select trim(cast(coalesce(bf.tax_year ,2019) as varchar(10)))||trim(coalesce(bf.chk_trans_no  ,' '))||coalesce(bf.group_no::varchar,'')
        ||coalesce(bf.fid_co_no::varchar,'')  ||trim(cast(bf.client_no  as varchar(10)))||coalesce(bf.emp_id,'0000000000')|| coalesce(bf.chk_no,'00000000')
			as pwe_check_id
        ,Coalesce(bf.disposition,'') as check_status_codes
        ,CASE WHEN bf.void_stop_flag = 'S' and (bf.disposition is null or bf.disposition = '') THEN  'Stopped'
                        WHEN bf.disposition = 'X' THEN  'Cleared'
                        WHEN bf.disposition = 'E' THEN  'Escheated'
                        WHEN bf.disposition = 'C' THEN  'Cancelled'
                        WHEN bf.disposition = 'I' THEN  'Unknown'
                        WHEN bf.disposition = 'UP' THEN  'Unclaimed Property'
                        else 'Outstanding'
                    end as check_status_description
                from {isam_schema}.{isam_prhbnk_tab} bf 
        where bf.change_ts >= current_date-7
        and bf.tax_year >= EXTRACT(YEAR FROM CURRENT_DATE) - 1
        and bf.disposition <> ''
;"""


# print(SELECT_CHECK_SATUS_UPDATE)

UPDATE_QUERY = f""" UPDATE {tgt_schema}.{tgt_table} cs
                             SET check_status_code = %s
                                 ,check_status_desc = %s
                             WHERE cs.pwe_check_id = %s
                                 AND cs.check_status_desc = 'Outstanding'
                              AND (check_status_code IS NULL OR check_status_code = '')                              
                              AND CAST(cs.tax_year AS INT) >= EXTRACT(YEAR FROM CURRENT_DATE) - 1
                              AND cs.primary_src_system = 'EP'
                        ;"""
# print(UPDATE_QUERY)

