from pathlib import Path
import yaml

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent

with open(f'{get_project_root_path()}/config.yaml') as fp:
    config = yaml.safe_load(fp)

tgt_schema = config['TGT_SCHEMA']
tgt_table = config['TGT_TABLE']
tgt_table1 = config['TGT_TABLE1']
pwe_check_supp_doc_table = config['PWE_CHECK_SUPP_DOC']

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent.parent.parent.parent

with open(f'{get_project_root_path()}/config/config_timeinterval.yaml') as fp:
    config_timinterval = yaml.safe_load(fp)

time_zone = config_timinterval['TIME_ZONE']
interval = config_timinterval['MY_EP_INTERVAL']

UPDATE_PWE_CHECK_SUPP_DOC_QUERY = f""" UPDATE {tgt_schema}.{tgt_table} sm
SET  
    process_status = case when csd.check_document->'checkAttribute'->>'last4Ssn' = '' THEN 'ON_HOLD'
                          when csd.check_document->'checkAttribute'->>'epCode' IS NULL THEN 'ON_HOLD'
                          when csd.check_document->'checkAttribute'->>'jcTransNum' = '' THEN 'ON_HOLD'    
                          --when csd.check_document->'checkAttribute'->>'invSource' = '' THEN 'ON_HOLD'  
                          --WHEN sm.process_status = 'PICKED' THEN 'PICKED'
	                ELSE 'READY_FOR_PICKUP'  END 
        , pwe_last_4_ssn = csd.check_document->'checkAttribute'->>'last4Ssn'
        , ep_code = csd.check_document->'checkAttribute'->>'epCode'
        , invoice_source_name = csd.check_document->'checkAttribute'->>'invSource'
        , jc_trans_no = csd.check_document->'checkAttribute'->>'jcTransNum'
        , change_ts = timezone('UTC'::text, now())
                from {tgt_schema}.{pwe_check_supp_doc_table} csd
                where sm.pwe_check_id = csd.pwe_check_id 
                        and csd.document_id = 2
			--and sm.process_status <> 'PICKED'
                        and csd.change_ts >= CURRENT_TIMESTAMP AT TIME ZONE '{time_zone}' - INTERVAL '{interval}'
                               ;"""

# print(UPDATE_PWE_CHECK_SUPP_DOC_QUERY)

