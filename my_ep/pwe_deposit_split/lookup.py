from pathlib import Path
import yaml

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent


with open(f'{get_project_root_path()}/config.yaml') as fp:
    config = yaml.safe_load(fp)


tgt_schema = config['TGT_SCHEMA']
ep_analytics_schema = config['EP_ANALYTICS_SCHEMA']
stg_schema = config['STG_SCHEMA']
ep_canada_schema = config['EP_CANADA_SCHEMA']


ep_analytics_voucher_tab = config['EP_ANALYTICS_VOUCHER_TAB']
ep_analytics_deduction_tab = config['EP_ANALYTICS_DEDUCTION_TAB']
ep_analytics_ep_direct_deposit_tab = config['EP_ANALYTICS_EP_DIRECT_DEPOSIT_TAB']
ep_analytics_pay_detail_tab = config['EP_ANALYTICS_PAY_DETAIL_TAB']
ep_canada_voucher_tab = config['EP_CANADA_VOUCHER_TAB']
ep_canada_vch_ded_tab = config['EP_CANADA_VCH_DED_TAB']
ep_canada_deduction_tab = config['EP_CANADA_DEDUCTION_TAB']
currency_description_tab = config['CURRENCY_DESCRIPTION_TAB']



def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent.parent.parent


with open(f'{get_project_root_path()}/config/config_timeinterval.yaml') as fp:
    config_timinterval = yaml.safe_load(fp)

time_zone = config_timinterval['TIME_ZONE']
interval = config_timinterval['MY_EP_INTERVAL']


SELECT_QUERY_USA  = f"""select trim(cast(coalesce(v.tax_year ,2019) as varchar(10)))||trim(coalesce(v.voucher_transaction_no  ,' ')) || (left(v.fid,4))::int ||substring(v.fid,6)  ||trim(cast(v.client_id  as varchar(10)))||
				coalesce(substring(v.payroll_employee_id,6) ,'0000000000')|| trim(coalesce(v.check_number,'00000000'))
			 as pwe_check_id
		, coalesce(d.deduction_type_description,'Direct_Deposit') pwe_deposit_bank
		, case d.deduction_code ::numeric::integer
				when 100 then 'E00'
				when 200 then 'F00'
				when 300 then 'G00'
				when 400 then 'H00'
				when 500 then 'I00'
				when 600 then 'J00'
				when 700 then 'K00'
				when 800 then 'L00'
				when 900 then 'M00'
			else 
				case
				when d.deduction_code is null then '00000000' 
				when d.deduction_code::numeric::integer < 100 then concat('D',lpad((d.deduction_code::numeric::integer)::varchar,2,'0'))
				when d.deduction_code::numeric::integer < 200 then concat('E',lpad((d.deduction_code::numeric::integer-100)::varchar,2,'0'))
				when d.deduction_code::numeric::integer < 300 then concat('F',lpad((d.deduction_code::numeric::integer-200)::varchar,2,'0'))
				when d.deduction_code::numeric::integer < 400 then concat('G',lpad((d.deduction_code::numeric::integer-300)::varchar,2,'0'))
				when d.deduction_code::numeric::integer < 500 then concat('H',lpad((d.deduction_code::numeric::integer-400)::varchar,2,'0'))
				when d.deduction_code::numeric::integer < 600 then concat('I',lpad((d.deduction_code::numeric::integer-500)::varchar,2,'0'))
				when d.deduction_code::numeric::integer < 700 then concat('J',lpad((d.deduction_code::numeric::integer-600)::varchar,2,'0'))
				when d.deduction_code::numeric::integer < 800 then concat('K',lpad((d.deduction_code::numeric::integer-700)::varchar,2,'0'))
				when d.deduction_code::numeric::integer < 900 then concat('L',lpad((d.deduction_code::numeric::integer-800)::varchar,2,'0'))
				else  concat('M',lpad((d.deduction_code::numeric::integer-900)::varchar,2,'0'))
				end
			end pwe_deposit_account
		,d.deduction_amount as deposit_amount
		,d.deduction_description  deposit_description
		,'USD' as currency_code
		,'United States Dollar'  as currency_description
        ,timezone('UTC'::text, now()) as change_ts
from {ep_analytics_schema}.{ep_analytics_voucher_tab} v 
join {ep_analytics_schema}.{ep_analytics_deduction_tab} d 
on v.voucher_transaction_no = d.voucher_transaction_no and v.tax_year = d.tax_year
where d.deduction_code IN ('37','472','497','503','508','509','510','518','521','522','526',
        '530','531','543','544','545','546','567','568','582','583','600','601')  
and v.change_ts >= current_timestamp at time zone '{time_zone}' - interval '{interval}'
and trim(v.payroll_source)='EP USA'
--group by v.tax_year,v.voucher_transaction_no,v.fid,v.client_id, v.payroll_employee_id,v.check_number,v.payroll_source,d.deduction_code 
union all
select coalesce(v.tax_year ,2019)||trim(coalesce(v.voucher_transaction_no  ,' ')) || (left(v.fid,4))::int ||substring(v.fid,6)  ||trim(cast(v.client_id  as varchar(10)))||
				coalesce(substring(v.payroll_employee_id,6) ,'0000000000')|| trim(coalesce(v.check_number,'00000000'))
			as pwe_check_id
		,'check' as pwe_deposit_bank
		,v.check_number as pwe_deposit_account
		,v.net_amount as deposit_amount
		,'check '||v.check_number  as deposit_description
		,'USD' as currency_code
		,'United States Dollar' as currency_description
        ,timezone('UTC'::text, now()) as change_ts
from {ep_analytics_schema}.{ep_analytics_voucher_tab} v
where v.change_ts >= current_timestamp at time zone '{time_zone}' - interval '{interval}'
and trim(v.payroll_source)='EP USA'
;
"""

# print(SELECT_QUERY_USA)

SELECT_QUERY_CANADA = f"""
select  Trim(v.primary_src_system)||trim(cast(coalesce(v.tax_year,2019) as varchar(10)))||trim(coalesce(v.trans_num,' '))||
		 v.prt_co_id ||v.fid_id ||v.client_id||coalesce(v.employee_id  ,'0000000000')|| trim(coalesce(v.check_number ,'00000000')) 
 as pwe_check_id
		, coalesce(max(d.ded_type_desc::varchar) ,'Direct_Deposit') as pwe_deposit_bank
		,coalesce(max(d.pay_code) ,'00000000') as pwe_deposit_account
		,sum(coalesce(vd.deduction_amt,'00000000')) as deposit_amount
		,d.deduction_desc as deposit_description
		,max(coalesce(v.currency_code, '')) as Currency_Code
        ,max(trim(coalesce(cd.ep_currency_description, ''))) as Currency_Description
        ,timezone('UTC'::text, now()) as change_ts
from {ep_canada_schema}.{ep_canada_voucher_tab} v 
join {ep_canada_schema}.{ep_canada_vch_ded_tab} vd
on v.voucher_id = vd.voucher_id and v.primary_src_system = vd.primary_src_system 
join {ep_canada_schema}.{ep_canada_deduction_tab} d 
on vd.deduction_id = d.deduction_id and vd.primary_src_system = d.primary_src_system 
left join (select distinct ep_currency_code,ep_currency_description from {stg_schema}.{currency_description_tab}) cd 
    on v.currency_code = cd.ep_currency_code
where v.change_ts >= current_date --current_timestamp at time zone '{time_zone}' - interval '{interval}'
group by v.tax_year,v.trans_num,v.prt_co_id,v.fid_id,v.client_id,v.client_id, v.employee_id,v.check_number,v.primary_src_system,d.deduction_desc,v.currency_code
union all
select  Trim(v.primary_src_system)||trim(cast(coalesce(v.tax_year,2019) as varchar(10)))||trim(coalesce(v.trans_num,' '))||
		 v.prt_co_id ||v.fid_id ||v.client_id||coalesce(v.employee_id  ,'0000000000')|| trim(coalesce(v.check_number ,'00000000')) 
 as pwe_check_id
		,'check' as pwe_deposit_bank
		,v.check_number as pwe_deposit_account
		,v.net_amt as deposit_amount
		,'check '||v.check_number  as deposit_description
		,coalesce(v.currency_code, '') as Currency_Code
        ,trim(coalesce(cd.ep_currency_description, '')) as Currency_Description
        ,timezone('UTC'::text, now()) as change_ts
from {ep_canada_schema}.{ep_canada_voucher_tab} v    
left join (select distinct ep_currency_code,ep_currency_description from {stg_schema}.{currency_description_tab}) cd 
    on v.currency_code = cd.ep_currency_code
where v.change_ts >= current_date --current_timestamp at time zone '{time_zone}' - interval '{interval}'
;
"""

# print(SELECT_QUERY_CANADA)