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
epus_deduction_tab = config['EPUS_DEDUCTION_TAB']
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
			,coalesce(d.direct_deduction_amount,0) as direct_deposit_amount
			,Round(coalesce(v.net_amount,0),4) + round(Coalesce(d.direct_deduction_amount),4) as net_amount
from {ep_analytics_schema}.{epus_voucher_tab} v 
left join (select internal_invoice_number ,voucher_transaction_no , tax_year
			 ,sum(coalesce(deduction_amount,0)) as direct_deduction_amount 
			 from {ep_analytics_schema}.{epus_deduction_tab}
    where deduction_code IN (
        '37','472','497','503','508','509','510','518','521','522','526',
        '530','531','543','544','545','546','567','568','582','583','600','601'
    ) and deduction_amount<>0
		group by internal_invoice_number ,voucher_transaction_no,tax_year) d 
	on v.voucher_transaction_no =d.voucher_transaction_no 
	and v.internal_invoice_number =d.internal_invoice_number
    and v.tax_year=d.tax_year 
where v.change_ts  >= date '2025-08-19'
and v.process_date >= date '2025-09-17' and v.process_date < date '2025-09-25'
--and v.net_amount =0
;
"""

# print(SELECT_NET_AMOUNT_UPDATE)

UPDATE_QUERY = f""" UPDATE {tgt_schema}.{tgt_table} cs
                             SET net_amount = %s
                                 ,direct_deposit_amount = %s
                             WHERE cs.pwe_check_id = %s
                        ;"""
# print(UPDATE_QUERY)