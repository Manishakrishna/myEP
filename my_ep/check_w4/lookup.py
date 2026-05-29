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
eptax_fid_tax_authority_tab = config['EPTAX_FID_TAX_AUTHORITY_TAB']
ep_analytics_employer_tab = config['EP_ANALYTICS_EMPLOYER_TAB']
master_country_state_codes_tab = config['MASTER_COUNTRY_STATE_CODES_TAB']
marital_stat_type_tab= config['MARITAL_STAT_TYPE_TAB']
isam_prtnam_tab = config['ISAM_PRTNAM_TAB']
isam_streaming_prwvcs_tab = config['ISAM_STREAMING_PRWVCS_TAB']


def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent.parent.parent


with open(f'{get_project_root_path()}/config/config_timeinterval.yaml') as fp:
    config_timinterval = yaml.safe_load(fp)

time_zone = config_timinterval['TIME_ZONE']
interval = config_timinterval['MY_EP_INTERVAL']


SELECT_QUERY = f"""
    WITH withholding_desc AS (
    SELECT * FROM (
        VALUES
        ('0','Normal'),
        ('1','Additional Percentage'),
        ('2','Flat Percentage'),
        ('3','Additional Amount'),
        ('5','Exempt'),
        ('6','Status Field Lock')
    ) AS t(code, description))
	, w4_alt_col_label as (select * from  {stg_schema}.{stg_w4_alt_col_label_tab} )
    , w4_alt_col_label_list as (select * from {stg_schema}.{stg_w4_alt_col_label_list_tab})
    ,w4_col_usage as (select * from {stg_schema}.{stg_w4_col_usage_tab})
select
trim(cast(coalesce(v.tax_year ,2019) as varchar(10)))||trim(coalesce(v.voucher_transaction_no  ,' ')) || (left(v.fid,4))::int ||substring(v.fid,6)  ||trim(cast(v.client_id  as varchar(10)))||
				coalesce(substring(v.payroll_employee_id,6) ,'0000000000')|| trim(coalesce(v.check_number,'00000000'))
			 as pwe_check_id
    ,jsonb_build_object(
        'pweCheckId', trim(cast(coalesce(v.tax_year ,2019) as varchar(10)))||trim(coalesce(v.voucher_transaction_no  ,' ')) || (left(v.fid,4))::int ||substring(v.fid,6)  ||trim(cast(v.client_id  as varchar(10)))||
				coalesce(substring(v.payroll_employee_id,6) ,'0000000000')|| trim(coalesce(v.check_number,'00000000')),
        'taxAuthority', jsonb_build_object(
            'w4', jsonb_agg(
                jsonb_build_object(
                    'taxAuthoId', coalesce(ww.tax_state_code,''),
                    'taxAuthoW4', jsonb_build_object(
                        'adjAmt', to_char(coalesce(ww.other_deduction_amount,0),'FM9999999990.0000'),
                        'calcMode', coalesce(s.calc_mode,'REG'),
                        'depCount', coalesce(ww.dependent_count,0),
                        'is2020W4', (ww.is_2020_withholding_used='Y'),
                        'isExempt', (ww.is_exempt='Y'),
                        'adjAmtLbl', CASE WHEN left(s.state_info,1)='W' THEN coalesce(sfn7w.alt_col_label, fn7.defualt_ui_label)
                                          WHEN left(s.state_info,1)='R' THEN coalesce(sfn7r.alt_col_label, fn7.defualt_ui_label)
                                          ELSE fn7.defualt_ui_label END,
                        'depUnder17', to_char(coalesce(ww.dependent_under17_amount,0),'FM9999999990.0000'),
                        'depCountLbl', CASE WHEN left(s.state_info,1)='W' THEN coalesce(sfn1w.alt_col_label, fn1.defualt_ui_label)
                                             WHEN left(s.state_info,1)='R' THEN coalesce(sfn1r.alt_col_label, fn1.defualt_ui_label)
                                             ELSE fn1.defualt_ui_label END,
                        'isExemptLbl', CASE WHEN left(s.state_info,1)='W' THEN coalesce(sfn8w.alt_col_label, fn8.defualt_ui_label)
                                             WHEN left(s.state_info,1)='R' THEN coalesce(sfn8r.alt_col_label, fn8.defualt_ui_label)
                                             ELSE fn8.defualt_ui_label END,
                        'otherDedAmt', to_char(coalesce(ww.other_deduction_amount,0),'FM9999999990.0000'),
                        'otherDepAmt', to_char(coalesce(ww.other_dependent_amount,0),'FM9999999990.0000'),
                        'otherIncAmt', to_char(coalesce(ww.other_income_amount,0),'FM9999999990.0000'),
                        'totalDepAmt', to_char(coalesce(ww.total_dependent_amount,0),'FM9999999990.0000'),
                        'withldgCode', coalesce(ww.withholding_code,''),
                        'depUnder17Lbl', CASE WHEN left(s.state_info,1)='W' THEN coalesce(sfn2w.alt_col_label, fn2.defualt_ui_label)
                                               WHEN left(s.state_info,1)='R' THEN coalesce(sfn2r.alt_col_label, fn2.defualt_ui_label)
                                               ELSE fn2.defualt_ui_label END,
                        'isJobMultiple', (ww.is_job_multiple='Y'),
                        'isdepCountUsed', (wcu1.is_used=1),
                        'otherDedAmtLbl', CASE WHEN left(s.state_info,1)='W' THEN coalesce(sfn7w.alt_col_label, fn7.defualt_ui_label)
                                                WHEN left(s.state_info,1)='R' THEN coalesce(sfn7r.alt_col_label, fn7.defualt_ui_label)
                                                ELSE fn7.defualt_ui_label END,
                        'otherDepAmtLbl', CASE WHEN left(s.state_info,1)='W' THEN coalesce(sfn3w.alt_col_label, fn3.defualt_ui_label)
                                                WHEN left(s.state_info,1)='R' THEN coalesce(sfn3r.alt_col_label, fn3.defualt_ui_label)
                                                ELSE fn3.defualt_ui_label END,
                        'otherIncAmtLbl', CASE WHEN left(s.state_info,1)='W' THEN coalesce(sfn6w.alt_col_label, fn6.defualt_ui_label)
                                                WHEN left(s.state_info,1)='R' THEN coalesce(sfn6r.alt_col_label, fn6.defualt_ui_label)
                                                ELSE fn6.defualt_ui_label END,
                        'totalDepAmtLbl', CASE WHEN left(s.state_info,1)='W' THEN coalesce(sfn5w.alt_col_label, fn5.defualt_ui_label)
                                                WHEN left(s.state_info,1)='R' THEN coalesce(sfn5r.alt_col_label, fn5.defualt_ui_label)
                                                ELSE fn5.defualt_ui_label END,
                        'withldgAdjCode', coalesce(ww.withholding_code,''),
                        'withldgAdjDesc', wd.description,
                        'withldgCodeLbl', CASE WHEN left(s.state_info,1)='W' THEN coalesce(sfn4w.alt_col_label, fn4.defualt_ui_label)
                                               WHEN left(s.state_info,1)='R' THEN coalesce(sfn4r.alt_col_label, fn4.defualt_ui_label)
                                               ELSE fn4.defualt_ui_label END,
                        'extraWithldgAmt', to_char(coalesce(ww.extra_withholding_amount,0),'FM9999999990.0000'),
                        'isdepUnder17Used', (wcu2.is_used=1),
                        'isotherDepAmtUsed', (wcu3.is_used=1),
                        'iswithldgCodeUsed', (wcu4.is_used=1),
                        'maritalStatusCode', ww.marital_status_code,
                        'maritalStatusDesc', ms.description
                    ),
                    'empLastName', e.last_name,
                    'empFirstName', e.first_name,
                    'empMiddleName', coalesce(e.middle_name,''),
                    'employeeAddress', jsonb_build_object(
                        'homeAddress', e.resident_address_1,
                        'cityStateZip', concat_ws(' ', e.resident_city, e.resident_state, e.resident_postal_code)
                    ),
                    'employerAddress', jsonb_build_object(
                        'addressZip', p.zip_code,
                        'addressCity', p.city,
                        'addressLine1', p.billing_add1,
                        'addressLine2', coalesce(p.billing_add2,''),
                        'addressLine3', coalesce(p.billing_add3,''),
                        'addressState', p.state,
                        'addressCountry', p.country
                    ),
                    'employerName', p.fid_name,
                    'employerFedTaxId', p.federal_id,
                    'taxRateApplyCode', CASE WHEN s.state_info='AA' THEN 'F'
                                             WHEN s.state_info='WK' THEN 'W'
                                             WHEN s.state_info='RS' THEN 'R'
                                             ELSE 'U' END,
                    'taxRateApplyDesc', CASE WHEN s.state_info='AA' THEN 'Federal'
                                             WHEN s.state_info='WK' THEN 'Work State'
                                             WHEN s.state_info='RS' THEN 'Resident State'
                                             ELSE 'Unknown' END,
                    'taxAuthoCountryCode', v.work_tax_country_code,
                    'taxAuthoCountryName', concat_ws(' - ', v.work_tax_country_code, csc.country_name),
                    'employerSuiStateTaxId', coalesce(fta.tax_id_number,''),
                    'employerSuiContactEmail', '',
                    'employerSuiContactPhone', coalesce(p.sui_phone_no,'')
                )
            )
        )
    ) ::text AS w4_data
    , timezone('UTC'::text, now()) as change_ts
from {ep_analytics_schema}.{ep_analytics_voucher_tab} v
    join {ep_analytics_schema}.{ep_analytics_w4_withholding_tab} ww  
        on  v.voucher_transaction_no  = ww.voucher_transaction_no and ww.tax_year = v.tax_year
        and source_table ='VCH_WITHLDG_AUTHORITY'
    LEFT JOIN withholding_desc wd ON ww.withholding_code = wd.code
    left join (SELECT LPAD(group_no::varchar,4,'0') || '-' || fid_co_no as fid, fid_name,federal_id
                           , billing_add1, billing_add2, billing_add3, city, state, zip_code, sui_phone_no,
                            CASE WHEN state = 'UK' THEN 'United Kingdom' ELSE 'USA' END as country
                        FROM {isam_schema}.{isam_prtnam_tab} where site='CA') p 
            on p.fid = v.fid
    left join {ep_analytics_schema}.{marital_stat_type_tab} ms
        on trim(ww.marital_status_code)  = trim(ms.alt_name)
    left join (select vch_trans_no,UPPER(RTRIM(SUBSTR(info,9,4))) as calc_mode
            , UPPER(SUBSTR(info,1,2)) as state_info, tax_year, UPPER(substring(record_type,7,2)) as tax_state_code
        from {isam_streaming_schema}.{isam_streaming_prwvcs_tab}) s 
        on v.voucher_transaction_no  = s.vch_trans_no  and s.tax_year = v.tax_year
        and ww.tax_state_code = s.tax_state_code
    left join {ep_analytics_schema}.{ep_analytics_employee_tab} e 
            on e.payroll_employee_id = v.payroll_employee_id
    left join (select distinct country_code, CASE WHEN trim(country_name) = 'United States' THEN 'USA' ELSE country_name END AS country_name 
            from {ep_analytics_schema}.{master_country_state_codes_tab}) csc 
        on trim(csc.country_code) = trim(v.work_tax_country_code)                    
    LEFT Join w4_alt_col_label sfn1w
        on (sfn1w.field_no=1 and sfn1w.ep_province_id = v.work_tax_state_code)
    LEFT Join w4_alt_col_label sfn1r
        on (sfn1r.field_no=1 and sfn1r.ep_province_id = v.resident_tax_state_code)  
    LEFT Join w4_alt_col_label_list fn1
        on fn1.field_no=1
    LEFT Join w4_alt_col_label sfn2w
        on (sfn2w.field_no=2  and sfn2w.ep_province_id = v.work_tax_state_code)
    LEFT Join w4_alt_col_label sfn2r
        on (sfn2r.field_no=2  and sfn2r.ep_province_id = v.resident_tax_state_code)
    LEFT Join w4_alt_col_label_list fn2
        on fn2.field_no=2
    LEFT Join w4_alt_col_label sfn3w
        on (sfn3w.field_no=3 and sfn3w.ep_province_id = v.work_tax_state_code)
    LEFT Join w4_alt_col_label sfn3r
        on (sfn3r.field_no=3 and sfn3r.ep_province_id = v.resident_tax_state_code)  
    LEFT Join w4_alt_col_label_list fn3
        on fn3.field_no=3
    LEFT Join w4_alt_col_label sfn4w
        on (sfn4w.field_no=4  and sfn4w.ep_province_id = v.work_tax_state_code)
    LEFT Join w4_alt_col_label sfn4r
        on (sfn4r.field_no=4  and sfn4r.ep_province_id = v.resident_tax_state_code) 
    LEFT Join w4_alt_col_label_list fn4
        on fn4.field_no=4
    LEFT Join w4_alt_col_label sfn5w
        on (sfn5w.field_no=5  and sfn5w.ep_province_id = v.work_tax_state_code)
    LEFT Join w4_alt_col_label sfn5r
        on (sfn5r.field_no=5  and sfn5r.ep_province_id = v.resident_tax_state_code)
    LEFT Join w4_alt_col_label_list fn5
        on fn5.field_no=5
    LEFT Join w4_alt_col_label sfn6w
        on (sfn6w.field_no=6  and sfn6w.ep_province_id = v.work_tax_state_code) 
    LEFT Join w4_alt_col_label sfn6r
        on (sfn6r.field_no=6  and sfn6r.ep_province_id = v.resident_tax_state_code) 
    LEFT Join w4_alt_col_label_list fn6
        on fn6.field_no=6
    LEFT Join w4_alt_col_label sfn7w
        on (sfn7w.field_no=7  and sfn7w.ep_province_id = v.work_tax_state_code)
    LEFT Join w4_alt_col_label sfn7r
        on (sfn7r.field_no=7  and sfn7r.ep_province_id= v.resident_tax_state_code)
    LEFT Join w4_alt_col_label_list fn7
        on fn7.field_no=7	
    LEFT Join w4_alt_col_label sfn8w
        on (sfn8w.field_no=8  and sfn8w.ep_province_id = v.work_tax_state_code)
    LEFT Join w4_alt_col_label sfn8r
        on (sfn8r.field_no=8  and sfn8r.ep_province_id = v.resident_tax_state_code)
    LEFT Join w4_alt_col_label_list fn8
        on fn8.field_no=8
    --LEFT Join {ep_analytics_schema}.{ep_analytics_w4_col_usage_tab} wcu 
   --     on wcu.ep_province_id = v.work_tax_state_code
    LEFT Join w4_col_usage wcu1
        on (wcu1.field_no = 1 and wcu1.ep_province_id = v.work_tax_state_code
        and wcu1.ep_country_id = v.work_tax_country_code) 
    LEFT Join w4_col_usage wcu2
        on (wcu2.field_no = 2 and wcu2.ep_province_id = v.work_tax_state_code
        and wcu2.ep_country_id = v.work_tax_country_code) 
    LEFT Join w4_col_usage wcu3
        on (wcu3.field_no = 3 and wcu3.ep_province_id = v.work_tax_state_code
        and wcu3.ep_country_id = v.work_tax_country_code)
    LEFT Join w4_col_usage wcu4
        on (wcu4.field_no = 4 and wcu4.ep_province_id = v.work_tax_state_code            	
        and wcu4.ep_country_id = v.work_tax_country_code) 
    LEFT Join w4_col_usage wcu5
        on (wcu5.field_no = 5 and wcu5.ep_province_id = v.work_tax_state_code
        and wcu5.ep_country_id = v.work_tax_country_code) 
    LEFT Join w4_col_usage wcu6
        on (wcu6.field_no = 6 and wcu6.ep_province_id = v.work_tax_state_code
        and wcu6.ep_country_id = v.work_tax_country_code) 
    LEFT Join w4_col_usage wcu7
        on (wcu7.field_no = 7 and wcu7.ep_province_id = v.work_tax_state_code
        and wcu7.ep_country_id = v.work_tax_country_code) 
    LEFT Join w4_col_usage wcu8
        on (wcu8.field_no = 8 and wcu8.ep_province_id = v.work_tax_state_code
        and wcu8.ep_country_id = v.work_tax_country_code)
    LEFT Join {eptax_schema}.{eptax_fid_tax_authority_tab} fta
        on fta.ss_tax_region_id=  v.sui_tax_state_code||'SUI'  
        and (fta.ss_parent_company_id :: varchar || fta.ss_fid_id:: varchar) = concat(split_part(v.fid,'-',1)::int, split_part(v.fid,'-',2))
    where v.change_ts >= current_timestamp at time zone '{time_zone}' - interval '{interval}'
    group by v.tax_year,v.voucher_transaction_no,v.fid,v.client_id,v.payroll_employee_id,v.check_number,v.payroll_source
;
"""

# print(SELECT_QUERY)
