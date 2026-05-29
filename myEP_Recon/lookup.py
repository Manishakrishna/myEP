from pathlib import Path
import yaml
import datetime as dt


def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent


with open(f'{get_project_root_path()}/config.yaml') as fp:
    config = yaml.safe_load(fp)

    ep_analytics_schema = config['EP_ANALYTICS_SCHEMA']
    epus_voucher_tab = config['EPUS_VOUCHER_TAB']
    epus_fringe_ben_ee_tab = config['EPUS_FRINGE_BEN_EE_TAB']
    epus_fringe_ben_er_tab = config['EPUS_FRINGE_BEN_ER_TAB']
    epus_deduction_tab = config['EPUS_DEDUCTION_TAB']
    epus_paydetail_tab = config['EPUS_PAYDETAIL_TAB']
    epus_w4_withholding_tab = config['EPUS_W4_WITHHOLDING_TAB']

    tgt_schema = config['TGT_SCHEMA']
    pwe_demographic_tab = config['PWE_DEMOGRAPHIC_TAB']
    payroll_document_tab = config['PAYROLL_DOCUMENT_TAB']
    pwe_check_summary_tab = config['PWE_CHECK_SUMMARY_TAB']
    pwe_check_image_tab = config['PWE_CHECK_IMAGE_TAB']
    pwe_check_supp_doc_tab = config['PWE_CHECK_SUPP_DOC_TAB']
    pwe_benefit_tab = config['PWE_BENEFIT_TAB']
    pwe_deduction_tab = config['PWE_DEDUCTION_TAB']
    pwe_pay_detail_tab = config['PWE_PAYDETAIL_TAB']
    pwe_tax_breakdown_tab = config['PWE_TAX_BREAKDOWN_TAB']
    pwe_deposit_split_tab = config['PWE_DEPOSIT_SPLIT_TAB']
    check_w4_tab = config['CHECK_W4_TAB']
    smarthub_tab = config['SMARTHUB_TAB']

    us_process_date = dt.date.today() - dt.timedelta(1)
    cn_process_date = dt.date.today() - dt.timedelta(1)


ep_us_client_query = f"""
SELECT  distinct client_id 
    FROM ep_analytics.client 
WHERE change_ts > CURRENT_DATE-1 
    AND Production_name NOT LIKE 'DO NOT USE%'
    and trim(payroll_source) = 'EP USA'
;"""

# print(ep_us_client_query)

ep_us_employee_query = f"""
SELECT distinct TRIM(SUBSTR(e.payroll_employee_id, 6, 20)) AS pwe_employee_id
FROM ep_analytics.employee e
join (select corp_name, LPAD(group_no::varchar , 4, '0') || '-' || emp_id as payroll_emp_id
        from isam.prm) p
        on e.payroll_employee_id  = p.payroll_emp_id
WHERE e.change_ts >= CURRENT_DATE-1 and e.change_ts < CURRENT_TIMESTAMP AT TIME ZONE 'UTC' - INTERVAL '2 hours'
AND TRIM(SUBSTR(e.payroll_employee_id, 6, 20)) <> ''
;
"""
# print(ep_us_employee_query)

ep_us_voucher_query = f"""
        SELECT trim(cast(coalesce(v.tax_year ,2019) as varchar(10)))||trim(coalesce(v.voucher_transaction_no  ,' ')) || (left(v.fid,4))::int ||substring(v.fid,6)  ||trim(cast(v.client_id  as varchar(10)))||
                    coalesce(substring(v.payroll_employee_id,6) ,'0000000000')|| trim(coalesce(v.check_number,'00000000'))
                as pwe_check_id
        FROM {ep_analytics_schema}.{epus_voucher_tab} v
        WHERE v.process_date = '{us_process_date}'
        and v.change_ts >= current_date-1
        and v.payroll_source= 'EP USA'
        and v.check_type_code='9'
        ;
        """
# print(ep_us_voucher_query)

ep_us_benefit_query = f"""
        select distinct (trim(cast(coalesce(v.tax_year ,2019) as varchar(10)))||trim(coalesce(v.voucher_transaction_no  ,' ')) || (left(v.fid,4))::int ||substring(v.fid,6)  ||trim(cast(v.client_id  as varchar(10)))||
                    coalesce(substring(v.payroll_employee_id,6) ,'0000000000')|| trim(coalesce(v.check_number,'00000000')))
                as pwe_check_id
        from {ep_analytics_schema}.{epus_voucher_tab} v
        join (select voucher_transaction_no,tax_year from {ep_analytics_schema}.{epus_fringe_ben_ee_tab}
            where (fringe_amount <> 0 or subject_to_amount <> 0 or base_amount <> 0 or accrual_amount <> 0)
            and change_ts >= current_date-1
            and is_benefit=1
        union all
        select voucher_transaction_no,tax_year from {ep_analytics_schema}.{epus_fringe_ben_er_tab}
            where (fringe_amount <> 0 or subject_to_amount <> 0 or base_amount <> 0 or accrual_amount <> 0)
            and change_ts >= current_date-1
            and is_benefit=1
            ) subfb
            on  v.voucher_transaction_no = subfb.voucher_transaction_no and v.tax_year = subfb.tax_year
        where v.change_ts >=current_date-1
        and v.process_date = '{us_process_date}'
        and v.payroll_source= 'EP USA'
;
"""

ep_us_deduction_query = f"""
select distinct (trim(cast(coalesce(v.tax_year ,2019) as varchar(10)))||trim(coalesce(v.voucher_transaction_no  ,' ')) || (left(v.fid,4))::int ||substring(v.fid,6)  ||trim(cast(v.client_id  as varchar(10)))||
                    coalesce(substring(v.payroll_employee_id,6) ,'0000000000')|| trim(coalesce(v.check_number,'00000000')))
                as pwe_check_id
        from {ep_analytics_schema}.{epus_deduction_tab} d 
        join {ep_analytics_schema}.{epus_voucher_tab} v 
            on d.voucher_transaction_no = v.voucher_transaction_no and d.tax_year = v.tax_year 
        where v.change_ts >=current_date-1
        and v.process_date = '{us_process_date}'
        and v.payroll_source= 'EP USA' ;
"""
# print(ep_us_deduction_query)

ep_us_tax_breakdown_query = f"""
select distinct (trim(cast(coalesce(v.tax_year ,2019) as varchar(10)))||trim(coalesce(v.voucher_transaction_no  ,' ')) || (left(v.fid,4))::int ||substring(v.fid,6)  ||trim(cast(v.client_id  as varchar(10)))||
                    coalesce(substring(v.payroll_employee_id,6) ,'0000000000')|| trim(coalesce(v.check_number,'00000000')))
                as pwe_check_id
                from  {ep_analytics_schema}.{epus_voucher_tab} v 
join (select voucher_transaction_no,tax_year from {ep_analytics_schema}.{epus_fringe_ben_ee_tab}
    where change_ts >= current_date-1
    and (fringe_amount <> 0 or ytd_amount <> 0)
union all
select voucher_transaction_no,tax_year from {ep_analytics_schema}.{epus_fringe_ben_er_tab}
    where change_ts >= current_date-1
    and (fringe_amount <> 0 or ytd_amount <> 0)
    ) subfb
    on  v.voucher_transaction_no = subfb.voucher_transaction_no and v.tax_year = subfb.tax_year
where v.change_ts >= current_date -1
and trim(v.payroll_source)='EP USA'
and v.process_date = '{us_process_date}'
;"""

ep_us_paydetail_query = f"""
select distinct (trim(cast(coalesce(v.tax_year ,2019) as varchar(10)))||trim(coalesce(v.voucher_transaction_no  ,' ')) || (left(v.fid,4))::int ||substring(v.fid,6)  ||trim(cast(v.client_id  as varchar(10)))||
                    coalesce(substring(v.payroll_employee_id,6) ,'0000000000')|| trim(coalesce(v.check_number,'00000000')))
                as pwe_check_id
from {ep_analytics_schema}.{epus_voucher_tab} v
join {ep_analytics_schema}.{epus_paydetail_tab} pd
    on pd.voucher_transaction_no  = v.voucher_transaction_no and v.tax_year=pd.tax_year 
where v.change_ts >= current_date-1
and trim(v.payroll_source)='EP USA'
and v.process_date = '{us_process_date}'
;"""

ep_us_check_w4_query = f"""
select distinct (trim(cast(coalesce(v.tax_year ,2019) as varchar(10)))||trim(coalesce(v.voucher_transaction_no  ,' ')) || (left(v.fid,4))::int ||substring(v.fid,6)  ||trim(cast(v.client_id  as varchar(10)))||
                    coalesce(substring(v.payroll_employee_id,6) ,'0000000000')|| trim(coalesce(v.check_number,'00000000')))
                as pwe_check_id
from {ep_analytics_schema}.{epus_voucher_tab} v
join {ep_analytics_schema}.{epus_w4_withholding_tab} ww  
        on  v.voucher_transaction_no  = ww.voucher_transaction_no and ww.tax_year = v.tax_year
        and source_table ='VCH_WITHLDG_AUTHORITY'
where v.change_ts >= CURRENT_DATE-1
  and trim(v.payroll_source)='EP USA'
  and v.process_date = '{us_process_date}'
group by v.tax_year,v.voucher_transaction_no,v.fid,v.client_id,v.payroll_employee_id,v.check_number,v.payroll_source
  ;
"""

ep_us_employment_query = f"""
select distinct esm.employment_id  
from {ep_analytics_schema}.employment esm
JOIN {ep_analytics_schema}.client c
    ON esm.client_id = c.client_id 
JOIN {ep_analytics_schema}.employee e
    ON esm.payroll_employee_id = e.payroll_employee_id  
JOIN {ep_analytics_schema}.employer f
    ON f.fid = esm.fid 
WHERE esm.change_ts >= CURRENT_DATE-1 and esm.change_ts < CURRENT_TIMESTAMP AT TIME ZONE 'UTC' - INTERVAL '2 hours';
"""
# print(ep_us_employment_query)

smarthub_src = f"""
select c.pwe_check_id
from {tgt_schema}.{pwe_check_summary_tab} c 
join {tgt_schema}.{pwe_demographic_tab} pd
    on pd.pwe_demographic_key=c.pwe_demographic_key 
left join {tgt_schema}.{pwe_check_supp_doc_tab} csd
    on (csd.pwe_check_id=c.pwe_check_id and csd.document_id=2)
join {tgt_schema}.{payroll_document_tab} pdd
    on pdd.pwe_check_id=c.pwe_check_id
where c.change_ts  >= CURRENT_DATE-1
and c.check_process_date = '{us_process_date}'
--group by c.pwe_check_id,c.tax_year
;
"""
# print(smarthub_src)


""" Target Paydatapond USA check"""

payroll_client_query = f"""
        select distinct payroll_client_id 
        from stargatepond.payroll_client
        WHERE {{CONDITIONS_PLACEHOLDER}}
        and change_ts > current_date-1 -- INTERVAL '12 hours'
        and primary_src_system = 'EP'
;
"""

# print(payroll_client_query)

pwe_demographic_query = f"""
        SELECT DISTINCT pwe_employee_id
        FROM {tgt_schema}.{pwe_demographic_tab} 
        WHERE {{CONDITIONS_PLACEHOLDER}}
        and change_ts >= CURRENT_DATE-1 -- INTERVAL '12 hours'
        and primary_src_system = 'EP'
        ;"""
# print(pwe_demographic_query)

# Target queries with dynamic placeholder for conditions
pwe_check_summary_query = f"""
SELECT DISTINCT pwe_check_id
FROM {tgt_schema}.{pwe_check_summary_tab}
WHERE {{CONDITIONS_PLACEHOLDER}}
AND check_process_date = '{us_process_date}'
AND primary_src_system = 'EP'
AND change_ts > current_date-1
;
"""

pwe_chek_image_query = f"""
SELECT DISTINCT pwe_check_id
FROM {tgt_schema}.{pwe_check_image_tab}
WHERE {{CONDITIONS_PLACEHOLDER}}
AND change_ts > current_date-1
AND pwe_check_id not like 'EPCN%' 
;
"""

pwe_check_supp_doc_query = f"""
SELECT DISTINCT pwe_check_id
FROM {tgt_schema}.{pwe_check_supp_doc_tab}
WHERE {{CONDITIONS_PLACEHOLDER}}
AND change_ts > current_date-1
AND document_id = 2
AND pwe_check_id not like 'EPCN%' 
;
"""

pwe_benefit_query = f"""
SELECT DISTINCT pwe_check_id
FROM {tgt_schema}.{pwe_benefit_tab}
WHERE {{CONDITIONS_PLACEHOLDER}}
AND change_ts > current_date-1
AND pwe_check_id not like 'EPCN%' 
;
"""

pwe_deduction_query = f"""
SELECT DISTINCT pwe_check_id
FROM {tgt_schema}.{pwe_deduction_tab}
WHERE {{CONDITIONS_PLACEHOLDER}}
AND change_ts > current_date-1
AND pwe_check_id not like 'EPCN%' 
;
"""

pwe_pay_detail_query = f"""
SELECT DISTINCT pwe_check_id
FROM {tgt_schema}.{pwe_pay_detail_tab}
WHERE {{CONDITIONS_PLACEHOLDER}}
AND change_ts > current_date-1
AND pwe_check_id not like 'EPCN%' 
;
"""

pwe_tax_breakdown_query = f"""
SELECT DISTINCT pwe_check_id
FROM {tgt_schema}.{pwe_tax_breakdown_tab}
WHERE {{CONDITIONS_PLACEHOLDER}}
AND change_ts > current_date-1
AND pwe_check_id not like 'EPCN%' 
;
"""

check_w4_query = f"""
SELECT DISTINCT pwe_check_id
FROM {tgt_schema}.{check_w4_tab}
WHERE {{CONDITIONS_PLACEHOLDER}}
AND change_ts > current_date-1
AND pwe_check_id not like 'EPCN%' 
;
"""

pwe_employment_detail = f"""
SELECT DISTINCT
       (client_id || '-' ||
        COALESCE(NULLIF(LTRIM(parent_company_id, '0'), ''), '0') || '-' ||
        fid_id || '-' ||
        affiliation_code || '-' ||
        union_local_id || '-' ||
        payroll_employee_id) as employment_id
FROM {tgt_schema}.pwe_employment_detail
WHERE change_ts >= current_date - 1
and primary_src_system = 'EP'
;
"""
# print(pwe_employment_detail)

smarthub_query = f"""
SELECT DISTINCT pwe_check_id
FROM {tgt_schema}.{smarthub_tab}
WHERE {{CONDITIONS_PLACEHOLDER}}
AND change_ts >= current_date-1
--AND pwe_check_id not like 'EPCN%' 
;
"""

# SmartHub target ON_HOLD records
smarthub_on_hold_query = f"""
SELECT pwe_check_id
FROM stargatepond.smarthub s
WHERE process_status = 'ON_HOLD'
AND change_ts >= current_date - 1
;
"""


""" EP_CANADA RECON CHECK_QUERIES"""

ep_cn_voucher_query = f"""
select Trim(v.primary_src_system)||trim(cast(coalesce(v.tax_year,2019) as varchar(10)))||trim(coalesce(v.trans_num,' '))||
		 v.prt_co_id ||v.fid_id ||v.client_id||coalesce(v.employee_id  ,'0000000000')|| trim(coalesce(v.check_number ,'00000000')) 
 as pwe_check_id
from ep_canada.voucher v
where change_ts  >= current_date
and v.check_type='9'
;"""

ep_cn_client_query = f"""
select DISTINCT TRIM(CAST(client_id AS VARCHAR)) AS client_id
from ep_canada.client
where change_ts >= current_date
;"""

ep_cn_employee_query = f"""
select DISTINCT TRIM(CAST(employee_id AS VARCHAR)) AS employee_id
from ep_canada.employee
where change_ts >= current_date
;"""

# print(ep_cn_employee_query)

ep_cn_deduction_query = f"""
select distinct Trim(v.primary_src_system)||trim(cast(coalesce(v.tax_year,2019) as varchar(10)))||trim(coalesce(v.trans_num,' '))||
		 v.prt_co_id ||v.fid_id ||v.client_id||coalesce(v.employee_id  ,'0000000000')|| trim(coalesce(v.check_number ,'00000000')) 
 as pwe_check_id
from ep_canada.voucher v
join ep_canada.vch_ded vd  on v.voucher_id =vd.voucher_id  and v.primary_src_system = vd.primary_src_system
join ep_canada.deduction d on d.deduction_id = vd.deduction_id and d.primary_src_system = vd.primary_src_system
where v.change_ts >=current_date
;"""

ep_cn_benefit_query = f"""
select distinct Trim(v.primary_src_system)||trim(cast(coalesce(v.tax_year,2019) as varchar(10)))||trim(coalesce(v.trans_num,' '))||
		 v.prt_co_id ||v.fid_id ||v.client_id||coalesce(v.employee_id  ,'0000000000')|| trim(coalesce(v.check_number ,'00000000')) 
 as pwe_check_id
from ep_canada.voucher v
join ep_canada.vch_benefit_summary vbs
on v.voucher_id  = vbs.voucher_id and v.primary_src_system =vbs.primary_src_system 
where v.change_ts >=current_date
and vbs.tax_burden_id in ('EE','ER') 
;"""

ep_cn_paydetail_query = f"""
select distinct Trim(v.primary_src_system)||trim(cast(coalesce(v.tax_year,2019) as varchar(10)))||trim(coalesce(v.trans_num,' '))||
		 v.prt_co_id ||v.fid_id ||v.client_id||coalesce(v.employee_id  ,'0000000000')|| trim(coalesce(v.check_number ,'00000000')) 
 as pwe_check_id
from  ep_canada.voucher v  
join (select voucher_id ,pay_type_id,tax_year,pay_amt,hours
	from ep_canada.vch_pay_detail) vpd on vpd.voucher_id=v.voucher_id and v.tax_year=vpd.tax_year 
join  ep_canada.pay_code  pc on pc.pay_type_id =vpd.pay_type_id
where v.change_ts >= current_date
;"""

ep_cn_tax_breakdown_query = f"""
select distinct Trim(v.primary_src_system)||trim(cast(coalesce(v.tax_year,2019) as varchar(10)))||trim(coalesce(v.trans_num,' '))||
		 v.prt_co_id ||v.fid_id ||v.client_id||coalesce(v.employee_id  ,'0000000000')|| trim(coalesce(v.check_number ,'00000000')) 
 as pwe_check_id
from ep_canada.VOUCHER v 
join ep_canada.vch_tax vt on v.voucher_id = vt.voucher_id and v.primary_src_system = vt.primary_src_system 
where vt.tax_burden  in ('EE','ER')
and v.change_ts >= current_date
;"""

ep_cn_check_image_query = f"""
select Trim(v.primary_src_system)||trim(cast(coalesce(v.tax_year,2019) as varchar(10)))||trim(coalesce(v.trans_num,' '))||
		 v.prt_co_id ||v.fid_id ||v.client_id||coalesce(v.employee_id  ,'0000000000')|| trim(coalesce(v.check_number ,'00000000')) 
 as pwe_check_id	
from ep_canada.voucher v
join ep_canada.voucher_document vd
on v.voucher_id  = vd.voucher_id and v.primary_src_system =vd.primary_src_system
and v.change_ts >= current_date
;"""
# print(ep_cn_check_image_query)

pwe_cn_check_summary_query = f"""
select distinct pwe_check_id
from {tgt_schema}.{pwe_check_summary_tab} pcs 
WHERE {{CONDITIONS_PLACEHOLDER}}
and change_ts >= current_date -- interval '15 hours'
and primary_src_system = 'EPCN' 
;"""

payroll_cn_client_query = f"""
select distinct payroll_client_id 
from {tgt_schema}.payroll_client 
WHERE {{CONDITIONS_PLACEHOLDER}}
and  change_ts >= current_date -- interval '15 hours'
and primary_src_system = 'EPCN'
;
"""
# print(payroll_cn_client_query)

pwe_cn_demographic_query = f"""
select distinct pwe_employee_id  
from {tgt_schema}.{pwe_demographic_tab} 
WHERE {{CONDITIONS_PLACEHOLDER}}
and change_ts >= current_date
and primary_src_system = 'EPCN'
;
"""
# print(pwe_cn_demographic_query)

pwe_cn_benefit_query = f"""
select distinct pwe_check_id
from {tgt_schema}.{pwe_benefit_tab}
WHERE {{CONDITIONS_PLACEHOLDER}}
and change_ts >= current_date
and pwe_check_id like  'EPCN%'
;"""

pwe_cn_pay_detail_query = f"""
select distinct pwe_check_id
from {tgt_schema}.{pwe_pay_detail_tab}  
WHERE {{CONDITIONS_PLACEHOLDER}}
and change_ts >= current_date
and pwe_check_id  like  'EPCN%'
;"""

pwe_cn_tax_breakdown_query = f"""
select distinct pwe_check_id
from {tgt_schema}.{pwe_tax_breakdown_tab}   
WHERE {{CONDITIONS_PLACEHOLDER}}
and change_ts >= current_date
and pwe_check_id  like  'EPCN%'
;
"""

pwe_cn_deduction_query = f"""
select distinct pwe_check_id
from {tgt_schema}.{pwe_deduction_tab}  
WHERE {{CONDITIONS_PLACEHOLDER}}
and change_ts >= current_date
and pwe_check_id like  'EPCN%'
;"""

pwe_cn_check_supp_doc_query = f"""
select distinct pwe_check_id
from {tgt_schema}.{pwe_check_supp_doc_tab}  
WHERE {{CONDITIONS_PLACEHOLDER}}
and change_ts >= current_date
and pwe_check_id  like  'EPCN%'
;
"""

pwe_cn_chek_image_query = f"""
select distinct pwe_check_id
from {tgt_schema}.{pwe_check_image_tab} 
WHERE {{CONDITIONS_PLACEHOLDER}}
and change_ts >= current_date
and pwe_check_id  like 'EPCN%'
;
"""
# print(pwe_cn_chek_image_query)