from pathlib import Path
import yaml

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent

with open(f'{get_project_root_path()}/config.yaml') as fp:
    config = yaml.safe_load(fp)

tgt_schema = config['TGT_SCHEMA']
tgt_table = config['TGT_TABLE']
payroll_document_tab = config['PP_PAYROLL_DOCUMENT_TAB']


def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent.parent.parent.parent

with open(f'{get_project_root_path()}/config/config_timeinterval.yaml') as fp:
    config_timinterval = yaml.safe_load(fp)

time_zone = config_timinterval['TIME_ZONE']
interval = config_timinterval['MY_EP_INTERVAL']

PAYROLL_DOCUMENT_UPDATE = f"""UPDATE {tgt_schema}.{tgt_table} ci
   SET
        check_image_name = pd.document_id ,
        image_type = pd.document_type ,                        
        change_ts = timezone('UTC'::text, now()) 
            from {tgt_schema}.{payroll_document_tab}  pd
        where ci.change_ts > current_timestamp at time zone '{time_zone}' - interval '{interval}'
            and ci.pwe_check_id = pd.pwe_check_id
            and ((ci.check_image_name = '') and (ci.check_image_name <> pd.document_id))
    ;   
    """
# print(PAYROLL_DOCUMENT_UPDATE)
