from pathlib import Path
import yaml

def get_current_root_path():
    """Returns the project root path"""
    return Path(__file__).parent

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent.parent.parent

with open(f'{get_current_root_path()}/config.yaml') as fp:
    config = yaml.safe_load(fp)


tgt_schema = config['TGT_SCHEMA']

isam_schema = config['ISAM_SCHEMA']
isam_streaming_schema = config['ISAM_STREAMING_SCHEMA']
ep_analytics_schema = config['EP_ANALYTICS_SCHEMA']
ep_canada_schema = config['EP_CANADA_SCHEMA']
stg_schema = config['STG_SCHEMA']


ep_analytics_paydetail_tab = config['EP_ANALYTICS_PAYDETAIL_TAB']
ep_analytics_voucher_tab = config['EP_ANALYTICS_VOUCHER_TAB']
ep_analytics_master_occcode_mapping_tab = config['EP_ANALYTICS_MASTER_OCCCODE_MAPPING_TAB']
ep_analytics_client_tab = config['EP_ANALYTICS_CLIENT_TAB']
ep_canada_vch_pay_detail_tab = config['EP_CANADA_VCH_PAY_DETAIL_TAB']
ep_canada_voucher_tab = config['EP_CANADA_VOUCHER_TAB']
ep_canada_pay_type_tab = config['EP_CANADA_PAY_TYPE_TAB']
ep_canada_client_tab = config['EP_CANADA_CLIENT_TAB']
ep_canada_pay_code_tab = config['EP_CANADA_PAY_CODE_TAB']
currency_description_tab = config['CURRENCY_DESCRIPTION_TAB']


with open(f'{get_project_root_path()}/config/config_timeinterval.yaml') as fp:
    config_timinterval = yaml.safe_load(fp)

time_zone = config_timinterval['TIME_ZONE']
interval = config_timinterval['MY_EP_INTERVAL']


SELECT_QUERY_USA = f"""select trim(cast(coalesce(v.tax_year ,2019) as varchar(10)))||trim(coalesce(v.voucher_transaction_no  ,' ')) || (left(v.fid,4))::int ||substring(v.fid,6)  ||trim(cast(v.client_id  as varchar(10)))||
				coalesce(substring(v.payroll_employee_id,6) ,'0000000000')|| trim(coalesce(v.check_number,'00000000'))
		 as pwe_check_id
	,concat(
	'{{"pweCheckId":"' ,trim(cast(coalesce(v.tax_year ,2019) as varchar(10)))||trim(coalesce(v.voucher_transaction_no  ,' ')) || (left(v.fid,4))::int ||substring(v.fid,6)  ||trim(cast(v.client_id  as varchar(10)))||
				coalesce(substring(v.payroll_employee_id,6) ,'0000000000')|| trim(coalesce(v.check_number,'00000000'))
            , '","checkPayDetail":', '['
                ,string_agg(concat(
            '{{"payCode":"', pd.paycode
            ,'","payCodeDescription":"', pd.paycode_description
            ,'","payType":"', pd.paytype
            ,'","payTypeDescription":"', pd.paytype_description
            ,'","workHour":', cast(coalesce(pd.hours_worked,0)as decimal(16,4))
            ,',"payHour":', cast(coalesce(pd.pay_hours,0)as decimal(16,4))
            ,', "payRate":', case when c.business_type in ('MS') then 0.0000 
            				    else case when coalesce(pd.hours_worked,0) <=0 then 0.0000 else cast(coalesce(pd.pay_amount,0)/ coalesce(pd.hours_worked,0) as decimal(16,4))end end
            ,',"payAmount":', cast(coalesce(pd.pay_amount,0)as decimal(16,4))
            ,',"ytdHour":', cast(0.0000 as decimal(19,4))
            ,',"ytdAmount":', cast(0.0000 as decimal(19,4))
            ,',"isNonSalary":"', case when substr(trim(pd.timecard_occupation_code), 6, 2) in ('56','57','58','59','77','79') then 'N' else 'Y' end 
            ,'","currencyCode":', ' "USD"'
            ,',"currencyDescription":',' "United States Dollar"
             }}
                    '),','),
                ']
            }}')::varchar as check_payment 
            ,  timezone('UTC'::text, now()) as change_ts  	             
from {ep_analytics_schema}.{ep_analytics_voucher_tab} v
join (select paycode, paycode_description ,paytype ,paytype_description ,sum(hours_worked) as hours_worked ,sum(pay_hours) as pay_hours
		,timecard_occupation_code ,sum(pay_amount) as pay_amount ,voucher_transaction_no ,tax_year 
		from {ep_analytics_schema}.{ep_analytics_paydetail_tab}
		where change_ts >= current_timestamp at time zone '{time_zone}' - interval '{interval}'
		group by paycode ,paycode_description, paytype, paytype_description, timecard_occupation_code
		        , tax_year,voucher_transaction_no ) pd
    on pd.voucher_transaction_no  = v.voucher_transaction_no and v.tax_year=pd.tax_year 
left join {ep_analytics_schema}.{ep_analytics_client_tab} c 
    on c.client_id = v.client_id --and upper(c.business_type)='MS'
where v.change_ts >= current_timestamp at time zone '{time_zone}' - interval '{interval}'
and trim(v.payroll_source)='EP USA'
group by v.tax_year, v.check_number ,v.voucher_transaction_no ,v.payroll_source , v.fid, v.client_id,v.payroll_employee_id
;
"""
# print(SELECT_QUERY_USA)

SELECT_QUERY_CANADA = f"""select Trim(v.primary_src_system)||trim(cast(coalesce(v.tax_year,2019) as varchar(10)))||trim(coalesce(v.trans_num,' '))||
		 v.prt_co_id ||v.fid_id ||v.client_id||coalesce(v.employee_id  ,'0000000000')|| trim(coalesce(v.check_number ,'00000000')) 
        as pwe_check_id
		,concat('
		{{
           "pweCheckId":"' ,trim(v.primary_src_system)||trim(cast(coalesce(v.tax_year,2019) as varchar(10)))||trim(coalesce(v.trans_num,' '))||
                     v.prt_co_id ||v.fid_id||v.client_id||coalesce(v.employee_id ,'0000000000')|| coalesce(v.check_number,'00000000') 
            , '","checkPayDetail":', '['
                ,string_agg(concat('
                    {{
                "payCode":"', pc.pay_code_id
                ,'","payCodeDescription":"',pc.description
                ,'","payType":"', pt.pay_type_id
                ,'","payTypeDescription":"', pt.pay_type_desc
                ,'","workHour":', cast(coalesce(v.work_hours,0)as decimal(16,4))
                ,',"payHour":', case when cast(coalesce(vpd.hours,0)as decimal(16,4))<=0.0000 then 0.0000 
                				else cast(coalesce(vpd.hours,0)as decimal(16,4)) end
                ,',"payRate":', case when c.client_type in ('MS') then 0.0000 
                			    else case when coalesce(v.work_hours,0) <=0 then 0.0000 else cast(coalesce(vpd.pay_amt,0)/ coalesce(v.work_hours,0) as decimal(16,4))end end
                ,',"payAmount":', cast(coalesce(vpd.pay_amt,0)as decimal(16,4))      
                ,',"ytdHour":', cast(0.0000 as decimal(19,4))
                ,',"ytdAmount":', cast(0.0000 as decimal(19,4))  
                ,',"isNonSalary":"','Y'
                ,'","currencyCode":"', coalesce(v.currency_code, ''), '"'
                ,',"currencyDescription":"', trim(coalesce(cd.ep_currency_description, '')),
                       '"}}
                    '),','),
                ']
            }}')::varchar as check_payment
        ,  timezone('UTC'::text, now()) as change_ts
from {ep_canada_schema}.{ep_canada_voucher_tab} v  
join (select distinct voucher_id ,pay_type_id,tax_year,pay_amt,hours
	from {ep_canada_schema}.{ep_canada_vch_pay_detail_tab}) vpd on vpd.voucher_id=v.voucher_id and v.tax_year=vpd.tax_year 
join  {ep_canada_schema}.{ep_canada_pay_code_tab}  pc on pc.pay_type_id =vpd.pay_type_id
left join {ep_canada_schema}.{ep_canada_pay_type_tab} pt on pt.pay_type_id=vpd.pay_type_id
left join {ep_canada_schema}.{ep_canada_client_tab} c on c.client_id=v.client_id --and upper(c.client_type) = 'MS'
left join (select distinct ep_currency_code,ep_currency_description from {stg_schema}.{currency_description_tab}) cd 
    on v.currency_code = cd.ep_currency_code
where v.change_ts >= current_date --current_timestamp at time zone '{time_zone}' - interval '{interval}'
and v.primary_src_system = 'EPCN'
group by v.tax_year,v.voucher_id, v.check_number,v.trans_num,v.Primary_SRC_System,v.prt_co_id,v.client_id,v.employee_id,v.fid_id
; """

# print(SELECT_QUERY_CANADA)
