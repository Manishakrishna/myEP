from pathlib import Path
import yaml

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent

with open(f'{get_project_root_path()}/config.yaml') as fp:
    config = yaml.safe_load(fp)

tgt_schema = config['TGT_SCHEMA']
tgt_table = config['TGT_TABLE']
pwe_demograpic_tab = config['PP_PWE_DEMOGRAPHIC_TAB']


def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent.parent.parent.parent

with open(f'{get_project_root_path()}/config/config_timeinterval.yaml') as fp:
    config_timinterval = yaml.safe_load(fp)

time_zone = config_timinterval['TIME_ZONE']
interval = config_timinterval['MY_EP_INTERVAL']

PWE_DEMOGRAPHIC_KEY_UPDATE = f"""UPDATE {tgt_schema}.{tgt_table} emd
   SET
        pwe_demographic_key = e.pwe_demographic_key                               
        --,change_ts = timezone('UTC'::text, now())
    from (select pwe_employee_id,pwe_demographic_key,primary_src_system  
            from {tgt_schema}.{pwe_demograpic_tab} )e  
        where emd.payroll_employee_id = e.pwe_employee_id
        and emd.primary_src_system=e.primary_src_system 
            and emd.change_ts > current_timestamp at time zone '{time_zone}' - interval '{interval}'
    ;   
    """
# print(PWE_DEMOGRAPHIC_KEY_UPDATE)
