from pathlib import Path
import yaml

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent

with open(f'{get_project_root_path()}/config.yaml') as fp:
    config = yaml.safe_load(fp)

tgt_schema = config['TGT_SCHEMA']
tgt_table = config['TGT_TABLE']

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent.parent.parent.parent

with open(f'{get_project_root_path()}/config/config_timeinterval.yaml') as fp:
    config_timinterval = yaml.safe_load(fp)

time_zone = config_timinterval['TIME_ZONE']
interval = config_timinterval['MY_EP_INTERVAL']

isam_schema = config['ISAM_SCHEMA']
isam_streaming_schema = config['ISAM_STREAMING_SCHEMA']
ep_analytics_schema = config['EP_ANALYTICS_SCHEMA']

ep_analytics_voucher_tab = config['EP_ANALYTICS_VOUCHER_TAB']
ep_analytics_employee_tab = config['EP_ANALYTICS_EMPLOYEE_TAB']
isam_streaming_prwin1_tab = config['ISAM_STREAMING_PRWIN1_TAB']
isam_streaming_prwjbc_tab = config['ISAM_STREAMING_PRWJBC_TAB']


SELECT_CHECK_SUPP_DOC = f"""SELECT 
    TRIM(CAST(v.tax_year AS varchar(10))) || 
    COALESCE(v.voucher_transaction_no, ' ') || 
    LEFT(v.fid, 4)::int || 
    SUBSTRING(v.fid, 6) || 
    TRIM(CAST(v.client_id AS varchar(10))) || 
    COALESCE(SUBSTRING(v.payroll_employee_id, 6), '0000000000') || 
    COALESCE(v.check_number, '00000000') AS pwe_check_id,
    COALESCE(pj.jc_trans_num, '') AS jc_trans_num,
    COALESCE(in1."source", '') AS inv_source,
    TRIM(v.affiliation) || TRIM(v.local) AS ep_code,
    TRIM(COALESCE(RIGHT(e.ssn, 4), '     ')) AS last4_ssn
FROM {ep_analytics_schema}.{ep_analytics_voucher_tab} v
LEFT JOIN {ep_analytics_schema}.{ep_analytics_employee_tab} e ON v.payroll_employee_id = e.payroll_employee_id 
LEFT JOIN (
    SELECT 
        vouch_trans, tax_year, invoice_no,
        STRING_AGG(SUBSTRING(REPLACE(TRIM(trans_no), ' ', ''), 1, CHAR_LENGTH(REPLACE(TRIM(trans_no), ' ', '')) - 2), ',') AS jc_trans_num
    FROM {isam_streaming_schema}.{isam_streaming_prwjbc_tab} 
    GROUP BY vouch_trans, invoice_no, tax_year
) pj ON 
    v.voucher_transaction_no = TRIM(pj.vouch_trans) AND 
    v.internal_invoice_number = pj.invoice_no AND 
    v.tax_year = pj.tax_year
LEFT JOIN {isam_streaming_schema}.{isam_streaming_prwin1_tab}  in1 ON 
    v.internal_invoice_number = CONCAT(TRIM(in1.invoice_prefix), TRIM(in1.process_group), ' ', TRIM(in1.invoice_no)) AND 
    v.tax_year = in1.tax_year
WHERE v.process_date = CURRENT_DATE --CURRENT_TIMESTAMP AT TIME ZONE '{time_zone}' - INTERVAL '{interval}'
  AND v.payroll_source = 'EP USA'
  ;
"""

# print(SELECT_CHECK_SUPP_DOC)



# UPDATE_QUERY = f""" UPDATE {tgt_schema}.{tgt_table} csd
#     SET check_document = jsonb_set(jsonb_set(jsonb_set(csd.check_document,
#             '{{checkAttribute,invSource}}', to_jsonb(%s::text), true),
#             '{{checkAttribute,jcTransNum}}', to_jsonb(%s::text), true),
#             '{{checkAttribute,epCode}}', to_jsonb(%s::text), true),
#             '{{checkAttribute,last4_ssn}}', to_jsonb(%s::text), true)
# 	,change_ts = current_timestamp
#     WHERE csd.pwe_check_id = %s
#     AND csd.document_id = 2
#     AND csd.change_ts >= CURRENT_TIMESTAMP AT TIME ZONE '{time_zone}' - INTERVAL '{interval}'
#     AND ((csd.check_document->'checkAttribute'->>'jcTransNum' = '')
#             --OR (csd.check_document->'checkAttribute'->>'invSource' = '')
#             OR (csd.check_document->'checkAttribute'->>'epCode' IS NULL)
#             OR (csd.check_document->'checkAttribute'->>'last4_ssn' = ''))
#                 ;"""


UPDATE_QUERY = f""" UPDATE {tgt_schema}.{tgt_table} csd
    SET check_document = jsonb_set(
        jsonb_set(
            jsonb_set(
                jsonb_set(
                    csd.check_document,
                    ARRAY['checkAttribute', 'invSource'], to_jsonb(%s::text), true
                ),
                ARRAY['checkAttribute', 'jcTransNum'], to_jsonb(%s::text), true
            ),
            ARRAY['checkAttribute', 'epCode'], to_jsonb(%s::text), true
        ),
        ARRAY['checkAttribute', 'last4_ssn'], to_jsonb(%s::text), true
    ),
    change_ts = timezone('UTC'::text, now())
    WHERE csd.pwe_check_id = %s
    AND csd.document_id = 2
    AND csd.change_ts >= CURRENT_DATE --CURRENT_TIMESTAMP AT TIME ZONE '{time_zone}' - INTERVAL '{interval}'
    AND (
        csd.check_document->'checkAttribute'->>'jcTransNum' = ''
        OR csd.check_document->'checkAttribute'->>'epCode' IS NULL
        OR csd.check_document->'checkAttribute'->>'last4_ssn' = ''
    );
"""

# print(UPDATE_QUERY)
