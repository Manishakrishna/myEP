from pathlib import Path
import yaml
from datetime import datetime, timedelta


def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent


with open(f'{get_project_root_path()}/config.yaml') as fp:
    config = yaml.safe_load(fp)


isam_schema = config['ISAM_SCHEMA']
ep_analytics_schema = config['EP_ANALYTICS_SCHEMA']
ep_canada_schema = config['EP_CANADA_SCHEMA']
stg_schema = config['STG_SCHEMA']


epus_client_tab = config['EPUS_CLIENT_TAB']
epus_voucher_tab = config['EPUS_VOUCHER_TAB']
epus_fringe_ee_tab = config['EPUS_FRINGEE_EE_TAB']
isam_prtnam_tab = config['ISAM_PRTNAM_TAB']
isam_prtd01_tab = config['ISAM_PRTD01_TAB']
isam_prhbnk_tab = config['ISAM_PRHBNK_TAB']
isam_prtfid_tab = config['ISAM_PRTFID_TAB']
epus_employment_tab = config['EPUS_EMPLOYMENT_TAB']
epus_employee_tab = config['EPUS_EMPLOYEE_TAB']
epus_direct_deposit_tab = config['EPUS_DIRECT_DEPOSIT_TAB']
epus_deduction_tab = config['EPUS_DEDUCTION_TAB']
epus_paydetail_tab = config['EPUS_PAYDETAIL_TAB']
epus_master_country_state_codes_tab = config['EPUS_MASTER_COUNTRY_STATE_CODES']
currency_description_tab = config['CURRENCY_DESCRIPTION_TAB']


epcn_voucher_tab = config['EPCN_VOUCHER_TAB']
epcn_fid_tab = config['EPCN_FID_TAB']
epcn_vch_ded_tab = config['EPCN_VCH_DED_TAB']
epcn_employee_tab = config['EPCN_EMPLOYEE_TAB']
epcn_emp_addr_tab = config['EPCN_EMP_ADDR_TAB']
epcn_client_tab = config['EPCN_CLIENT_TAB']
epcn_vch_tax_tab = config['EPCN_VCH_TAX_TAB']
epcn_vch_ben_summ_tab = config['EPCN_VCH_BEN_SUMM_TAB']
epcn_vch_paydetail_tab = config['EPCN_VCH_PAYDETAIL_TAB']
epcn_invoice_tab = config['EP_CN_INVOICE_TAB']
epa_master_region_tab = config['EPA_MASTER_REGION_TAB']



def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent.parent.parent


with open(f'{get_project_root_path()}/config/config_timeinterval.yaml') as fp:
    config_timinterval = yaml.safe_load(fp)

time_zone = config_timinterval['TIME_ZONE']
interval = config_timinterval['MY_EP_INTERVAL']


SELECT_QUERY_USA = f"""
with fringe_ee as (
	select  internal_invoice_number ,voucher_transaction_no ,tax_year 
		,sum(case when subject_type = 'FIT' then subject_to_amount else 0 end) as FIT_Subject_Amount
		,sum(case when is_benefit =0 then fringe_amount else 0 end ) as Total_Tax_Amount
		,sum(case when is_benefit =0 then ytd_amount else 0 end ) as Total_Tax_Amount_YTD --ytd_amount
		,sum(case when is_benefit =1 then fringe_amount else 0 end ) as total_benefit_amount
	from {ep_analytics_schema}.{epus_fringe_ee_tab}
	where change_ts >= current_timestamp at time zone '{time_zone}' - interval '{interval}'
	group by internal_invoice_number ,voucher_transaction_no ,tax_year )
select  trim(cast(coalesce(v.tax_year ,2019) as varchar(10)))||trim(coalesce(v.voucher_transaction_no  ,' ')) || (left(v.fid,4))::int ||substring(v.fid,6)  ||trim(cast(v.client_id  as varchar(10)))||
				coalesce(substring(v.payroll_employee_id,6) ,'0000000000')|| trim(coalesce(v.check_number,'00000000'))
			as pwe_check_id
,v.tax_year
,v.voucher_transaction_no as trans_num
,v.client_id :: text
,trim(substring(v.payroll_employee_id ,6) ) as pwe_employee_id
,TRIM (LEADING '0' FROM  CAST ( (substring(v.fid  ,1,4)) as text))  as prt_co_id
,v.check_number 
,v.check_date 
,v.check_type_code as check_type_code
,v.check_type as check_type_desc
,Coalesce(bf.disposition,'') as  check_status_code
,CASE WHEN bf.void_stop_flag = 'S' and (bf.disposition is null or bf.disposition = '') THEN  'Stopped'
                        WHEN bf.disposition = 'X' THEN  'Cleared'
                        WHEN bf.disposition = 'E' THEN  'Escheated'
                        WHEN bf.disposition = 'C' THEN  'Cancelled'
                        WHEN bf.disposition = 'I' THEN  'Unknown'
                        WHEN bf.disposition = 'UP' THEN  'Unclaimed Property'
                        else 'Outstanding'
                    end as check_status_desc
,v.process_date as Check_Process_date
,v.pay_period_start_date as PayPeriod_Begin_Date
,v.pay_period_end_date as PayPeriod_End_Date
,v.process_date as Image_Date
,Trim(cast((SPLIT_PART(v.fid,'-',2)) as Varchar(15))) as fid_id
,trim(Replace(Replace(f.fid_acronym ,',','.'),'"',' ')) as fid_name
,trim(Replace(coalesce(rf.name_desc,''),',','.')) as fid_desc --prtfid.name as fid_desc
,coalesce(v.gross_amount,0) as check_gross_amount
,Round(coalesce(v.net_amount,0),4) as check_Amount
,trim(Replace(e.first_name,',','.'))||' '|| trim(Replace(e.last_name,',','.')) as check_payee
,CASE WHEN v.chk_addr_flag='Y' then trim(Coalesce(f.billing_add1,''))
	ELSE trim(Coalesce(e.resident_address_1,'')) END as mailing_address_1
,CASE WHEN v.chk_addr_flag='Y' then trim(Coalesce(f.billing_add2,''))
	ELSE trim(Coalesce(e.resident_address_2,'')) END as mailing_address_2
,CASE WHEN v.chk_addr_flag='Y' then trim(Coalesce(f.billing_add3,''))
	ELSE trim(Coalesce(e.resident_address_3,'')) END as mailing_address_3
,CASE WHEN v.chk_addr_flag='Y' then substr(trim(Coalesce(f.city,'')),1,30)
	ELSE substr(trim(Coalesce(e.resident_city,'')),1,30) END as mailing_address_city
,CASE WHEN v.chk_addr_flag='Y' then substr(trim(Coalesce(mcs.state_province_code,'')),1,10)
	ELSE substr(trim(Coalesce(e.resident_state_code,'')),1,10) END  as mailing_address_province
,CASE WHEN v.chk_addr_flag='Y' then trim(Coalesce(f.zip_code,''))
	ELSE trim(Replace(e.resident_postal_code,',','.')) END  as mailing_address_postal_code
,CASE WHEN v.chk_addr_flag='Y' then trim(Coalesce(mcs.country_code,''))
	ELSE trim(Coalesce(e.resident_country_code,'')) END as  mailing_address_country
,trim(Replace(Replace(Replace(v.voucher_comments,'''',' '),',','.'),'"',' ')) as check_comment
,coalesce(v.ytd_gross_amount,0) as Check_Gross_Amount_YTD
, 0 as Net_Amount_YTD
,'000000000000000000000' as  micr
,v.source_change_ts as create_timestamp
,timezone('UTC'::text, now()) as update_timestamp
,substring(v.work_tax_region,1,2) as Work_Region
,substring( v.resident_tax_region,1,2) as Residence_Region
,v.tax_days as Tax_day
,v.work_days as work_day
,v.last_worked_date as Last_Work_Date
,CASE WHEN v.chk_addr_flag = 'Y' then 'Y'else 'N' END  as is_check_to_agent
,'EP' as Primary_SRC_System 
,'USD' as Currency_Code
,'United States Dollar' as Currency_Description
,coalesce(dd.deduction_amount,0) as Total_Deduction_Amount  --Non direct deposit
,coalesce(dd.deduction_amount_ytd,0) as Total_Deduction_Amount_YTD --Non direct deposit
,0.0000 as total_benefit_amount_ytd
,trim(coalesce(case WHEN em.preferred_job_title >= ' ' then em.preferred_job_title 
					else NULL end,''))  as Job_Title 
,trim(em.occupation_code_job_title) as OCC_Job_Title
,em.affiliation as affiliation_code -- needed for employment_key update
,em."local" as union_local_id -- needed for employment_key update
,Round(coalesce(v.net_amount,0),4) + round(Coalesce(d.direct_deduction_amount,0),4) as net_amount
,coalesce(d.direct_deduction_amount ,0) as Direct_Deposit_Amount
,coalesce(fb_ee.FIT_Subject_Amount,0) as FIT_Subject_Amount
,coalesce(fb_ee.Total_Tax_Amount,0) as Total_Tax_Amount
,coalesce(fb_ee.Total_Tax_Amount_YTD,0) as Total_Tax_Amount_YTD
,coalesce(fb_ee.total_benefit_amount ,0) as total_benefit_amount
,round(coalesce(p.pay_hours, 0),2) as Total_hours_paid
,c.prod_name  as production_name
,c.prod_comp  as production_company_name
,(c.business_registry_no_001 || c.business_registry_no_002 ||
		  c.business_registry_no_003 || c.business_registry_no_004 ||
		  c.business_registry_no_005 || c.business_registry_no_006) as Client_BRN
,trim(coalesce(case WHEN c.is_exactuals_client = ' ' then c.is_exactuals_client else 'N' end,'N'))  as is_exactual
-- comment out week_ending_date till it get approval in prod
--,v.process_week_ending_date as week_ending_date
,timezone('UTC'::text, now()) as change_ts
from {ep_analytics_schema}.{epus_voucher_tab} v 
LEFT JOIN {isam_schema}.{isam_prhbnk_tab} bf 
        ON v.voucher_transaction_no = bf.chk_trans_no
            and v.check_number = bf.chk_no ::varchar
            and v.tax_year = bf.tax_year
left join (select internal_invoice_number ,voucher_transaction_no , tax_year
			 ,sum(coalesce(deduction_amount,0)) as deduction_amount 
			 ,sum(coalesce(ytd_amount,0)) as deduction_amount_ytd
		from {ep_analytics_schema}.{epus_deduction_tab}
where change_ts >= current_timestamp at time zone '{time_zone}' - interval '{interval}'
    and deduction_code NOT IN (
        '37','472','497','503','508','509','510','518','521','522','526',
        '530','531','543','544','545','546','567','568','582','583','600','601'
    ) 
		group by internal_invoice_number ,voucher_transaction_no,tax_year) dd 
	on v.voucher_transaction_no =dd.voucher_transaction_no 
	and v.internal_invoice_number =dd.internal_invoice_number
and v.tax_year=dd.tax_year 
left join fringe_ee fb_ee
	on v.voucher_transaction_no =fb_ee.voucher_transaction_no 
	and v.internal_invoice_number =fb_ee.internal_invoice_number 
	and v.tax_year =fb_ee.tax_year
left join (select tax_year ,internal_invoice_number , voucher_transaction_no 
			, sum(pay_hours )  as pay_hours
			from {ep_analytics_schema}.{epus_paydetail_tab} 
			where change_ts >= current_timestamp at time zone '{time_zone}' - interval '{interval}'
			group by tax_year ,internal_invoice_number , voucher_transaction_no) p
	on v.voucher_transaction_no =p.voucher_transaction_no 
	and v.internal_invoice_number =p.internal_invoice_number 
	and v.tax_year =p.tax_year              
left join (select distinct trim(fid_acronym) as fid_acronym
			,trim(fid_name) as fid_name, group_no,fid_co_no as fid_co_no 
			,billing_add1,billing_add2,billing_add3,city,zip_code,state
	from {isam_schema}.{isam_prtnam_tab}) f 
	on v.fid=cast(lpad(f.group_no ::text, 4, '0')||'-'||f.fid_co_no  as varchar)
	and trim(v.resident_tax_state_code) = trim(f.state)
left join(select distinct trim(name) as name_desc, group_no,fid_co_no 
    from  {isam_schema}.{isam_prtfid_tab} )rf
	on v.fid=cast(lpad(rf.group_no ::text, 4, '0')||'-'||rf.fid_co_no  as varchar)
left join {ep_analytics_schema}.{epus_employee_tab} e 
	on v.payroll_employee_id =e.payroll_employee_id 
left join(select distinct state_province_code, country_code 
	from  {ep_analytics_schema}.{epus_master_country_state_codes_tab}) mcs
    on  v.resident_tax_state_code = mcs.state_province_code
and v.resident_tax_country_code =mcs.country_code 
left join {isam_schema}.{isam_prtd01_tab} c
	on v.client_id =c.client_no :: text
left join {ep_analytics_schema}.{epus_employment_tab} em
	on v.employment_id = em.employment_id 
left join (select internal_invoice_number ,voucher_transaction_no , tax_year
			 ,sum(coalesce(deduction_amount,0)) as direct_deduction_amount 
			 from {ep_analytics_schema}.{epus_deduction_tab}
where change_ts >= current_timestamp at time zone '{time_zone}' - interval '{interval}'
    and deduction_code IN (
        '37','472','497','503','508','509','510','518','521','522','526',
        '530','531','543','544','545','546','567','568','582','583','600','601'
    ) 
		group by internal_invoice_number ,voucher_transaction_no,tax_year) d 
	on v.voucher_transaction_no =d.voucher_transaction_no 
	and v.internal_invoice_number =d.internal_invoice_number
and v.tax_year=d.tax_year 
WHERE v.change_ts >= current_timestamp at time zone '{time_zone}' - interval '{interval}'
and v.check_type_code='9' and trim(v.payroll_source)='EP USA'
;
"""
# print(SELECT_QUERY_USA)

SELECT_QUERY_CANADA = f"""
select  Trim(v.primary_src_system)||trim(cast(coalesce(v.tax_year,2019) as varchar(10)))||trim(coalesce(v.trans_num,' '))||
		 v.prt_co_id ||v.fid_id ||v.client_id||coalesce(v.employee_id  ,'0000000000')|| trim(coalesce(v.check_number ,'00000000')) 
 as pwe_check_id
,v.tax_year  
,v.trans_num :: text
,v.client_id :: text
,v.employee_id :: text as pwe_Employee_id
,v.prt_co_id :: text
,v.check_number 
,v.check_date 
,v.check_type as check_type_code
,case when v.check_type = '0' then  'YTD Check'
     when v.check_type = '1' then 'Adjustment Check' 
     when v.check_type = '4' then 'Void/Cancel' 
     when v.check_type = '5' then 'Manual Issue'
     when v.check_type = '7' then 'Replacement Check'
     when v.check_type = '8' then 'Net Check'
     when v.check_type = '9' then 'Computer Issue'
     when v.check_type = 'Reg' then 'Computer Issue' 
     when v.check_type = 'Void' then 'Void/Cancel' 
    else '' end as check_type_desc
,v.Bank_Check_status_Code as check_status_code
,v.Bank_Check_Status_Description as check_status_desc
,v.process_date as Check_Process_Date
,v.pay_period_start_date  as PayPeriod_Begin_Date 
,v.Pay_Period_End_Date as PayPeriod_End_Date
,v.Process_Date as Image_Date
,Trim(cast(v.fid_id as Varchar(15))) as  fid_id
,f.fid_name 
,''  as fid_desc
,round(coalesce(v.gross_amt,0),4) as check_gross_amount
,round(coalesce(v.net_amt,0),4) as check_Amount
,trim(replace(e.first_name ,',','.'))||' '|| trim(replace(e.last_name ,',','.')) as check_payee
,trim(Coalesce(ea.addr1,''))  as mailing_address_1
,trim(Coalesce(ea.addr2,''))  as mailing_address_2
,trim(Coalesce(ea.addr3,''))  as mailing_address_3
,substr(trim(Coalesce(ea.city ,'')),1,30) as mailing_address_city
--,substr(trim(Coalesce(m.description ,'')),1,10)  as mailing_address_province
,trim(Coalesce(m.alt_name ,'')) as mailing_address_province
,trim(replace(ea.postal_code ,',','.')) as mailing_address_postal_code
,trim(coalesce(m.iso3_alpha_code  ,''))  as  mailing_address_country
,trim(Replace(replace(replace(v."comments" ,'''',' '),',','.'),'"',' ')) as check_comment
,0.00 as Check_Gross_Amount_YTD
,0 as Net_Amount_YTD
,'000000000000000000000' as  micr
,timezone('UTC'::text, now()) as create_timestamp
,timezone('UTC'::text, now()) as update_timestamp
,coalesce(substr(v.work_tax_region_code,1,2),'') as Work_Region 
,coalesce(substr(v.residnt_tax_region_code,1,2),'') as Residence_Region
,0 as Tax_day
,v.work_days as work_day
,v.last_worked_date as Last_Work_Date
,'N' as is_check_to_agent
,v.primary_src_system
,v.currency_code as Currency_Code
,trim(coalesce(cd.ep_currency_description, '')) as Currency_Description
,coalesce(vd.total_ded_amount, 0) as Total_Deduction_Amount --Non direct deposit
,coalesce (vd.total_ytd_ded_amount,0) as Total_Deduction_Amount_YTD --Non direct deposit
,0.0000 as total_benefit_amount_ytd
,trim(coalesce(case WHEN v.job_title >= ' ' then v.job_title else NULL end,''))  as Job_Title
,trim(coalesce(case WHEN v.job_title >= ' ' then v.job_title else NULL end,''))  as OCC_Job_Title
,v.affiliation_id as affiliation_Code
,v.local_id as union_local_id
,round(coalesce(v.net_amt,0),4) + round(Coalesce(dd.deduction_amount ,0),4) as net_amount
,round(coalesce(dd.deduction_amount,0),4) as Direct_Deposit_Amount
,0.00 as FIT_Subject_Amount
,coalesce(vt.Total_Tax_Amount,0) as Total_Tax_Amount
,coalesce(vt.Total_Tax_Amount_YTD,0) as Total_Tax_Amount_YTD
,coalesce(vb.total_benefit_amount,0) as total_benefit_amount
,round(coalesce(pd.pay_hours,0),2) as total_hours_paid
,trim(Replace(Replace(c.prod_name,'"',' '),',','')) as production_name
,trim(Replace(Replace(c.prod_co_name,'"',' '),',','')) as production_company_name
,'' as Client_BRN
,'N'  as is_exactual
-- comment out week_ending_date till it get approval in prod
--,v.week_ending_date as week_ending_date
,timezone('UTC'::text, now()) as change_ts
from {ep_canada_schema}.{epcn_voucher_tab} v
left join {ep_canada_schema}.{epcn_fid_tab} f on v.fid_id = f.fid_id 
left join (select voucher_id,sum(deduction_amt) as total_ded_amount, sum(ytd_amount) as total_ytd_ded_amount 
			   from {ep_canada_schema}.{epcn_vch_ded_tab} 
			   where change_ts >= current_date --current_timestamp at time zone '{time_zone}' - interval '{interval}'
			   group by voucher_id ) vd on v.voucher_id = vd.voucher_id 
left join {ep_canada_schema}.{epcn_employee_tab} e on v.employee_id = e.employee_id 
left join {ep_canada_schema}.{epcn_emp_addr_tab} ea on v.employee_id = ea.employee_id 
left join {ep_canada_schema}.{epcn_client_tab} c on v.client_id = c.client_id and trim(c.primary_src_system)='EPCN'
left join {ep_analytics_schema}.{epa_master_region_tab} m
	on ea.country_id = m.country_code and ea.region_code = trim(m.alt_name) 
left join (select voucher_id 
				,sum(amount) as Total_Tax_Amount
				,sum(ytd_amt) as Total_Tax_Amount_YTD
			from {ep_canada_schema}.{epcn_vch_tax_tab} 
			where tax_burden ='EE'
            and change_ts >= current_date --current_timestamp at time zone '{time_zone}' - interval '{interval}'
			group by voucher_id ) vt on vt.voucher_id = v.voucher_id 
left join (select voucher_id , sum(amount) as total_benefit_amount
			from {ep_canada_schema}.{epcn_vch_ben_summ_tab}
			where change_ts >= current_date --current_timestamp at time zone '{time_zone}' - interval '{interval}'
			group by voucher_id) vb on v.voucher_id = vb.voucher_id 
left join (select voucher_id ,sum(hours) as pay_hours 
			from {ep_canada_schema}.{epcn_vch_paydetail_tab}
			where change_ts >= current_date --current_timestamp at time zone '{time_zone}' - interval '{interval}'          
			group by voucher_id ) pd on v.voucher_id = pd.voucher_id 
left join (select check_number  ,voucher_transaction_no 
			   ,sum(deposit_amount) as deduction_amount  
		from {ep_analytics_schema}.{epus_direct_deposit_tab}
		group by check_number  ,voucher_transaction_no,check_number) dd  
	on v.trans_num  =dd.voucher_transaction_no 
	and v.check_number  = dd.check_number
left join (select distinct ep_currency_code,ep_currency_description 
    from {stg_schema}.{currency_description_tab}) cd 
    on v.currency_code = cd.ep_currency_code
where v.change_ts >= current_date --current_timestamp at time zone '{time_zone}' - interval '{interval}'
and v.check_type='9' and trim(v.primary_src_system)='EPCN'
;
"""

# print(SELECT_QUERY_CANADA)
