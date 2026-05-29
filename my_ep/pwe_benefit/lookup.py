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
eptax_schema= config['EP_TAX_SCHEMA']
ep_canada_schema = config['EP_CANADA_SCHEMA']
stg_schema = config['STG_SCHEMA']


ep_analytics_voucher_tab = config['EP_ANALYTICS_VOUCHER_TAB']
isam_prtpen_tab = config['ISAM_PRTPEN_TAB']
eptax_tax_region_tab = config['EPTAX_TAX_REGION_TAB']
ep_analytics_benefits_tab = config['EP_ANALYTICS_BENEFITS_TAB']
ep_analytics_fringe_ben_ee_tab = config['EP_ANALYTICS_FRINGE_BEN_EE_TAB']
ep_analytics_fringe_ben_er_tab = config['EP_ANALYTICS_FRINGE_BEN_ER_TAB']
master_subj_type = config['MASTER_SUBJ_TYPE']
ep_canada_voucher_tab = config['EP_CANADA_VOUCHER_TAB']
ep_canada_vch_benefit_summary_tab = config['EP_CANADA_VCH_BENEFIT_SUMMARY_TAB']
currency_description_tab = config['CURRENCY_DESCRIPTION_TAB']


def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent.parent.parent


with open(f'{get_project_root_path()}/config/config_timeinterval.yaml') as fp:
    config_timinterval = yaml.safe_load(fp)

time_zone = config_timinterval['TIME_ZONE']
interval = config_timinterval['MY_EP_INTERVAL']


SELECT_QUERY_USA = f"""with eptax_tax_region as
(select * from {eptax_schema}.{eptax_tax_region_tab})
select trim(cast(coalesce(v.tax_year ,2019) as varchar(10)))||trim(coalesce(v.voucher_transaction_no  ,' ')) || (left(v.fid,4))::int ||substring(v.fid,6)  ||trim(cast(v.client_id  as varchar(10)))||
                coalesce(substring(v.payroll_employee_id,6) ,'0000000000')|| trim(coalesce(v.check_number,'00000000'))
             as pwe_check_id
        ,subfb.tax_burden as burden
        ,concat('{{"burden": "',subfb.tax_burden,
                '", "pweCheckId" : "',trim(cast(coalesce(v.tax_year ,2019) as varchar(10)))||trim(coalesce(v.voucher_transaction_no  ,' ')) || (left(v.fid,4))::int ||substring(v.fid,6)  ||trim(cast(v.client_id  as varchar(10)))||
                coalesce(substring(v.payroll_employee_id,6) ,'0000000000')|| trim(coalesce(v.check_number,'00000000')),
                '", "checkBenefit":', '['
                ,string_agg(concat('
                    {{
                    "subjectId":"',subfb.subject_type,
                '","benefitDetail":{{"chksubjectId":"',
                case when subfb.tax_burden ='EE' then
                        Case when mst.is_append_st=1 then 
                                CASE When mst.append_type=1 then wrtr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                     When mst.append_type=2 then wrtr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                     When mst.append_type=3 then wrtr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                    Else wrtr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                end
                            When mst.is_append_st=2 then  
                                CASE When mst.append_type=1 then rstr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                     When mst.append_type=2 then rstr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                     When mst.append_type=3 then rstr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                    Else rstr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                end
                            When mst.is_append_st=3 then   
                                CASE When mst.append_type=1 then wktr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                     When mst.append_type=2 then wktr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                     When mst.append_type=3 then wktr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                    Else wktr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                end
                            When mst.is_append_st=4 then   
                                CASE When mst.append_type=1 then sutr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                     When mst.append_type=2 then sutr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                     When mst.append_type=3 then sutr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                    Else sutr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                end
                            ELSE Trim(Coalesce(mst.print_tax_type,mst.subj_type_id) ) 
                        END
                    when subfb.tax_burden ='ER' then				
                        Case when mst.is_append_st=1 then 
                                CASE When mst.append_type=1 then wrtr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                     When mst.append_type=2 then wrtr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                     When mst.append_type=3 then wrtr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                    Else wrtr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                end
                            When mst.is_append_st=2 then  
                                CASE When mst.append_type=1 then rstr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                     When mst.append_type=2 then rstr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                     When mst.append_type=3 then rstr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                    Else rstr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                end
                            When mst.is_append_st=3 then   
                                CASE When mst.append_type=1 then wktr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                     When mst.append_type=2 then wktr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                     When mst.append_type=3 then wktr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                    Else wktr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                end
                            When mst.is_append_st=4 then   
                                CASE When mst.append_type=1 then sutr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                     When mst.append_type=2 then sutr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                     When mst.append_type=3 then sutr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                    Else sutr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
                                end
                            ELSE Trim(Coalesce(mst.print_tax_type,mst.subj_type_id) ) 
                        END 
                    end,
                    '","subjectDesc":"',mst.description,
                    '","subjectAmt":',coalesce(subfb.subject_to_amount , 0.0000 ),
                    ',"baseAmt":',0.0000, --we dont have values for benefit data in prwvch file (VAC,HOL,LHF,PN,HW),
                    ', "benefitAmt":',coalesce(subfb.fringe_amount, 0.0000 ),
                    ', "subjectHour":',coalesce(subfb.subject_hours ,0.0),
                    ', "subjectDay":',coalesce(subfb.subject_days ,0),
                    ',"accrualAmt":',coalesce(subfb.accrual_amount, 0.0000 ),
                    ',"checkDesc":"',coalesce(p.check_abbreviation,''),
                    '","benefitPlan":"',replace(Coalesce(p.pension_plan_no,0)||Coalesce(p.report_title,''),'"',''''),
                    '","currencyCode": "USD","currencyDescription": "United States Dollar"
                    }}
                    }}
                    '),','),
                ']
            }}')::varchar as check_benefit
            ,  timezone('UTC'::text, now()) as change_ts  
from {ep_analytics_schema}.{ep_analytics_voucher_tab} v 
join (select voucher_transaction_no,tax_year,tax_burden,subject_type,subject_to_amount,base_amount,subject_hours,subject_days,
        fringe_amount,accrual_amount,fid,client_id,benefit_plan_number_id,is_benefit from {ep_analytics_schema}.{ep_analytics_fringe_ben_ee_tab}
    where (fringe_amount <> 0 or subject_to_amount <> 0 or base_amount <> 0 or accrual_amount <> 0)
    and change_ts >= current_timestamp at time zone '{time_zone}' - interval '{interval}'
    and is_benefit=1
union all
select voucher_transaction_no,tax_year,tax_burden,subject_type,subject_to_amount,base_amount,subject_hours,subject_days,
        fringe_amount,accrual_amount,fid,client_id,benefit_plan_number_id,is_benefit from {ep_analytics_schema}.{ep_analytics_fringe_ben_er_tab}
    where (fringe_amount <> 0 or subject_to_amount <> 0 or base_amount <> 0 or accrual_amount <> 0)
    and change_ts >= current_timestamp at time zone '{time_zone}' - interval '{interval}'
    and is_benefit=1
    ) subfb
    on  v.voucher_transaction_no = subfb.voucher_transaction_no and v.tax_year = subfb.tax_year
left join(select pension_plan_no,check_abbreviation,report_title,tax_year ,group_no,client_no
    , row_number() over (partition by tax_year ,group_no,client_no,pension_plan_no,report_code
     order by effective_date desc) rk
      from {isam_schema}.{isam_prtpen_tab}) p
on (p.pension_plan_no = subfb.benefit_plan_number_id
    and p.group_no = (left(subfb.fid,4))::int
    and p.tax_year = subfb.tax_year and p.client_no::varchar = trim(subfb.client_id)
    and rk=1)
left join {ep_analytics_schema}.{master_subj_type} mst 
on mst.subj_type_id = subfb.subject_type 
left join eptax_tax_region wrtr 
on v.work_tax_region =trim(wrtr.ss_tax_region_id) and v.work_tax_country_code = trim(wrtr.ss_country_code)
left join eptax_tax_region rstr
on v.resident_tax_region = trim(rstr.ss_tax_region_id) and v.resident_tax_country_code = trim(rstr.ss_country_code)
left join eptax_tax_region wktr
on v.wkc_tax_region = trim(wktr.ss_tax_region_id) and v.wkc_tax_country_code = trim(wktr.ss_country_code)
left join eptax_tax_region sutr
on v.sui_tax_region = trim(sutr.ss_tax_region_id) and v.sui_tax_country_code = trim(sutr.ss_country_code)
where v.payroll_source= 'EP USA'
and v.change_ts >= current_timestamp at time zone '{time_zone}' - interval '{interval}'
group by v.tax_year,v.voucher_transaction_no,v.fid,v.client_id,subfb.tax_burden, v.payroll_employee_id,v.check_number,v.payroll_source
;
"""
# print(SELECT_QUERY_USA)

SELECT_QUERY_CANADA = f"""with eptax_tax_region as
(select * from {eptax_schema}.{eptax_tax_region_tab})
select trim(v.primary_src_system)||trim(cast(coalesce(v.tax_year,2019) as varchar(10)))||trim(coalesce(v.trans_num,' '))||
				 v.prt_co_id ||v.fid_id||v.client_id||coalesce(v.employee_id ,'0000000000')|| coalesce(v.check_number,'00000000') 
		as pwe_check_id
		,vbs.tax_burden_id as burden
		,concat('{{"burden": "',vbs.tax_burden_id,
		        '", "pweCheckId" : "', trim(v.primary_src_system)||trim(cast(coalesce(v.tax_year,2019) as varchar(10)))||trim(coalesce(v.trans_num,' '))||
                     v.prt_co_id ||v.fid_id||v.client_id||coalesce(v.employee_id ,'0000000000')|| coalesce(v.check_number,'00000000') ,
				'", "checkBenefit":', '['
                ,string_agg(concat('
                    {{
				    "subjectId":"', vbs.subj_type_id,
				'","benefitDetail":{{"chksubjectId":"',
				case when vbs.tax_burden_id ='EE' then
						Case when mst.is_append_st=1 then 
								CASE When mst.append_type=1 then wrtr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
								     When mst.append_type=2 then wrtr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
								     When mst.append_type=3 then wrtr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
									Else wrtr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
								end
							When mst.is_append_st=2 then  --rstr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
									CASE When mst.append_type=1 then rstr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
								     When mst.append_type=2 then rstr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
								     When mst.append_type=3 then rstr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
									Else rstr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
								end
							When mst.is_append_st=3 then  --wktr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id)) 
								CASE When mst.append_type=1 then wktr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
								     When mst.append_type=2 then wktr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
								     When mst.append_type=3 then wktr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
									Else wktr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
								end
							When mst.is_append_st=4 then  --sutr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id)) 
								CASE When mst.append_type=1 then sutr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
								     When mst.append_type=2 then sutr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
								     When mst.append_type=3 then sutr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
									Else sutr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
								end
							ELSE Trim(Coalesce(mst.print_tax_type,mst.subj_type_id) ) 
						END
					when vbs.tax_burden_id ='ER' then				
						Case when mst.is_append_st=1 then 
								CASE When mst.append_type=1 then wrtr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
								     When mst.append_type=2 then wrtr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
								     When mst.append_type=3 then wrtr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
									Else wrtr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
								end
							When mst.is_append_st=2 then  --rstr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
									CASE When mst.append_type=1 then rstr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
								     When mst.append_type=2 then rstr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
								     When mst.append_type=3 then rstr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
									Else rstr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
								end
							When mst.is_append_st=3 then  --wktr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id)) 
								CASE When mst.append_type=1 then wktr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
								     When mst.append_type=2 then wktr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
								     When mst.append_type=3 then wktr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
									Else wktr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
								end
							When mst.is_append_st=4 then  --sutr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id)) 
								CASE When mst.append_type=1 then sutr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
								     When mst.append_type=2 then sutr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
								     When mst.append_type=3 then sutr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
									Else sutr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,mst.subj_type_id))
								end
							ELSE Trim(Coalesce(mst.print_tax_type,mst.subj_type_id) ) 
						END 
					end,
					'","subjectDesc":"',mst.description,
					'","subjectAmt":',case when (vbs.subject_amount =0 or vbs.subject_amount is NULL) then 0.0000 else vbs.subject_amount end,
					',"baseAmt":', case when (vbs.base_amount =0 or vbs.base_amount is NULL) then 0.0000 else vbs.base_amount end,
					', "benefitAmt":',case when (vbs.amount =0 or vbs.amount is NULL) then 0.0000 else vbs.amount end,
					', "subjectHour":',case when (vbs.subject_hours =0 or vbs.subject_hours is NULL) then 0.0000 else vbs.subject_hours end,
					', "subjectDay":',case when (vbs.subject_days =0 or vbs.subject_days is NULL)  then 0.0000 else vbs.subject_days end,
					',"accrualAmt":', 0.0000,
					',"checkDesc":"',
					'","benefitPlan":"',
					'","currencyCode":"', coalesce(v.currency_code, ''), '"'
                    ,',"currencyDescription":"',trim(coalesce(cd.ep_currency_description, '')) ,
                       '"}}
					}}
                    '),','),
                ']
            }}')::varchar as check_benefit
                    ,  timezone('UTC'::text, now()) as change_ts  	
from {ep_canada_schema}.{ep_canada_voucher_tab} v
join {ep_canada_schema}.{ep_canada_vch_benefit_summary_tab} vbs
on v.voucher_id  = vbs.voucher_id and v.primary_src_system =vbs.primary_src_system 
left join {ep_analytics_schema}.{master_subj_type} mst 
on mst.subj_type_id = vbs.subj_type_id
left join eptax_tax_region wrtr 
on trim(wrtr.ss_tax_region_id) = trim(v.work_tax_region_code) and trim(wrtr.ss_country_code) = trim(v.work_country_code)
left join eptax_tax_region rstr
on trim(rstr.ss_tax_region_id) = trim(v.residnt_tax_region_code) and trim(rstr.ss_country_code)  = trim(v.residnt_country_code) 
left join eptax_tax_region wktr
on trim(wktr.ss_tax_region_id) = trim(v.wkc_tax_region_code) and trim(wktr.ss_country_code)  = trim(v.wkc_country_code)
left join eptax_tax_region sutr
on trim(sutr.ss_tax_region_id) = trim(v.sui_tax_region_code) and trim(sutr.ss_tax_region_id) = trim(v.sui_country_code)         
left join (select distinct ep_currency_code,ep_currency_description 
from {stg_schema}.{currency_description_tab}) cd 
    on v.currency_code = cd.ep_currency_code
where vbs.tax_burden_id in ('EE','ER') 
and v.change_ts >= current_date --current_timestamp at time zone '{time_zone}' - interval '{interval}'
group by v.tax_year,v.trans_num,v.prt_co_id,v.fid_id,vbs.tax_burden_id,v.client_id,v.client_id, v.employee_id,v.check_number,v.primary_src_system
;
"""

# print(SELECT_QUERY_CANADA)
