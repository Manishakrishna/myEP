from pathlib import Path
import yaml

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent


with open(f'{get_project_root_path()}/config.yaml') as fp:
    config = yaml.safe_load(fp)


tgt_schema = config['TGT_SCHEMA']
isam_streaming_schema = config['ISAM_STREAMING_SCHEMA']
isam_schema = config['ISAM_SCHEMA']
ep_analytics_schema = config['EP_ANALYTICS_SCHEMA']
stg_schema = config['STG_SCHEMA']
eptax_schema= config['EP_TAX_SCHEMA']


ep_analytics_voucher_tab = config['EP_ANALYTICS_VOUCHER_TAB']
eptax_tax_region_tab = config['EPTAX_TAX_REGION_TAB']
ep_analytics_w4_withholding_tab = config['EP_ANALYTICS_W4_WITHHOLDING_TAB']
stg_w4_alt_col_label_tab = config['STG_W4_ALT_COL_LABEL_TAB']
stg_w4_alt_col_label_list_tab = config['STG_W4_ALT_COL_LABEL_LIST_TAB']
stg_w4_col_usage_tab = config['STG_W4_COL_USAGE_TAB']
ep_analytics_employee_tab = config['EP_ANALYTICS_EMPLOYEE_TAB']
ep_analytis_employment_tab = config['EP_ANALYTICS_EMPLOYMENT_TAB']
eptax_fid_tax_authority_tab = config['EPTAX_FID_TAX_AUTHORITY_TAB']
ep_analytics_employer_tab = config['EP_ANALYTICS_EMPLOYER_TAB']
master_country_state_codes_tab = config['MASTER_COUNTRY_STATE_CODES_TAB']
marital_stat_type_tab = config['MARITAL_STAT_TYPE_TAB']
isam_prtnam_tab = config['ISAM_PRTNAM_TAB']

"""Add marital_stat_type tabl in ep_analytics schema"""

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent.parent.parent


with open(f'{get_project_root_path()}/config/config_timeinterval.yaml') as fp:
    config_timinterval = yaml.safe_load(fp)

time_zone = config_timinterval['TIME_ZONE']
interval = config_timinterval['MY_EP_INTERVAL']

SELECT_QUERY = f"""
    with w4_alt_col_label 
            as (select * from  {stg_schema}.{stg_w4_alt_col_label_tab} )
            , w4_alt_col_label_list as (select * from {stg_schema}.{stg_w4_alt_col_label_list_tab})
        select trim(cast(coalesce(v.tax_year ,2019) as varchar(10)))||trim(coalesce(v.voucher_transaction_no  ,' ')) || (left(v.fid,4))::int ||substring(v.fid,6)  ||trim(cast(v.client_id  as varchar(10)))||
				coalesce(substring(v.payroll_employee_id,6) ,'0000000000')|| trim(coalesce(v.check_number,'00000000'))
			 as pwe_check_id        
            ,TRIM(Replace(coalesce(e.first_name,''),'"','"')) as w4_first_name
            ,TRIM(Replace(coalesce(e.middle_name,''),'"','"')) as w4_middle_name
            ,TRIM(Replace(coalesce(e.last_name,''),'"','"')) as w4_last_name
            ,ms1.mar_status_type_id as w4_fed_filing_status
            ,ms1.description  as w4_fed_filing_status_desc
            ,ms2.mar_status_type_id as w4_st_filing_status
            ,ms2.description  as w4_st_filing_status_desc
            ,'0' as is_last_name_diff_in_ss_card
            ,Replace(Replace(Replace(Trim(Coalesce(e.resident_address_1,'')),'\:','/:'),'C\O','C/O'),'','/')||' '||Replace(Replace(Trim(Coalesce(e.resident_address_2,'')),'','/'),'C\O','C/O')||' '|| Replace(Replace(Trim(Coalesce(e.resident_address_3,'')),'','/'),'C\O','C/O') as w4_home_address
            ,case WHEN e.resident_city >= ' ' then Replace(Trim(Coalesce(e.resident_city,'')),'"','') 
		                else '' end||' '||Replace(Trim(Coalesce(e.resident_state,'')),'"','')||' '||Replace(Trim(Coalesce(e.resident_postal_code,'')),'"','') as w4_city_state_and_zip
            ,CASE WHEN ww.w4_withholding_level= 'FEDERAL' then dependent_count else 0 end as fed_total_allowance
            ,CASE WHEN ww.w4_withholding_level= 'FEDERAL' then extra_withholding_amount else 0 end as fed_additional_withhold_amount
            ,CASE WHEN ww.w4_withholding_level= 'STATE' then dependent_count else 0 end as st_total_allowance
            ,CASE WHEN ww.w4_withholding_level= 'STATE' then extra_withholding_amount else 0 end as st_additional_withhold_amount
            ,CASE WHEN ww.is_exempt='Y' then 'true' else 'false' end as is_exempt
            ,TRIM(Replace(p.fid_name,'"','"')) as employer_name
            ,TRIM(Replace(coalesce(p.billing_add1,''),'"','"')) as employer_address_line_1
            ,TRIM(Replace(coalesce(p.billing_add2,''),'"','"')) as employer_address_line_2
            ,TRIM(Replace(coalesce(p.billing_add3,''),'"','"')) as employer_address_line_3
            ,TRIM(Replace(coalesce(p.city,''),'"','"')) as employer_city
            ,TRIM(Replace(coalesce(p.state,''),'"','"')) as employer_province
            ,TRIM(Replace(coalesce(p.zip_code,''),'"','"')) as employer_postal_code
            ,TRIM(Replace(coalesce(p.country,''),'"','"')) as employer_country
            ,em.hire_date as employment_date -- hire date from employment (sub_master)
            ,TRIM(Coalesce(p.federal_id,'')) as employer_fed_ein -- prtnam.federal_id
            ,fta.tax_id_number as employer_st_ein  
            ,Case WHEN ww.is_2020_withholding_used='Y' then 'true' else 'false' end as is_2020_w4
            ,Case WHEN ww.is_job_multiple='Y' then 'true' else 'false' end as is_two_job_total
            ,CASE WHEN coalesce(ww.dependent_under17_amount,0)=0 then '0' ELSE Coalesce(ww.dependent_under17_amount,0) END as dependents_under_17_amt
            ,CASE WHEN coalesce(ww.other_dependent_amount,0)=0 then '0' ELSE Coalesce(ww.other_dependent_amount,0) END as other_dependents_amt
            ,CASE WHEN coalesce(ww.total_dependent_amount,0)=0 then '0' ELSE Coalesce(total_dependent_amount,0) END as total_dependents_amt
            ,CASE WHEN coalesce(ww.other_income_amount,0)=0 then '0' ELSE Coalesce(ww.other_income_amount,0) END as other_income_amt
            ,CASE WHEN coalesce(ww.other_deduction_amount,0)=0 then '0' ELSE Coalesce(ww.other_deduction_amount,0) END as other_deduction_amt
            ,CASE WHEN coalesce(ww.extra_withholding_amount,0)=0 then '0' ELSE Coalesce(ww.extra_withholding_amount,0) END as extra_withholding_amt
            ,TRIM(Replace(coalesce(p.sui_phone_no,''),'"','"')) as employer_sui_contact_phone
            ,TRIM(Replace(coalesce(e.email,''),'"','"')) as employer_sui_contact_email
            ,timezone('UTC'::text, now()) as change_ts
        from {ep_analytics_schema}.{ep_analytics_voucher_tab} v
            left join (SELECT LPAD(group_no::varchar,4,'0') || '-' || fid_co_no as fid, fid_name, federal_id
                            , billing_add1, billing_add2, billing_add3, city, state, zip_code, sui_phone_no
                            ,CASE WHEN state = 'UK' THEN 'United Kingdom' ELSE 'USA' END as country
                                FROM {isam_schema}.{isam_prtnam_tab} where site='CA') p 
                    on p.fid = v.fid
            left join {ep_analytics_schema}.{ep_analytics_w4_withholding_tab} ww  
                on  v.voucher_transaction_no  = ww.voucher_transaction_no and ww.tax_year = v.tax_year
            left join {ep_analytics_schema}.{ep_analytics_employee_tab} e 
                    on e.payroll_employee_id = v.payroll_employee_id
            --left join (select distinct country_code, country_name 
              --  from {ep_analytics_schema}.{master_country_state_codes_tab}) csc 
                --    on csc.country_code = v.work_tax_country_code                    
            left join {ep_analytics_schema}.{ep_analytis_employment_tab} em
	            on em.employment_id = v.employment_id 
	        left join {ep_analytics_schema}.{marital_stat_type_tab} ms1
	            on trim(e.marital_federal) = trim(ms1.alt_name)   
	        left join {ep_analytics_schema}.{marital_stat_type_tab} ms2
                on trim(e.marital_stat) = trim(ms2.alt_name)   
            LEFT Join w4_alt_col_label sfn1w
                on (sfn1w.Field_No=1 and sfn1w.ep_province_id = v.work_tax_state_code)
            LEFT Join w4_alt_col_label sfn1r
                on (sfn1r.Field_No=1 and sfn1r.ep_province_id = v.resident_tax_state_code)  
            LEFT Join w4_alt_col_label_list fn1
                on fn1.Field_No=1
            LEFT Join w4_alt_col_label sfn2w
                on (sfn2w.Field_No=2  and sfn2w.ep_province_id = v.work_tax_state_code)
            LEFT Join w4_alt_col_label sfn2r
                on (sfn2r.Field_No=2  and sfn2r.ep_province_id = v.resident_tax_state_code)
            LEFT Join w4_alt_col_label_list fn2
                on fn2.Field_No=2
            LEFT Join w4_alt_col_label sfn3w
                on (sfn3w.Field_No=3 and sfn3w.ep_province_id = v.work_tax_state_code)
            LEFT Join w4_alt_col_label sfn3r
                on (sfn3r.Field_No=3 and sfn3r.ep_province_id = v.resident_tax_state_code)  
            LEFT Join w4_alt_col_label_list fn3
                on fn3.Field_No=3
            LEFT Join w4_alt_col_label sfn4w
                on (sfn4w.Field_No=4  and sfn4w.ep_province_id = v.work_tax_state_code)
            LEFT Join w4_alt_col_label sfn4r
                on (sfn4r.Field_No=4  and sfn4r.ep_province_id = v.resident_tax_state_code) 
            LEFT Join w4_alt_col_label_list fn4
                on fn4.Field_No=4
            LEFT Join w4_alt_col_label sfn5w
                on (sfn5w.Field_No=5  and sfn5w.ep_province_id = v.work_tax_state_code)
            LEFT Join w4_alt_col_label sfn5r
                on (sfn5r.Field_No=5  and sfn5r.ep_province_id = v.resident_tax_state_code)
            LEFT Join w4_alt_col_label_list fn5
                on fn5.Field_No=5
            LEFT Join w4_alt_col_label sfn6w
                on (sfn6w.Field_No=6  and sfn6w.ep_province_id = v.work_tax_state_code) 
            LEFT Join w4_alt_col_label sfn6r
                on (sfn6r.Field_No=6  and sfn6r.ep_province_id = v.resident_tax_state_code) 
            LEFT Join w4_alt_col_label_list fn6
                on fn6.Field_No=6
            LEFT Join w4_alt_col_label sfn7w
                on (sfn7w.Field_No=7  and sfn7w.ep_province_id = v.work_tax_state_code)
            LEFT Join w4_alt_col_label sfn7r
                on (sfn7r.Field_No=7  and sfn7r.ep_province_id= v.resident_tax_state_code)
            LEFT Join w4_alt_col_label_list fn7
                on fn7.Field_No=7	
            LEFT Join w4_alt_col_label sfn8w
                on (sfn8w.Field_No=8  and sfn8w.ep_province_id = v.work_tax_state_code)
            LEFT Join w4_alt_col_label sfn8r
                on (sfn8r.Field_No=8  and sfn8r.ep_province_id = v.resident_tax_state_code)
            LEFT Join w4_alt_col_label_list fn8
                on fn8.Field_No=8
            LEFT Join {stg_schema}.{stg_w4_col_usage_tab} wcu 
                on wcu.ep_province_id = v.work_tax_state_code
            left join {eptax_schema}.{eptax_fid_tax_authority_tab} fta
                on fta.ss_tax_region_id=  v.sui_tax_state_code||'SUI'  
                and (fta.ss_parent_company_id :: varchar || fta.ss_fid_id:: varchar) = concat(split_part(v.fid,'-',1)::int, split_part(v.fid,'-',2))
            where v.change_ts >= current_timestamp at time zone '{time_zone}' - interval '{interval}'
;
"""

# print(SELECT_QUERY)
