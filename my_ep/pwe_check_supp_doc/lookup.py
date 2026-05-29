from pathlib import Path
import yaml

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent


with open(f'{get_project_root_path()}/config.yaml') as fp:
    config = yaml.safe_load(fp)


isam_schema = config['ISAM_SCHEMA']
isam_streaming_schema = config['ISAM_STREAMING_SCHEMA']
ep_analytics_schema = config['EP_ANALYTICS_SCHEMA']
ep_canada_schema = config['EP_CANADA_SCHEMA']


ep_analytics_client_tab = config['EP_ANALYTICS_CLIENT_TAB']
ep_analytics_voucher_tab = config['EP_ANALYTICS_VOUCHER_TAB']
ep_analytics_employee_tab = config['EP_ANALYTICS_EMPLOYEE_TAB']
ep_analytics_employment_tab = config['EP_ANALYTICS_EMPLOYMENT_TAB']
ep_analytics_direct_deposit_tab = config['EP_ANALYTICS_DIRECT_DEPOSIT_TAB']
ep_analytics_paydetail_tab = config['EP_ANALYTICS_PAYDETAIL_TAB']
ep_analytics_invoice_tab = config['EP_ANALYTICS_INVOICE_TAB']

ep_canada_client_tab = config['EP_CANADA_CLIENT_TAB']
ep_canada_voucher_tab = config['EP_CANADA_VOUCHER_TAB']
master_region_country_descriptions_tab = config['MASTER_REGION_COUNTRY_DESCRIPTIONS_TAB']


isam_prtd01_tab = config['ISAM_PRTD01_TAB']
isam_prtoc2_tab = config['ISAM_PRTOC2_TAB']
isam_prhbnk_tab = config['ISAM_PRHBNK_TAB']
isam_prtcuj_tab = config['ISAM_PRTCUJ_TAB']
isam_streaming_prwin1_tab = config['ISAM_STREAMING_PRWIN1_TAB']
isam_streaming_prwjbc_tab = config['ISAM_STREAMING_PRWJBC_TAB']



def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent.parent.parent


with open(f'{get_project_root_path()}/config/config_timeinterval.yaml') as fp:
    config_timinterval = yaml.safe_load(fp)

time_zone = config_timinterval['TIME_ZONE']
interval = config_timinterval['MY_EP_INTERVAL']


SELECT_QUERY_USA = f"""
WITH cte AS (
    SELECT 
        v.payroll_source,
        COALESCE(v.tax_year, 2019) AS tax_year,
        COALESCE(v.voucher_transaction_no, ' ') AS voucher_transaction_no,
        LEFT(v.fid, 4)::int AS fid_prefix,
        SUBSTRING(v.fid, 6) AS fid_suffix,
        v.client_id,
        COALESCE(SUBSTRING(v.payroll_employee_id, 6), '0000000000') AS payroll_employee_id_suffix,
        COALESCE(v.check_number, '00000000') AS check_number,
        COALESCE(b.disposition, b.void_stop_flag) AS check_status_code,
        CASE 
            WHEN b.void_stop_flag = 'S' AND (b.disposition IS NULL OR b.disposition = '') THEN 'Stop'
            WHEN b.disposition = 'X' THEN 'Cleared'
            WHEN b.disposition = 'E' THEN 'Escheated'
            WHEN b.disposition = 'C' THEN 'Cancelled'
            WHEN b.disposition = 'I' THEN 'Unknown'
            WHEN b.disposition = 'UP' THEN 'Unclaimed Property'
            ELSE 'Outstanding'
        END AS check_status_desc,
        REPLACE(REPLACE(COALESCE(TRIM(et.occupation_code),''),'"',' '),',',' ') AS occupation_code,
        REPLACE(REPLACE(COALESCE(TRIM(et.occupation_code_job_title),''),'"',' '),',',' ') AS occupation_code_job_title,
        COALESCE(p.union_no::varchar, '') AS union_contract_local_code,
        COALESCE(pr.description, '') AS union_contract_local_name,
        CASE 
            WHEN cp1.is_exactuals_client = '' THEN 'N'
            ELSE COALESCE(cp1.is_exactuals_client, 'N')
        END AS is_exactual,
        CASE 
            WHEN epd.voucher_transaction_no IS NULL THEN 'N'
            ELSE 'Y'
        END AS is_direct_deposit_only,
        CASE cp1.product_type
            WHEN 1 THEN 'Theatrical'
            WHEN 2 THEN 'TV/Free'
            WHEN 3 THEN 'Cable/Pay TV'
            WHEN 4 THEN 'Commercial'
            WHEN 5 THEN 'Corporate'
            WHEN 6 THEN 'Industrial/Educational'
            WHEN 7 THEN 'Unknown'
            WHEN 8 THEN ''
            WHEN 9 THEN 'Interactive Media'
            WHEN 10 THEN 'Other'
        END AS show_type,
        TRIM(v.affiliation) AS affiliation,
        TRIM(v.local) AS local,
        TRIM(COALESCE(RIGHT(e.ssn, 4), '')) AS last4_ssn,
        CASE 
            WHEN LENGTH(COALESCE(e.corporation_fein, '')) < 9 THEN ''
            ELSE TRIM(RIGHT(e.corporation_fein, 4))
        END AS last4_fein,
        TRIM(COALESCE(v.sep_check_type_code, '')) AS sep_check_code,
        TRIM(COALESCE(v.sep_check_type, '')) AS sep_check_code_desc,
        TRIM(
            COALESCE(
                REPLACE(
                    REPLACE(
                        regexp_replace(v.invoice_comments::text, E'\\\\\\\\x[0-9A-Fa-f]{{2}}', '', 'g'),
                        '"', ''
                    ),
                '/', ''
                ),
            '')
        ) AS inv_comments,
        COALESCE(pj.jc_trans_num,'') AS jc_trans_num,
        COALESCE(in1."source",'') AS inv_source
    FROM {ep_analytics_schema}.{ep_analytics_voucher_tab} v
    LEFT JOIN {ep_analytics_schema}.{ep_analytics_employee_tab} e ON v.payroll_employee_id = e.payroll_employee_id 
    LEFT JOIN {isam_schema}.{isam_prtd01_tab} cp1 ON v.client_id = cp1.client_no::text AND LEFT(v.payroll_employee_id, 4)::int = cp1.group_no
    LEFT JOIN {ep_analytics_schema}.{ep_analytics_employment_tab} et ON v.employment_id = et.employment_id 
    LEFT JOIN {isam_schema}.{isam_prhbnk_tab} b 
        ON v.voucher_transaction_no = b.chk_trans_no
            and v.check_number = b.chk_no ::varchar
            and v.tax_year = b.tax_year
    LEFT JOIN {isam_schema}.{isam_prtoc2_tab} p ON et.client_id = p.client_no::varchar AND et.affiliation = p.affiliation AND et."local" = p.local_no AND LEFT(et.fid, 4) = p.group_no::varchar
    LEFT JOIN {isam_schema}.{isam_prtcuj_tab} pr ON pr.record_id = p.union_no 
    LEFT JOIN {ep_analytics_schema}.{ep_analytics_direct_deposit_tab} epd ON epd.voucher_transaction_no = v.voucher_transaction_no
    LEFT JOIN ( select voucher_transaction_no as vouch_trans,tax_year,internal_invoice_number as invoice_no,STRING_AGG(SUBSTRING(REPLACE(TRIM(jbc_transaction_no), ' ', ''), 1, CHAR_LENGTH(REPLACE(TRIM(jbc_transaction_no), ' ', '')) - 2),',') AS jc_trans_num
                from {ep_analytics_schema}.{ep_analytics_paydetail_tab} where change_ts >=  CURRENT_TIMESTAMP AT TIME ZONE 'UTC' - INTERVAL '24 hours'
                group by voucher_transaction_no , internal_invoice_number  ,tax_year) pj 
    	ON v.voucher_transaction_no = trim(pj.vouch_trans) 
    	    and v.internal_invoice_number = pj.invoice_no
    	    and v.tax_year = pj.tax_year 
   LEFT JOIN  {ep_analytics_schema}.{ep_analytics_invoice_tab} in1
		ON v.internal_invoice_number  = in1.internal_invoice_number
		    and v.tax_year = in1.tax_year 
    WHERE v.change_ts >= CURRENT_TIMESTAMP AT TIME ZONE '{time_zone}' - INTERVAL '{interval}'
    and v.payroll_source  = 'EP USA'
)
-- =========================
-- Document 1
-- =========================
SELECT
    TRIM(CAST(COALESCE(v.tax_year,2019) AS varchar(10))) ||
    TRIM(COALESCE(v.voucher_transaction_no,' ')) ||
    (LEFT(v.fid,4))::int ||
    SUBSTRING(v.fid,6) ||
    TRIM(CAST(v.client_id AS varchar(10))) ||
    COALESCE(SUBSTRING(v.payroll_employee_id,6),'0000000000') ||
    TRIM(COALESCE(v.check_number,'00000000')) AS pwe_check_id,
    1 AS document_id,
    jsonb_build_object(
        'pweCheckId',
            TRIM(CAST(COALESCE(v.tax_year,2019) AS varchar(10))) ||
            TRIM(COALESCE(v.voucher_transaction_no,' ')) ||
            (LEFT(v.fid,4))::int ||
            SUBSTRING(v.fid,6) ||
            TRIM(CAST(v.client_id AS varchar(10))) ||
            COALESCE(SUBSTRING(v.payroll_employee_id,6),'0000000000') ||
            TRIM(COALESCE(v.check_number,'00000000')),
        'clientBilltoAddr',
            jsonb_build_object(
                'sourceId', 'EP',
                'addressCity', c.client_city,
                'addressLine1', c.client_address1,
                'addressLine2', c.client_address2,
                'addressLine3', c.client_address3,
                'contactEmail', '',
                'contactPhone', '',
                'addressCountry', c.client_country,
                'addressProvince', c.client_state,
                'addressPostalCode', c.client_postal_code
            )
    ) ::text AS check_document,
    TIMEZONE('UTC', NOW()) AS change_ts
from {ep_analytics_schema}.{ep_analytics_voucher_tab} v
join {ep_analytics_schema}.{ep_analytics_client_tab} c
on v.client_id =c.client_id
WHERE v.change_ts >= CURRENT_TIMESTAMP AT TIME ZONE '{time_zone}' - INTERVAL '{interval}'
and v.payroll_source  = 'EP USA'
UNION ALL
-- =========================
-- Document 2
-- =========================
SELECT
    TRIM(CAST(tax_year AS varchar(10))) ||
    voucher_transaction_no ||
    fid_prefix ||
    fid_suffix ||
    TRIM(CAST(client_id AS varchar(10))) ||
    payroll_employee_id_suffix ||
    check_number AS pwe_check_id,
    2 AS document_id,
    jsonb_build_object(
        'pweCheckId',
            TRIM(CAST(tax_year AS varchar(10))) ||
            voucher_transaction_no ||
            fid_prefix ||
            fid_suffix ||
            TRIM(CAST(client_id AS varchar(10))) ||
            payroll_employee_id_suffix ||
            check_number,
        'checkAttribute',
            jsonb_build_object(
                'checkStatusCode', COALESCE(check_status_code,''),
                'checkStatusDesc', check_status_desc,
                'classOccCode', occupation_code,
                'classOccJobTitle', occupation_code_job_title,
                'unionContractLocalCode', union_contract_local_code,
                'unionContractLocalName', union_contract_local_name,
                'isExactual', is_exactual,
                'isDirectDepositOnly', is_direct_deposit_only,
                'showType', COALESCE(show_type,'Unknown Show Type'),
                'affiliation', affiliation,
                'local', local,
                'epCode', affiliation || local,
                'last4Ssn', last4_ssn,
                'last4Fein', last4_fein,
                'sepCheckCode', sep_check_code,
                'sepCheckCodeDesc', sep_check_code_desc,
                'jcTransNum', jc_trans_num,
                'invComments', inv_comments,
                'invSource', inv_source
            )
    ) ::text AS check_document,
    TIMEZONE('UTC', NOW()) AS change_ts
FROM cte;
"""



SELECT_QUERY_USA1 = f"""
WITH cte AS (
    SELECT 
        v.payroll_source,
        COALESCE(v.tax_year, 2019) AS tax_year,
        COALESCE(v.voucher_transaction_no, ' ') AS voucher_transaction_no,
        LEFT(v.fid, 4)::int AS fid_prefix,
        SUBSTRING(v.fid, 6) AS fid_suffix,
        v.client_id,
        COALESCE(SUBSTRING(v.payroll_employee_id, 6), '0000000000') AS payroll_employee_id_suffix,
        COALESCE(v.check_number, '00000000') AS check_number,
        COALESCE(b.disposition, '') AS check_status_code,
        CASE 
            WHEN b.void_stop_flag = 'S' AND (b.disposition IS NULL OR b.disposition = '') THEN 'Stop'
            WHEN b.disposition = 'X' THEN 'Cleared'
            WHEN b.disposition = 'E' THEN 'Escheated'
            WHEN b.disposition = 'C' THEN 'Cancelled'
            WHEN b.disposition = 'I' THEN 'Unknown'
            WHEN b.disposition = 'UP' THEN 'Unclaimed Property'
            ELSE 'Outstanding'
        END AS check_status_desc,
        Replace(Replace(Coalesce(TRIM(et.occupation_code),''),'"',' '),',',' ') AS occupation_code,
        Replace(Replace(COALESCE(TRIM(et.occupation_code_job_title),''),'"',' '),',',' ') AS occupation_code_job_title,
        COALESCE(p.union_no::varchar, '') AS union_contract_local_code,
        COALESCE(pr.description, '') AS union_contract_local_name,
        CASE 
            WHEN cp1.is_exactuals_client = '' THEN 'N'
            ELSE COALESCE(cp1.is_exactuals_client, 'N')
        END AS is_exactual,
        CASE 
            WHEN epd.voucher_transaction_no IS NULL THEN 'N'
            ELSE 'Y'
        END AS is_direct_deposit_only,
        CASE cp1.product_type
            WHEN 1 THEN 'Theatrical'
            WHEN 2 THEN 'TV/Free'
            WHEN 3 THEN 'Cable/Pay TV'
            WHEN 4 THEN 'Commercial'
            WHEN 5 THEN 'Corporate'
            WHEN 6 THEN 'Industrial/Educational'
            WHEN 7 THEN 'Unknown'
            WHEN 8 THEN ''
            WHEN 9 THEN 'Interactive Media'
            WHEN 10 THEN 'Other'
        END AS show_type,
        TRIM(v.affiliation) AS affiliation,
        TRIM(v.local) AS local,
        TRIM(COALESCE(RIGHT(e.ssn, 4), '     ')) AS last4_ssn,
        CASE 
            WHEN LENGTH(COALESCE(e.corporation_fein, '     ')) < 9 THEN ''
            ELSE TRIM(RIGHT(e.corporation_fein, 4))
        END AS last4_fein,
        TRIM(COALESCE(v.sep_check_type_code, '')) AS sep_check_code,
        TRIM(COALESCE(v.sep_check_type, '')) AS sep_check_code_desc,
        --TRIM(COALESCE(REPLACE(REPLACE(v.invoice_comments, '"', ''), '', '/'), '')) AS inv_comments,
        TRIM(COALESCE(REPLACE(REPLACE(regexp_replace(v.invoice_comments::text, E'\\\\\\\\x[0-9A-Fa-f]{{2}}', '', 'g'),'"', ''),'/', ''),'')) AS inv_comments,
        COALESCE(pj.jc_trans_num,'') as jc_trans_num,
        COALESCE(in1."source",'') as inv_source
    FROM {ep_analytics_schema}.{ep_analytics_voucher_tab} v
    LEFT JOIN {ep_analytics_schema}.{ep_analytics_employee_tab} e ON v.payroll_employee_id = e.payroll_employee_id 
    LEFT JOIN {isam_schema}.{isam_prtd01_tab} cp1 ON v.client_id = cp1.client_no::text AND LEFT(v.payroll_employee_id, 4)::int = cp1.group_no
    LEFT JOIN {ep_analytics_schema}.{ep_analytics_employment_tab} et ON v.employment_id = et.employment_id 
    LEFT JOIN {isam_schema}.{isam_prhbnk_tab} b 
        ON v.voucher_transaction_no = b.chk_trans_no
            and v.check_number = b.chk_no ::varchar
            and v.tax_year = b.tax_year
    LEFT JOIN {isam_schema}.{isam_prtoc2_tab} p ON et.client_id = p.client_no::varchar AND et.affiliation = p.affiliation AND et."local" = p.local_no AND LEFT(et.fid, 4) = p.group_no::varchar
    LEFT JOIN {isam_schema}.{isam_prtcuj_tab} pr ON pr.record_id = p.union_no 
    LEFT JOIN {ep_analytics_schema}.{ep_analytics_direct_deposit_tab} epd ON epd.voucher_transaction_no = v.voucher_transaction_no
    LEFT JOIN ( select voucher_transaction_no as vouch_trans,tax_year,internal_invoice_number as invoice_no,STRING_AGG(SUBSTRING(REPLACE(TRIM(jbc_transaction_no), ' ', ''), 1, CHAR_LENGTH(REPLACE(TRIM(jbc_transaction_no), ' ', '')) - 2),',') AS jc_trans_num
                from {ep_analytics_schema}.{ep_analytics_paydetail_tab} where change_ts >=  CURRENT_TIMESTAMP AT TIME ZONE 'UTC' - INTERVAL '24 hours'
                group by voucher_transaction_no , internal_invoice_number  ,tax_year) pj 
    	ON v.voucher_transaction_no = trim(pj.vouch_trans) 
    	    and v.internal_invoice_number = pj.invoice_no
    	    and v.tax_year = pj.tax_year 
   LEFT JOIN  {ep_analytics_schema}.{ep_analytics_invoice_tab} in1
		ON v.internal_invoice_number  = in1.internal_invoice_number
		    and v.tax_year = in1.tax_year 
    WHERE v.change_ts >= CURRENT_TIMESTAMP AT TIME ZONE '{time_zone}' - INTERVAL '{interval}'
    and v.payroll_source  = 'EP USA'
)
select trim(cast(coalesce(v.tax_year ,2019) as varchar(10)))||trim(coalesce(v.voucher_transaction_no  ,' ')) || (left(v.fid,4))::int ||substring(v.fid,6)  ||trim(cast(v.client_id  as varchar(10)))||
				coalesce(substring(v.payroll_employee_id,6) ,'0000000000')|| trim(coalesce(v.check_number,'00000000'))
			 as pwe_check_id,
		1 as document_id,
		'{{"pweCheckId": "' || trim(cast(coalesce(v.tax_year ,2019) as varchar(10)))||trim(coalesce(v.voucher_transaction_no  ,' ')) || (left(v.fid,4))::int ||substring(v.fid,6)  ||trim(cast(v.client_id  as varchar(10)))||
				coalesce(substring(v.payroll_employee_id,6) ,'0000000000')|| trim(coalesce(v.check_number,'00000000'))||
        '", "clientBilltoAddr": {{ "sourceId": "' || case when v.payroll_source  = 'EP USA' then 'EP' end || 
		'", "addressCity": "' || c.client_city || 
		'", "addressLine1": "' || c.client_address1 || 
		'", "addressLine2": "' || c.client_address2 ||
        '", "addressLine3": "' || c.client_address3 ||
        '", "contactEmail": "' || '' ||
        '", "contactPhone": "' || '' ||
        '", "addressCountry": "' || c.client_country ||
        '", "addressProvince": "' || c.client_state ||
        '", "addressPostalCode": "' || c.client_postal_code || '"}}}}' AS check_document,
        TIMEZONE('UTC'::text, NOW()) AS change_ts
from {ep_analytics_schema}.{ep_analytics_voucher_tab} v
join {ep_analytics_schema}.{ep_analytics_client_tab} c
on v.client_id =c.client_id
WHERE v.change_ts >= CURRENT_TIMESTAMP AT TIME ZONE '{time_zone}' - INTERVAL '{interval}'
and v.payroll_source  = 'EP USA'
UNION ALL
SELECT 
    TRIM(CAST(tax_year AS varchar(10))) || voucher_transaction_no || fid_prefix || fid_suffix || TRIM(CAST(client_id AS varchar(10))) || payroll_employee_id_suffix || check_number
     AS pwe_check_id,
    2 AS document_id,
    '{{"pweCheckId": "' || 
    TRIM(CAST(tax_year AS varchar(10))) || voucher_transaction_no || fid_prefix || fid_suffix || TRIM(CAST(client_id AS varchar(10))) || payroll_employee_id_suffix || check_number|| 
    '", "checkAttribute": {{ "checkStatusCode": "' || COALESCE(check_status_code,'') || 
    '", "checkStatusDesc": "' || check_status_desc || 
    '", "classOccCode": "' || occupation_code || 
    '", "classOccJobTitle": "' || occupation_code_job_title || 
    '", "unionContractLocalCode": "' || union_contract_local_code ||
    '", "unionContractLocalName": "' || union_contract_local_name ||
    '", "isExactual": "' || is_exactual ||
    '", "isDirectDepositOnly": "' || is_direct_deposit_only ||
    '", "showType": "' || coalesce(show_type,'Unknown Show Type') ||
    '", "affiliation": "' || affiliation ||
    '", "local": "' || local || 
    '", "epCode": "' || affiliation || local ||
    '", "last4Ssn": "' || last4_ssn ||
    '", "last4Fein": "' || last4_fein ||
    '", "sepCheckCode": "' || sep_check_code ||
    '", "sepCheckCodeDesc": "' || sep_check_code_desc ||
    '", "jcTransNum": "' || jc_trans_num ||
    '", "invComments": "' || inv_comments ||
    '", "invSource": "' || inv_source || '"}}}}' AS check_document,
    TIMEZONE('UTC'::text, NOW()) AS change_ts
FROM cte
;
"""

# print(SELECT_QUERY_USA)


SELECT_QUERY_CANADA = f"""
select Trim(v.primary_src_system)||trim(cast(coalesce(v.tax_year,2019) as varchar(10)))||trim(coalesce(v.trans_num,' '))||
		 v.prt_co_id ||v.fid_id ||v.client_id||coalesce(v.employee_id  ,'0000000000')|| trim(coalesce(v.check_number ,'00000000')) 
        as pwe_check_id,
		1 as document_id,
		'{{"pweCheckId": "' || Trim(v.primary_src_system)||trim(cast(coalesce(v.tax_year,2019) as varchar(10)))||trim(coalesce(v.trans_num,' '))||
		 v.prt_co_id ||v.fid_id ||v.client_id||coalesce(v.employee_id  ,'0000000000')|| trim(coalesce(v.check_number ,'00000000'))||
        '", "clientBilltoAddr": {{ "sourceId": "' || 'EPCN'|| 
		'", "addressCity": "' || regexp_replace(TRIM(COALESCE(c.Billto_City, '')), E'[\\r\\n]+', ' ', 'g') || 
		'", "addressLine1": "' || regexp_replace(TRIM(COALESCE(c.Billto_Addr1, '')), E'[\\r\\n]+', ' ', 'g')|| 
		'", "addressLine2": "' || regexp_replace(TRIM(COALESCE(c.Billto_Addr2, '')), E'[\\r\\n]+', ' ', 'g') ||
        '", "addressLine3": "' || regexp_replace(TRIM(COALESCE(c.Billto_Addr3, '')), E'[\\r\\n]+', ' ', 'g') ||
        '", "contactEmail": "' || TRIM(COALESCE(REPLACE(REPLACE(c.Billto_EMAIL, '"', '.'), ',', '.'), '')) ||
        '", "contactPhone": "' || TRIM(COALESCE(REPLACE(REPLACE(c.Billto_Phone, '"', '.'), ',', '.'), '')) ||
        '", "addressCountry": "' || TRIM(mrcd.country_alt_name) ||
        '", "addressProvince": "' || TRIM(c.Billto_Region_id) ||
        '", "addressPostalCode": "' || TRIM(REPLACE(REPLACE(c.Billto_postal_Code, '''', ''), ',', '.')) || '"}}}}' AS check_document,
        TIMEZONE('UTC'::text, NOW()) AS change_ts
from {ep_canada_schema}.{ep_canada_voucher_tab} v
join {ep_canada_schema}.{ep_canada_client_tab} c
on v.client_id =c.client_id and v.primary_src_system = c.primary_src_system
left join(select distinct country_alt_name,trim(region_alt_nam) as region_alt_nam,country_id
       from {ep_analytics_schema}.{master_region_country_descriptions_tab}) mrcd
       on c.billto_region_id = mrcd.region_alt_nam
       and c.billto_country_id = mrcd.country_id::varchar
WHERE v.change_ts >= CURRENT_DATE
and v.primary_src_system  = 'EPCN'
;"""

# print(SELECT_QUERY_CANADA)