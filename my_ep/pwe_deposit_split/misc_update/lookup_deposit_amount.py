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
epus_direct_deposit_tab = config['EP_ANALYTICS_EP_DIRECT_DEPOSIT_TAB']
epus_voucher_tab = config['EP_ANALYTICS_VOUCHER_TAB']

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent.parent.parent.parent

with open(f'{get_project_root_path()}/config/config_timeinterval.yaml') as fp:
    config_timinterval = yaml.safe_load(fp)

SELECT_DEPOSIT_AMOUNT_UPDATE = f"""
select  trim(cast(coalesce(v.tax_year ,2019) as varchar(10)))||trim(coalesce(v.voucher_transaction_no  ,' ')) || (left(v.fid,4))::int ||substring(v.fid,6)  ||trim(cast(v.client_id  as varchar(10)))||
				coalesce(substring(v.payroll_employee_id,6) ,'0000000000')|| trim(coalesce(v.check_number,'00000000'))
			    as pwe_check_id
			,sum(d.deposit_amount) as direct_deposit_amount
from {ep_analytics_schema}.{epus_voucher_tab} v 
left join {ep_analytics_schema}.{epus_direct_deposit_tab} d
	on v.voucher_transaction_no =d.voucher_transaction_no 
	and v.internal_invoice_number =d.internal_invoice_number
    and v.check_number=d.check_number
where d.change_ts  >= current_date-1
and d.deposit_amount <> 0
group by v.tax_year ,v.voucher_transaction_no ,v.fid ,v.client_id , v.payroll_employee_id , v.check_number
;
"""
# print(SELECT_NET_AMOUNT_UPDATE)

UPDATE_QUERY = f""" UPDATE {tgt_schema}.{tgt_table} cs
                             SET deposit_amount = %s
                                 ,change_ts = current_timestamp
                             WHERE cs.pwe_check_id = %s
                                 AND cs.deposit_amount = 0
                        ;"""
# print(UPDATE_QUERY)