from pathlib import Path
import yaml

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent

with open(f'{get_project_root_path()}/config.yaml') as fp:
    config = yaml.safe_load(fp)

tgt_schema = config['TGT_SCHEMA']
ep_analytics_schema = config['EP_ANALYTICS_SCHEMA']

tgt_table = config['TGT_TABLE']
epus_direct_deposit_tab = config['EPUS_DIRECT_DEPOSIT_TAB']
epus_voucher_tab = config['EPUS_VOUCHER_TAB']

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent.parent.parent.parent

with open(f'{get_project_root_path()}/config/config_timeinterval.yaml') as fp:
    config_timinterval = yaml.safe_load(fp)

time_zone = config_timinterval['TIME_ZONE']
interval = config_timinterval['MY_EP_INTERVAL']





SELECT_NET_AMOUNT_UPDATE = f"""
select  trim(cast(coalesce(v.tax_year ,2019) as varchar(10)))||trim(coalesce(v.voucher_transaction_no  ,' ')) || (left(v.fid,4))::int ||substring(v.fid,6)  ||trim(cast(v.client_id  as varchar(10)))||
				coalesce(substring(v.payroll_employee_id,6) ,'0000000000')|| trim(coalesce(v.check_number,'00000000'))
			    as pwe_check_id
			,substring(v.fid,6) as fid_id
from {ep_analytics_schema}.{epus_voucher_tab} v 
where v.process_date  >= current_date-7
;
"""
# print(SELECT_NET_AMOUNT_UPDATE)

UPDATE_QUERY = f""" UPDATE {tgt_schema}.{tgt_table} cs
                             SET fid_id = %s
                                 --change_ts = current_timestamp
                             WHERE cs.pwe_check_id = %s
                                 AND cs.fid_id is null
                                 and cs.affiliation_code is not null
                        ;"""
# print(UPDATE_QUERY)