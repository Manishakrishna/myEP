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
eptax_schema= config['EP_TAX_SCHEMA']
ep_canada_schema= config['EP_CANADA_SCHEMA']


ep_analytics_voucher_tab = config['EP_ANALYTICS_VOUCHER_TAB']
eptax_tax_region_tab = config['EPTAX_TAX_REGION_TAB']
master_subj_type = config['MASTER_SUBJ_TYPE']
master_tax_subject = config['MASTER_TAX_SUBJ']
ep_canada_voucher_tab = config['EP_CANADA_VOUCHER_TAB']
ep_canada_vch_tax_tab = config['EP_CANADA_VCH_TAX_TAB']
ep_analytics_fringe_benefit_ee = config['EP_ANALYTICS_FRINGE_BENEFIT_EE']
ep_analytics_fringe_benefit_er = config['EP_ANALYTICS_FRINGE_BENEFIT_ER']
currency_description_tab = config['CURRENCY_DESCRIPTION_TAB']



def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent.parent.parent


with open(f'{get_project_root_path()}/config/config_timeinterval.yaml') as fp:
    config_timinterval = yaml.safe_load(fp)

time_zone = config_timinterval['TIME_ZONE']
interval = config_timinterval['MY_EP_INTERVAL']

SELECT_QUERY_USA = f"""
with tax_region as
(select * from {eptax_schema}.{eptax_tax_region_tab})
select  trim(cast(coalesce(v.tax_year ,2019) as varchar(10)))||trim(coalesce(v.voucher_transaction_no  ,' ')) || (left(v.fid,4))::int ||substring(v.fid,6)  ||trim(cast(v.client_id  as varchar(10)))||
				coalesce(substring(v.payroll_employee_id,6) ,'0000000000')|| trim(coalesce(v.check_number,'00000000'))
			 as pwe_check_id
		,subfb.tax_burden as burden
		,concat('{{"burden": "',subfb.tax_burden,
		'", "checkTax":', '[',string_agg(concat('{{"subjectId":"',subfb.subject_type,
		'","subjectDetail":{{"chksubjectId":"',
				case when subfb.tax_burden ='EE' then
				Case when mst.is_append_st=1 then 
						CASE When mst.append_type=1 then wrtr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						     When mst.append_type=2 then wrtr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						     When mst.append_type=3 then wrtr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						     When mst.append_type=4 then coalesce(wrtr.ss_country_code ,'')||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
							Else wrtr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						end
					When mst.is_append_st=2 then  
						CASE When mst.append_type=1 then rstr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						     When mst.append_type=2 then rstr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						     When mst.append_type=3 then rstr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						     When mst.append_type=4 then coalesce(rstr.ss_country_code,'')||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
							Else rstr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						end
					When mst.is_append_st=3 then   
						CASE When mst.append_type=1 then wktr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						     When mst.append_type=2 then wktr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						     When mst.append_type=3 then wktr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						     When mst.append_type=4 then coalesce(wktr.ss_country_code,'')||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
							Else wktr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						end
					When mst.is_append_st=4 then   
						CASE When mst.append_type=1 then sutr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						     When mst.append_type=2 then sutr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						     When mst.append_type=3 then sutr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						     When mst.append_type=4 then coalesce(sutr.ss_country_code,'')||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
							Else sutr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						end
					ELSE Trim(Coalesce(mst.print_tax_type,subfb.subject_type) ) 
				end
			when subfb.tax_burden ='ER' then				
				Case when mst.is_append_st=1 then 
						CASE When mst.append_type=1 then wrtr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						     When mst.append_type=2 then wrtr.State_Code||wrtr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						     When mst.append_type=3 then wrtr.State_Code||wrtr.County_Code||wrtr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						     When mst.append_type=4 then coalesce(wrtr.ss_country_code ,'')||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
							Else wrtr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						end
					When mst.is_append_st=2 then 
							CASE When mst.append_type=1 then rstr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						     When mst.append_type=2 then rstr.State_Code||rstr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						     When mst.append_type=3 then rstr.State_Code||rstr.County_Code||rstr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						     When mst.append_type=4 then coalesce(rstr.ss_country_code ,'')||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
							Else rstr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						end
					When mst.is_append_st=3 then   
						CASE When mst.append_type=1 then wktr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						     When mst.append_type=2 then wktr.State_Code||wktr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						     When mst.append_type=3 then wktr.State_Code||wktr.County_Code||wktr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						     When mst.append_type=4 then coalesce(wktr.ss_country_code ,'')||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
							Else wktr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						end
					When mst.is_append_st=4 then   
						CASE When mst.append_type=1 then sutr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						     When mst.append_type=2 then sutr.State_Code||sutr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						     When mst.append_type=3 then sutr.State_Code||sutr.County_Code||sutr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						     When mst.append_type=4 then coalesce(sutr.ss_country_code ,'')||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
							Else sutr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,subfb.subject_type))
						end
					ELSE Trim(Coalesce(mst.print_tax_type,subfb.subject_type) ) 
				END 
			end,
			'", "taxDesc":"',mst.description,
			'", "withholdingOrder":"',coalesce(mst.item_order,1),
			'", "subjectAmt":"',coalesce(subfb.subject_to_amount, 0.0000),
			'", "baseAmt":"',coalesce(subfb.base_amount, 0.0000),
			'", "taxAmt":"',coalesce(subfb.fringe_amount, 0.0000),
			'", "ytdbaseAmt":"',0.0000,
			'", "ytdsubjectAmt":"', 0.0000,
			'", "ytdtaxAmt":"', coalesce(subfb.ytd_amount,0.0000),
			'", "currencyCode": "USD","currencyDescription": "United States Dollar"
					}}
					}}
                    '),','),
                ']',
                ', "pweCheckId" : "', trim(cast(coalesce(v.tax_year ,2019) as varchar(10)))||trim(coalesce(v.voucher_transaction_no  ,' ')) || (left(v.fid,4))::int ||substring(v.fid,6)  ||trim(cast(v.client_id  as varchar(10)))||
				coalesce(substring(v.payroll_employee_id,6) ,'0000000000')|| trim(coalesce(v.check_number,'00000000'))
			,'"}}')::varchar as check_tax
            , timezone('UTC'::text, now()) as change_ts  
from  {ep_analytics_schema}.{ep_analytics_voucher_tab} v 
join (select voucher_transaction_no,tax_year,tax_burden,subject_type,subject_to_amount,base_amount,
        fringe_amount,ytd_amount from {ep_analytics_schema}.{ep_analytics_fringe_benefit_ee}
    where change_ts >=current_timestamp at time zone '{time_zone}' - interval '{interval}'
    and (fringe_amount <> 0 or ytd_amount <> 0)
union all
select voucher_transaction_no,tax_year,tax_burden,subject_type,subject_to_amount,base_amount,
        fringe_amount,ytd_amount from {ep_analytics_schema}.{ep_analytics_fringe_benefit_er}
    where change_ts >=current_timestamp at time zone '{time_zone}' - interval '{interval}'
    and (fringe_amount <> 0 or ytd_amount <> 0)
    ) subfb
    on  v.voucher_transaction_no = subfb.voucher_transaction_no and v.tax_year = subfb.tax_year
left join {ep_analytics_schema}.{master_subj_type} mst 
on mst.subj_type_id = subfb.subject_type 
left join tax_region wrtr 
on v.work_tax_region =trim(wrtr.ss_tax_region_id) and v.work_tax_country_code = trim(wrtr.ss_country_code)
left join tax_region rstr
on v.resident_tax_region = trim(rstr.ss_tax_region_id) and v.resident_tax_country_code = trim(rstr.ss_country_code)
left join tax_region wktr
on v.wkc_tax_region = trim(wktr.ss_tax_region_id) and v.wkc_tax_country_code = trim(wktr.ss_country_code)
left join tax_region sutr
on v.sui_tax_region = trim(sutr.ss_tax_region_id) and v.sui_tax_country_code = trim(sutr.ss_country_code)
where v.change_ts >= current_timestamp at time zone '{time_zone}' - interval '{interval}'
and trim(v.payroll_source)='EP USA'
group by v.tax_year,v.voucher_transaction_no,v.fid,v.client_id,subfb.tax_burden, v.payroll_employee_id,v.check_number,v.payroll_source
;
"""
# print(SELECT_QUERY_USA)

SELECT_QUERY_CANADA = f"""
with tax_region as
(select * from {eptax_schema}.{eptax_tax_region_tab})
select Trim(v.primary_src_system)||trim(cast(coalesce(v.tax_year,2019) as varchar(10)))||trim(coalesce(v.trans_num,' '))||
		 v.prt_co_id ||v.fid_id ||v.client_id||coalesce(v.employee_id  ,'0000000000')|| trim(coalesce(v.check_number ,'00000000')) 
     as pwe_check_id
		,vt.tax_burden as burden 
		,concat('{{"burden": "',vt.tax_burden,
				'", "checkTax":', '['
                ,string_agg(concat('{{"subjectId":"',vt.subj_type,
				'","subjectDetail":{{"chksubjectId":"',
				case when vt.tax_burden ='EE' then
				Case when mst.is_append_st=1 then 
						CASE When mst.append_type=1 then wrtr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						     When mst.append_type=2 then wrtr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						     When mst.append_type=3 then wrtr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						     When mst.append_type=4 then coalesce(wrtr.ss_country_code ,'')||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
							Else wrtr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						end
					When mst.is_append_st=2 then  
						CASE When mst.append_type=1 then rstr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						     When mst.append_type=2 then rstr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						     When mst.append_type=3 then rstr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						     When mst.append_type=4 then coalesce(rstr.ss_country_code,'')||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
							Else rstr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						end
					When mst.is_append_st=3 then   
						CASE When mst.append_type=1 then wktr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						     When mst.append_type=2 then wktr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						     When mst.append_type=3 then wktr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						     When mst.append_type=4 then coalesce(wktr.ss_country_code,'')||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
							Else wktr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						end
					When mst.is_append_st=4 then   
						CASE When mst.append_type=1 then sutr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						     When mst.append_type=2 then sutr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						     When mst.append_type=3 then sutr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						     When mst.append_type=4 then coalesce(sutr.ss_country_code,'')||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
							Else sutr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						end
					ELSE Trim(Coalesce(mst.print_tax_type,vt.subj_type) ) 
				end
			when vt.tax_burden ='ER' then				
				Case when mst.is_append_st=1 then 
						CASE When mst.append_type=1 then wrtr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						     When mst.append_type=2 then wrtr.State_Code||wrtr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						     When mst.append_type=3 then wrtr.State_Code||wrtr.County_Code||wrtr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						     When mst.append_type=4 then coalesce(wrtr.ss_country_code ,'')||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
							Else wrtr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						end
					When mst.is_append_st=2 then 
							CASE When mst.append_type=1 then rstr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						     When mst.append_type=2 then rstr.State_Code||rstr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						     When mst.append_type=3 then rstr.State_Code||rstr.County_Code||rstr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						     When mst.append_type=4 then coalesce(rstr.ss_country_code ,'')||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
							Else rstr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						end
					When mst.is_append_st=3 then   
						CASE When mst.append_type=1 then wktr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						     When mst.append_type=2 then wktr.State_Code||wktr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						     When mst.append_type=3 then wktr.State_Code||wktr.County_Code||wktr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						     When mst.append_type=4 then coalesce(wktr.ss_country_code ,'')||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
							Else wktr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						end
					When mst.is_append_st=4 then   
						CASE When mst.append_type=1 then sutr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						     When mst.append_type=2 then sutr.State_Code||sutr.County_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						     When mst.append_type=3 then sutr.State_Code||sutr.County_Code||sutr.City_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						     When mst.append_type=4 then coalesce(sutr.ss_country_code ,'')||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
							Else sutr.State_Code||' '||Trim(Coalesce(mst.print_tax_type,vt.subj_type))
						end
					ELSE Trim(Coalesce(mst.print_tax_type,vt.subj_type) ) 
				END 
			end,
			'", "taxDesc":"',mst.description,
			'", "withholdingOrder":"',coalesce(mst.item_order,1),
			'", "subjectAmt":"',coalesce(vt.subject_amt, 0.0000),
			'", "baseAmt":"',coalesce(vt.base_amt, 0.0000),
			'", "taxAmt":"',coalesce(vt.amount, 0.0000),
			'", "ytdbaseAmt":"',coalesce(vt.ytd_base_amt, 0.0000),
			'", "ytdsubjectAmt":"',coalesce(vt.ytd_subj_amt, 0.00),
			'", "ytdtaxAmt":"',coalesce(vt.ytd_amt, 0.0000),
			'", "currencyCode":"', coalesce(v.currency_code, ''), '"'
            ,',"currencyDescription":"', trim(coalesce(cd.ep_currency_description, '')),
                       '"}}
					}}
                    '),','),
                ']',
                ', "pweCheckId" : "', trim(v.primary_src_system)||trim(cast(coalesce(v.tax_year,2019) as varchar(10)))||trim(coalesce(v.trans_num,' '))||
					v.prt_co_id ||v.fid_id||v.client_id||coalesce(v.employee_id ,'0000000000')|| coalesce(v.check_number,'00000000')
            ,'"}}')::varchar as check_tax
            , timezone('UTC'::text, now()) as change_ts  	
from {ep_canada_schema}.{ep_canada_voucher_tab} v 
join {ep_canada_schema}.{ep_canada_vch_tax_tab} vt on v.voucher_id = vt.voucher_id and v.primary_src_system = vt.primary_src_system 
left join {ep_analytics_schema}.{master_subj_type} mst on mst.subj_type_id = vt.subj_type
left join tax_region wrtr 
on wrtr.ss_tax_region_id = v.work_tax_region_code  and wrtr.ss_country_code = v.work_country_code 
left join tax_region rstr
on rstr.ss_tax_region_id = v.residnt_tax_region_code   and rstr.ss_country_code  = v.residnt_country_code 
left join tax_region wktr
on wktr.ss_tax_region_id = v.wkc_tax_region_code  and wktr.ss_country_code  = v.wkc_country_code 
left join tax_region sutr
on sutr.ss_tax_region_id = v.sui_tax_region_code  and sutr.ss_tax_region_id = v.sui_country_code    
left join (select distinct ep_currency_code,ep_currency_description from {stg_schema}.{currency_description_tab}) cd 
    on v.currency_code = cd.ep_currency_code   
where vt.tax_burden  in ('EE','ER')
and v.change_ts >= current_date --current_timestamp at time zone '{time_zone}' - interval '{interval}'
group by v.tax_year,v.trans_num,v.prt_co_id,v.fid_id,vt.tax_burden,v.client_id,v.client_id, v.employee_id,v.check_number,v.primary_src_system
;
"""

# print(SELECT_QUERY_CANADA)
