from pathlib import Path
import yaml
import pandas as pd
import datetime as dt

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent


with open(f'{get_project_root_path()}/config.yaml') as fp:
    config = yaml.safe_load(fp)

    isam_schema = config['ISAM_SCHEMA']
    ep_analytics_schema = config['EP_ANALYTICS_SCHEMA']
    ep_canada_schema = config['EP_CANADA_SCHEMA']

    epus_voucher_tab = config['EPUS_VOUCHER_TAB']
    epus_fringe_ee_tab = config['EPUS_FRINGEE_EE_TAB']
    epus_direct_deposit_tab = config['EPUS_DIRECT_DEPOSIT_TAB']
    epus_deduction_tab = config['EPUS_DEDUCTION_TAB']

    epcn_voucher_tab = config['EPCN_VOUCHER_TAB']
    epcn_fid_tab = config['EPCN_FID_TAB']
    epcn_vch_ded_tab = config['EPCN_VCH_DED_TAB']
    epcn_vch_tax_tab = config['EPCN_VCH_TAX_TAB']
    epcn_vch_ben_summ_tab = config['EPCN_VCH_BEN_SUMM_TAB']
    epcn_invoice_tab = config['EP_CN_INVOICE_TAB']

    tgt_schema = config['TGT_SCHEMA']
    pwe_check_summary_tab = config['PWE_CHECK_SUMMARY_TAB']

    process_date = dt.date.today() - dt.timedelta(1)
    # change_ts = dt.datetime.utcnow()
    # print('process_date:',process_date)
    # print("change_ts:", change_ts)



ep_analytics_USA_query = f"""
with fringe_ee as (
	select  internal_invoice_number ,voucher_transaction_no ,tax_year 
		,sum(case when subject_type = 'FIT' then subject_to_amount else 0 end) as FIT_Subject_Amount
		,sum(case when is_benefit =0 then fringe_amount else 0 end ) as Total_Tax_Amount
		,sum(case when is_benefit =0 then ytd_amount else 0 end ) as Total_Tax_Amount_YTD --ytd_amount
		,sum(case when is_benefit =1 then fringe_amount else 0 end ) as total_benefit_amount
	from {ep_analytics_schema}.{epus_fringe_ee_tab}
	where change_ts >= '{process_date}'--current_date-1
	group by internal_invoice_number ,voucher_transaction_no ,tax_year )
select process_date
    ,coalesce(sum(v.gross_amount),0) as check_gross_amount_us_source
    ,Round(coalesce(sum(v.net_amount),0),4) as check_Amount_us_source
    ,coalesce(sum(v.ytd_gross_amount),0) as Check_Gross_Amount_YTD_us_source
    ,coalesce(sum(dd.deduction_amount),0) as Total_Deduction_Amount_us_source  --Non direct deposit
    ,coalesce(sum(dd.deduction_amount_ytd),0) as Total_Deduction_Amount_YTD_us_source --Non direct deposit
    ,Round(coalesce(sum(v.net_amount),0),4) + round(Coalesce(sum(d.direct_deduction_amount),0),4) as net_amount_us_source
    ,coalesce(sum(d.direct_deduction_amount) ,0) as Direct_Deposit_Amount_us_source
    ,coalesce(sum(fb_ee.FIT_Subject_Amount),0) as FIT_Subject_Amount_us_source
    ,coalesce(sum(fb_ee.Total_Tax_Amount),0) as Total_Tax_Amount_us_source
    ,coalesce(sum(fb_ee.Total_Tax_Amount_YTD),0) as Total_Tax_Amount_YTD_us_source
    ,coalesce(sum(fb_ee.total_benefit_amount) ,0) as total_benefit_amount_us_source
from {ep_analytics_schema}.{epus_voucher_tab} v 
left join (select internal_invoice_number ,voucher_transaction_no , tax_year
			 ,sum(coalesce(deduction_amount,0)) as deduction_amount 
			 ,sum(coalesce(ytd_amount,0)) as deduction_amount_ytd
		from {ep_analytics_schema}.{epus_deduction_tab}
where change_ts >= '{process_date}'--current_date-1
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
left join (select internal_invoice_number ,voucher_transaction_no , tax_year
			 ,sum(coalesce(deduction_amount,0)) as direct_deduction_amount 
			 from {ep_analytics_schema}.{epus_deduction_tab}
where change_ts >= '{process_date}'--current_date-1
    and deduction_code IN (
        '37','472','497','503','508','509','510','518','521','522','526',
        '530','531','543','544','545','546','567','568','582','583','600','601'
    ) 
		group by internal_invoice_number ,voucher_transaction_no,tax_year) d 
	on v.voucher_transaction_no =d.voucher_transaction_no 
	and v.internal_invoice_number =d.internal_invoice_number
	and v.tax_year = d.tax_year
WHERE v.change_ts >= '{process_date}'--current_date-1
and v.process_date = '{process_date}' 
and trim(v.payroll_source)='EP USA'
and v.check_type_code='9'
group by v.process_date
;
"""
# print(ep_analytics_USA_query)


ep_analytics_canada_query = f"""
select v.process_date
,round(coalesce(sum(v.gross_amt),0),4) as check_gross_amount_cn_source
,round(coalesce(sum(v.net_amt),0),4) as check_Amount_cn_source
,0.00 as Check_Gross_Amount_YTD_cn_source
,coalesce(sum(vd.total_ded_amount), 0) as Total_Deduction_Amount_cn_source --Non direct deposit
,coalesce (sum(vd.total_ytd_ded_amount),0) as Total_Deduction_Amount_YTD_cn_source --Non direct deposit
,round(coalesce(sum(v.net_amt),0),4) + round(Coalesce(sum(dd.deduction_amount) ,0),4) as net_amount_cn_source
,round(coalesce(sum(dd.deduction_amount),0),4) as Direct_Deposit_Amount_cn_source
,0.00 as FIT_Subject_Amount_cn_source
,coalesce(sum(vt.Total_Tax_Amount),0) as Total_Tax_Amount_cn_source
,coalesce(sum(vt.Total_Tax_Amount_YTD),0) as Total_Tax_Amount_YTD_cn_source
,coalesce(sum(vb.total_benefit_amount),0) as total_benefit_amount_cn_source
from {ep_canada_schema}.{epcn_voucher_tab} v
left join (select voucher_id,sum(deduction_amt) as total_ded_amount, sum(ytd_amount) as total_ytd_ded_amount 
			   from {ep_canada_schema}.{epcn_vch_ded_tab} 
			   where change_ts >= '{process_date}'--current_date-1
			   group by voucher_id ) vd on v.voucher_id = vd.voucher_id 
left join (select voucher_id 
				,sum(amount) as Total_Tax_Amount
				,sum(ytd_amt) as Total_Tax_Amount_YTD
			from {ep_canada_schema}.{epcn_vch_tax_tab} 
			where tax_burden ='EE'
            and change_ts >= '{process_date}'--current_date-1
			group by voucher_id ) vt on vt.voucher_id = v.voucher_id 
left join (select voucher_id , sum(amount) as total_benefit_amount
			from {ep_canada_schema}.{epcn_vch_ben_summ_tab}
			where change_ts >= '{process_date}'--current_date-1
			group by voucher_id) vb on v.voucher_id = vb.voucher_id 
left join (select check_number  ,voucher_transaction_no 
			   ,sum(deposit_amount) as deduction_amount  
		from {ep_analytics_schema}.{epus_direct_deposit_tab}
		group by check_number  ,voucher_transaction_no,check_number) dd  
	on v.trans_num  =dd.voucher_transaction_no 
	and v.check_number  = dd.check_number
where v.change_ts >= '{process_date}'--current_date-1
and v.process_date >= '{process_date}'--current_date-1
and trim(v.primary_src_system)='EPCN'
and v.check_type='9'
group by v.process_date
;
"""
# print(ep_analytics_canada_query)


pwe_check_summary_USA_query = f"""
        SELECT check_process_date as process_date
        ,sum(check_gross_amount) as check_gross_amount_us_target	
        ,sum(net_amount) as	net_amount_us_target
        ,sum(check_amount) as check_amount_us_target
        ,sum(direct_deposit_amount) as direct_deposit_amount_us_target
        ,sum(check_gross_amount_ytd) as	check_gross_amount_ytd_us_target
        ,sum(fit_subject_amount) as fit_subject_amount_us_target
        ,sum(total_deduction_amount) as total_deduction_amount_us_target
        ,sum(total_tax_amount) as total_tax_amount_us_target
        ,sum(total_deduction_amount_ytd) as total_deduction_amount_ytd_us_target
        ,sum(total_tax_amount_ytd) as total_tax_amount_ytd_us_target
        ,sum(total_benefit_amount) as total_benefit_amount_ytd_us_target
        FROM {tgt_schema}.{pwe_check_summary_tab}
        WHERE change_ts >= '{process_date}'--current_date-1
        and check_process_date = '{process_date}'
        and primary_src_system = 'EP'
        group by check_process_date
        ;
        """
# print(pwe_check_summary_USA_query)

pwe_check_summary_CN_query = f"""
SELECT check_process_date as process_date
        ,sum(check_gross_amount) as check_gross_amount_cn_target	
        ,sum(net_amount) as	net_amount_cn_target
        ,sum(check_amount) as check_amount_cn_target
        ,sum(direct_deposit_amount) as direct_deposit_amount_cn_target
        ,sum(check_gross_amount_ytd) as	check_gross_amount_ytd_cn_target
        ,sum(fit_subject_amount) as fit_subject_amount_cn_target
        ,sum(total_deduction_amount) as total_deduction_amount_cn_target
        ,sum(total_tax_amount) as total_tax_amount_cn_target
        ,sum(total_deduction_amount_ytd) as total_deduction_amount_ytd_cn_target
        ,sum(total_tax_amount_ytd) as total_tax_amount_ytd_cn_target
        ,sum(total_benefit_amount) as total_benefit_amount_ytd_cn_target
from {tgt_schema}.{pwe_check_summary_tab} pcs 
where change_ts >= '{process_date}'--current_date-1
and Check_Process_Date = date '{process_date}'--current_date-1
and primary_src_system = 'EPCN' 
group by check_process_date
;"""
# print(pwe_check_summary_CN_query)