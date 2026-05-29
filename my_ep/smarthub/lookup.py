from pathlib import Path
import yaml

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent


with open(f'{get_project_root_path()}/config.yaml') as fp:
    config = yaml.safe_load(fp)


tgt_schema = config['TGT_SCHEMA']
tgt_table = config['TGT_TABLE']

pwe_check_summary_tab = config['PWE_CHECK_SUMMARY']
pwe_demographic_tab = config['PWE_DEMOGRAPHIC']
pwe_check_supp_doc_tab = config['PWE_CHECK_SUPP_DOC']
payroll_document_tab = config['PAYROLL_DOCUMENT']

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent.parent.parent


with open(f'{get_project_root_path()}/config/config_timeinterval.yaml') as fp:
    config_timinterval = yaml.safe_load(fp)

time_zone = config_timinterval['TIME_ZONE']
interval = config_timinterval['MY_EP_INTERVAL']

SELECT_QUERY = f"""
with picked_records AS (
    SELECT pwe_check_id 
    FROM {tgt_schema}.{tgt_table}
    WHERE process_status = 'PICKED'
)
select c.pwe_check_id
    ,max(c.client_id) as pwe_client_id
    ,max(c.pwe_employee_id) as pwe_employee_id
    ,trim(max(c.fid_id)) as pwe_fid_id
    ,trim(max(c.prt_co_id)) as pwe_prt_co_id
    ,max(c.check_number) pwe_check_number
    ,max(pdd.pwe_invoice_number) as pwe_invoice_number
    ,c.tax_year
    ,Max(c.trans_num) as trans_num
    ,max(pdd.external_invoice_number) as external_invoice_number
    ,max(pdd.document_id) as document_id
    ,max(c.primary_src_system) as primary_src_system
    ,max(csd.check_document->'checkAttribute'->>'unionContractLocalCode') as union_contract_local_code
    ,max(csd.check_document->'checkAttribute'->>'unionContractLocalName') as union_contract_local_name
    --apply on hold logic and misc upate to pick on  hold columns (ep_code,jc_trans_no and invoice_source_name )
    ,max(csd.check_document->'checkAttribute'->>'epCode') as ep_code
    ,max(csd.check_document->'checkAttribute'->>'affiliation') as affiliation
    ,max(csd.check_document->'checkAttribute'->>'local') as local_code
    ,max(c.production_name) as production_name
    ,max(pd.pwe_first_name) as pwe_first_name
    ,max(pd.pwe_middle_name) as pwe_middle_name
    ,max(pd.pwe_last_name) as pwe_last_name
    ,max(pd.corp_name) as corp_name
    ,substring(max(c.work_region),1,2)::varchar(2) as work_state
    ,substring(max(c.residence_region),1,2)::varchar(2) as resident_state
    ,max(c.payperiod_end_date) as week_ending_date
    ,case when max(c.primary_src_system)='EP' then 0 else 1 end as is_non_ep_checks
    ,NULL as process_error_text
    ,max(csd.check_document->'checkAttribute'->>'last4Ssn') as pwe_last_4_ssn
    ,max(csd.check_document->'checkAttribute'->>'last4Fein') as corp_last_4_fein
    --,case when MAX(csd.check_document->'checkAttribute'->>'last4Ssn') = '' THEN 'ON_HOLD'
      --ELSE 'READY_FOR_PICKUP' 
    --END as process_status
    , CASE 
        WHEN NULLIF(MAX(csd.check_document->'checkAttribute'->>'last4Ssn'), '') IS NULL THEN 'ON_HOLD'
        WHEN NULLIF(MAX(csd.check_document->'checkAttribute'->>'epCode'), '') IS NULL THEN 'ON_HOLD'
        WHEN NULLIF(MAX(csd.check_document->'checkAttribute'->>'jcTransNum'), '') IS NULL THEN 'ON_HOLD'
  ELSE 'READY_FOR_PICKUP'
  END AS process_status
    ,c.check_process_date as process_date
    ,CURRENT_TIMESTAMP as creation_date
    ,NULL as update_date
    ,max(csd.check_document->'checkAttribute'->>'classOccCode') as occ_code
    ,max(csd.check_document->'checkAttribute'->>'classOccJobTitle') as occ_job_title
    ,max(csd.check_document->'checkAttribute'->>'sepCheckCode') as sep_check_code
    ,max(csd.check_document->'checkAttribute'->>'sepCheckCodeDesc') as sep_check_code_desc
    ,cast(max(pd.prt_co_id) as varchar(10)) as pwe_group_no
    ,trim(max(pd.corp_fein_id)) as corp_fein
    ,trim(max(pwe_type_code)) as pwe_employee_type
    ,max(csd.check_document->'checkAttribute'->>'jcTransNum') as jc_trans_no
    ,max(csd.check_document->'checkAttribute'->>'invComments') as invoice_comment
    ,max(csd.check_document->'checkAttribute'->>'invSource') as invoice_source_name
    ,max(c.job_title) as start_card_job_title
    ,timezone('UTC'::text, now()) as change_ts
from {tgt_schema}.{pwe_check_summary_tab} c 
join {tgt_schema}.{pwe_demographic_tab} pd
    on pd.pwe_demographic_key=c.pwe_demographic_key 
left join {tgt_schema}.{pwe_check_supp_doc_tab} csd
    on (csd.pwe_check_id=c.pwe_check_id and csd.document_id=2)
join {tgt_schema}.{payroll_document_tab} pdd
    on pdd.pwe_check_id=c.pwe_check_id
LEFT JOIN picked_records pr
    ON c.pwe_check_id = pr.pwe_check_id
where c.change_ts  > current_timestamp at time zone '{time_zone}' - interval '{interval}'
AND pr.pwe_check_id IS NULL
group by c.pwe_check_id,c.tax_year,c.check_process_date
;"""

# print(SELECT_QUERY)
