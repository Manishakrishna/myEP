from pathlib import Path
import yaml

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent

with open(f'{get_project_root_path()}/config.yaml') as fp:
    config = yaml.safe_load(fp)

tgt_schema = config['TGT_SCHEMA']
tgt_table = config['TGT_TABLE']
pwe_check_summary_tab = config['PWE_CHECK_SUMMARY_TAB']

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent.parent.parent.parent

with open(f'{get_project_root_path()}/config/config_timeinterval.yaml') as fp:
    config_timinterval = yaml.safe_load(fp)

time_zone = config_timinterval['TIME_ZONE']
interval = config_timinterval['MY_EP_INTERVAL']

UPDATE_CHECK_STATUS_QUERY = f""" UPDATE {tgt_schema}.{tgt_table} AS pcsd
SET check_document = jsonb_set(
    jsonb_set(
        pcsd.check_document,
        ARRAY['checkAttribute', 'checkStatusCode'],
        to_jsonb(pcs.check_status_code),
        true
    ),
    ARRAY['checkAttribute', 'checkStatusDesc'],
    to_jsonb(pcs.check_status_desc),
    true
)
FROM {tgt_schema}.{pwe_check_summary_tab} AS pcs
WHERE pcsd.pwe_check_id = pcs.pwe_check_id
  and pcs.tax_year = EXTRACT(YEAR FROM CURRENT_DATE)
  AND pcs.primary_src_system = 'EP'
  AND pcsd.document_id = 2
  AND pcsd.check_document->'checkAttribute'->>'checkStatusDesc' = 'Outstanding'
  AND pcsd.check_document->'checkAttribute'->>'checkStatusCode' <> pcs.check_status_code
  ;
  """
# print(UPDATE_CHECK_STATUS_QUERY)

