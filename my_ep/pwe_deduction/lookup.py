from pathlib import Path
import yaml

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent


with open(f'{get_project_root_path()}/config.yaml') as fp:
    config = yaml.safe_load(fp)


tgt_schema = config['TGT_SCHEMA']

isam_schema = config['ISAM_SCHEMA']
ep_analytics_schema = config['EP_ANALYTICS_SCHEMA']
ep_canada_schema = config['EP_CANADA_SCHEMA']
stg_schema = config['STG_SCHEMA']


ep_analytics_deduction_tab = config['EP_ANALYTICS_DEDUCTION_TAB']
ep_analytics_voucher_tab = config['EP_ANALYTICS_VOUCHER_TAB']
isam_prmded_tab = config['ISAM_PRMDED_TAB']
ep_canada_deduction_tab = config['EP_CANADA_DEDUCTION_TAB']
ep_canada_vch_ded_tab = config['EP_CANADA_VCH_DED_TAB']
ep_canada_voucher_tab = config['EP_CANADA_VOUCHER_TAB']
ep_analytics_ep_direct_deposit_tab = config['EP_ANALYTICS_EP_DIRECT_DEPOSIT_TAB']
currency_description_tab = config['CURRENCY_DESCRIPTION_TAB']



def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent.parent.parent


with open(f'{get_project_root_path()}/config/config_timeinterval.yaml') as fp:
    config_timinterval = yaml.safe_load(fp)

time_zone = config_timinterval['TIME_ZONE']
interval = config_timinterval['MY_EP_INTERVAL']

SELECT_QUERY_USA_1 = f"""select trim(cast(coalesce(d.tax_year ,2019) as varchar(10)))||trim(coalesce(d.voucher_transaction_no ,' ')) 
			|| cast(coalesce(left(d.fid,4), '') :: int as varchar )||Trim(cast(coalesce(substring(d.fid,6), '') as varchar))
			||trim(cast(coalesce(d.client_id , '') as varchar(10)))||
				Trim(coalesce(substring(d.payroll_employee_id,6),'0000000000'))|| trim(coalesce(v.check_number,'00000000'))
		 as pwe_check_id
        ,concat('{{"pweCheckId":"' , trim(cast(coalesce(d.tax_year ,2019) as varchar(10)))||trim(coalesce(d.voucher_transaction_no ,' ')) 
			|| cast(coalesce(left(d.fid,4), '') :: int as varchar )||Trim(cast(coalesce(substring(d.fid,6), '') as varchar))
			||trim(cast(coalesce(d.client_id , '') as varchar(10)))||
				Trim(coalesce(substring(d.payroll_employee_id,6),'0000000000'))|| trim(coalesce(v.check_number,'00000000'))
			, '","checkDeduction":', '['
                ,string_agg(concat('
                    {{
                        "deductionId":"',d.deduction_code
                        , '","deductionDesc":"', d.deduction_description 
                        , '","payCode":"', p.paycode  
                        ,'","dedTypeId":"',d.deduction_type 
                        ,'","dedTypeDesc":"',d.deduction_type_description 
                        ,'","checkDesc":"',d.deduction_check_description
                        ,'","deductionAmt":',round(d.deduction_amount,4)
                        ,',"catchupAmt":"', round(p.catchup_amt,4)
                        ,'","ytdAmount":', case when d.ytd_amount = 0  then '0.0000' else d.ytd_amount end
                        ,',"currencyCode":' ,'"USD"'
                        ,',"currencyDescription":','"United States Dollar"
                    }}
                    '),','),
                ']
            }}')::varchar as check_deduction
        ,  timezone('UTC'::text, now()) as change_ts
from {ep_analytics_schema}.{ep_analytics_deduction_tab} d 
join {ep_analytics_schema}.{ep_analytics_voucher_tab} v 
    on d.voucher_transaction_no = v.voucher_transaction_no and d.tax_year = v.tax_year 
left join {isam_schema}.{isam_prmded_tab} p
    on d.deduction_code = cast(p.deduction_no as varchar) 
	and d.payroll_employee_id  = p.payroll_employee_id
--where (d.voucher_transaction_no||d.internal_invoice_number ||d.deduction_code ) not in 
--(select (edd.voucher_transaction_no||edd.internal_invoice_number ||edd.deduction_code ) 
--from {ep_analytics_schema}.{ep_analytics_ep_direct_deposit_tab} edd)
left join {ep_analytics_schema}.{ep_analytics_ep_direct_deposit_tab} edd
	on d.voucher_transaction_no = edd.voucher_transaction_no
	and d.internal_invoice_number = edd.internal_invoice_number
	and d.deduction_code = edd.deduction_code
where edd.voucher_transaction_no is null
and d.change_ts >= current_timestamp at time zone '{time_zone}' - interval '{interval}'
and d.payroll_source = 'EP USA'
group by d.tax_year,d.voucher_transaction_no,d.fid,d.client_id, d.payroll_employee_id,v.check_number,d.payroll_source
;
"""
# print(SELECT_QUERY_USA_1)


SELECT_QUERY_USA = f"""select trim(cast(coalesce(d.tax_year ,2019) as varchar(10)))||trim(coalesce(d.voucher_transaction_no ,' ')) 
    || cast(coalesce(left(d.fid,4), '') :: int as varchar )||Trim(cast(coalesce(substring(d.fid,6), '') as varchar))
    ||trim(cast(coalesce(d.client_id , '') as varchar(10)))||
        Trim(coalesce(substring(d.payroll_employee_id,6),'0000000000'))|| trim(coalesce(v.check_number,'00000000'))
 as pwe_check_id,
CASE 
    WHEN count(CASE WHEN d.deduction_code NOT IN (
        '37','472','497','503','508','509','510','518','521','522','526',
        '530','531','543','544','545','546','567','568','582','583','600','601'
    ) THEN 1 END) > 0 THEN concat(
        '{{"pweCheckId":"',
        trim(cast(coalesce(d.tax_year ,2019) AS varchar(10))) ||
        trim(coalesce(d.voucher_transaction_no ,' ')) ||
        cast(coalesce(left(d.fid,4), '') :: int AS varchar) ||
        trim(cast(coalesce(substring(d.fid,6), '') AS varchar)) ||
        trim(cast(coalesce(d.client_id , '') AS varchar(10))) ||
        trim(coalesce(substring(d.payroll_employee_id,6),'0000000000')) ||
        trim(coalesce(v.check_number,'00000000')),
        '","checkDeduction":[',
        string_agg(
           DISTINCT CASE WHEN d.deduction_code NOT IN (
                '37','472','497','503','508','509','510','518','521','522','526',
                '530','531','543','544','545','546','567','568','582','583','600','601'
            ) THEN concat(
                '{{
                    "deductionId":"', d.deduction_code,
                    '","deductionDesc":"', d.deduction_description,
                     --'","payCode":"', p.paycode,
                    '","payCode":"',
                        (
                             CASE
                               WHEN d.deduction_code::int = 100 THEN 'E00'
                               WHEN d.deduction_code::int = 200 THEN 'F00'
                               WHEN d.deduction_code::int = 300 THEN 'G00'
                               WHEN d.deduction_code::int = 400 THEN 'H00'
                               WHEN d.deduction_code::int = 500 THEN 'I00'
                               WHEN d.deduction_code::int = 600 THEN 'J00'
                               WHEN d.deduction_code::int = 700 THEN 'K00'
                               WHEN d.deduction_code::int = 800 THEN 'L00'
                               WHEN d.deduction_code::int = 900 THEN 'M00'
                               WHEN d.deduction_code::int < 10 THEN d.deduction_code
                               WHEN d.deduction_code::int < 100 THEN 'D' || d.deduction_code
                               WHEN d.deduction_code::int > 100 AND d.deduction_code::int < 200
                                 THEN 'E' || LPAD((d.deduction_code::int - 100)::text, 2, '0')
                               WHEN d.deduction_code::int > 200 AND d.deduction_code::int < 300
                                 THEN 'F' || LPAD((d.deduction_code::int - 200)::text, 2, '0')
                               WHEN d.deduction_code::int > 300 AND d.deduction_code::int < 400
                                 THEN 'G' || LPAD((d.deduction_code::int - 300)::text, 2, '0')
                               WHEN d.deduction_code::int > 400 AND d.deduction_code::int < 500
                                 THEN 'H' || LPAD((d.deduction_code::int - 400)::text, 2, '0')
                               WHEN d.deduction_code::int > 500 AND d.deduction_code::int < 600
                                 THEN 'I' || LPAD((d.deduction_code::int - 500)::text, 2, '0')
                               WHEN d.deduction_code::int > 600 AND d.deduction_code::int < 700
                                 THEN 'J' || LPAD((d.deduction_code::int - 600)::text, 2, '0')
                               WHEN d.deduction_code::int > 700 AND d.deduction_code::int < 800
                                 THEN 'K' || LPAD((d.deduction_code::int - 700)::text, 2, '0')
                               WHEN d.deduction_code::int > 800 AND d.deduction_code::int < 900
                                 THEN 'L' || LPAD((d.deduction_code::int - 800)::text, 2, '0')
                               ELSE 'M' || LPAD((d.deduction_code::int - 900)::text, 2, '0')
                             END
                           ),
                    '","dedTypeId":"', d.deduction_type,
                    '","dedTypeDesc":"', d.deduction_type_description,
                    '","checkDesc":"', d.deduction_check_description,
                    '","deductionAmt":', round(d.deduction_amount,4),
                    ',"catchupAmt":"', round(p.catchup_amt,4),
                    '","ytdAmount":', CASE WHEN d.ytd_amount = 0 THEN '0.0000' ELSE d.ytd_amount END,
                    ',"currencyCode":"USD",
                    "currencyDescription":"United States Dollar"
                }}'
            ) END, ','
        ),
        ']}}'
    )::varchar
    ELSE NULL
END AS check_deduction
,  timezone('UTC'::text, now()) as change_ts
from {ep_analytics_schema}.{ep_analytics_deduction_tab} d 
join {ep_analytics_schema}.{ep_analytics_voucher_tab} v 
    on d.voucher_transaction_no = v.voucher_transaction_no and d.tax_year = v.tax_year 
left join {isam_schema}.{isam_prmded_tab} p
    on d.deduction_code = cast(p.deduction_no as varchar) 
	and d.payroll_employee_id  = LPAD(p.group_no::varchar , 4, '0') || '-' || p.emp_id --p.payroll_employee_id
--where (d.voucher_transaction_no||d.internal_invoice_number ||d.deduction_code ) not in 
--(select (edd.voucher_transaction_no||edd.internal_invoice_number ||edd.deduction_code ) 
--from {ep_analytics_schema}.{ep_analytics_ep_direct_deposit_tab} edd)
--left join {ep_analytics_schema}.{ep_analytics_ep_direct_deposit_tab} edd
	--on d.voucher_transaction_no = edd.voucher_transaction_no
	--and d.internal_invoice_number = edd.internal_invoice_number
	--and d.deduction_code = edd.deduction_code
--where edd.voucher_transaction_no is null
where d.change_ts >= current_timestamp at time zone '{time_zone}' - interval '{interval}'
and d.payroll_source = 'EP USA'
group by d.tax_year,d.voucher_transaction_no,d.fid,d.client_id, d.payroll_employee_id,v.check_number,d.payroll_source
;
"""
# print(SELECT_QUERY_USA)



SELECT_QUERY_CANADA = f"""
select trim(v.primary_src_system)||trim(cast(coalesce(v.tax_year,2019) as varchar(10)))||trim(coalesce(v.trans_num,' '))||
				 v.prt_co_id ||v.fid_id||v.client_id||coalesce(v.employee_id ,'0000000000')|| coalesce(v.check_number,'00000000') 
		as pwe_check_id
        ,concat('{{"pweCheckId":"' ,trim(v.primary_src_system)||trim(cast(coalesce(v.tax_year,2019) as varchar(10)))||trim(coalesce(v.trans_num,' '))||
                     v.prt_co_id ||v.fid_id||v.client_id||coalesce(v.employee_id ,'0000000000')|| coalesce(v.check_number,'00000000') 
            , '","checkDeduction":', '['
                ,string_agg(concat('
                    {{
                        "deductionId":"',d.deduction_id
                        , '","deductionDesc":"', d.deduction_desc  
                        , '","payCode":"', d.pay_code  
                        ,'","dedTypeId":"',d.ded_type_id  
                        ,'","dedTypeDesc":"',d.ded_type_desc  
                        ,'","checkDesc":','""' 
                        ,',"deductionAmt":',vd.deduction_amt 
                        ,',"catchupAmt":', 0.0000
                        ,',"ytdAmount":', case when vd.ytd_amount = 0 then '0.0000' else vd.ytd_amount end
                        ,',"currencyCode":"', coalesce(v.currency_code, '')
           				,'","currencyDescription":"', trim(coalesce(cd.ep_currency_description, '')),
                       '"}}
                    '),','),
                ']
            }}')::varchar as check_deduction
        ,  timezone('UTC'::text, now()) as change_ts
from {ep_canada_schema}.{ep_canada_voucher_tab} v
join {ep_canada_schema}.{ep_canada_vch_ded_tab} vd  on v.voucher_id =vd.voucher_id  and v.primary_src_system = vd.primary_src_system
join {ep_canada_schema}.{ep_canada_deduction_tab} d on d.deduction_id = vd.deduction_id and d.primary_src_system = vd.primary_src_system
left join (select distinct ep_currency_code,ep_currency_description from {stg_schema}.{currency_description_tab}) cd 
    on v.currency_code = cd.ep_currency_code
where v.change_ts >= current_date --current_timestamp at time zone '{time_zone}' - interval '{interval}'
group by v.tax_year,v.trans_num,v.prt_co_id,v.fid_id,v.client_id,v.client_id, v.employee_id,v.check_number,v.primary_src_system
;
"""

# print(SELECT_QUERY_CANADA)
