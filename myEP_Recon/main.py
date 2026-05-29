import logging
import yaml
import datetime as dt
import pandas as pd
import sys
from pathlib import Path
from sqlalchemy import text
from src.common.exception_logging import table_log as exc_log
from src.common.exception_logging import file_log as fl
from src.common.utility.connections import initiate_paydatapond_psycopg2_conn, initiate_dl_conn
from src.common.utility.util import invoke_process, execute_upload

# Import queries from lookup file
from src.myEP_Recon.lookup import (
    ep_us_voucher_query, ep_us_deduction_query, ep_us_tax_breakdown_query,
    ep_us_paydetail_query, ep_us_benefit_query, ep_us_client_query, ep_us_employee_query,ep_us_employment_query,
    ep_cn_benefit_query, ep_cn_client_query, ep_cn_employee_query, ep_cn_voucher_query,
    ep_cn_deduction_query, ep_cn_paydetail_query, ep_cn_tax_breakdown_query, ep_cn_check_image_query,
    pwe_check_summary_query, pwe_chek_image_query, pwe_check_supp_doc_query, pwe_deduction_query,pwe_employment_detail,
    pwe_tax_breakdown_query, pwe_pay_detail_query, pwe_benefit_query, smarthub_src, smarthub_query,smarthub_on_hold_query,
    payroll_client_query, pwe_demographic_query, pwe_cn_check_summary_query,
    pwe_cn_benefit_query, pwe_cn_deduction_query, payroll_cn_client_query, pwe_cn_demographic_query,
    pwe_cn_chek_image_query, pwe_cn_pay_detail_query, pwe_cn_tax_breakdown_query, pwe_cn_check_supp_doc_query
)

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent.parent

with open(f'{get_project_root_path()}/config/config.yaml') as file_path:
    config = yaml.safe_load(file_path)

# postgres read only connections config
ro_database=config['RO_DL_DATABASE']
ro_username=config['RO_USERNAME']
ro_password= config['RO_PASSWORD']
ro_host= config['RO_HOST']
ro_port= config['RO_PORT']

# postgres connections config for write
database=config['DL_DATABASE']
username=config['USERNAME']
password= config['PASSWORD']
host= config['HOST']
port= config['PORT']

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent

with open(f'{get_project_root_path()}/config.yaml') as fp:
    config = yaml.safe_load(fp)


tgt_schema = config['RECON_SCHEMA']
tgt_table = config['TGT_TABLE']


pk_col = config['PK']

# Define reconciliation pairs grouped by region
us_pairs = [
    {'name': 'US_Voucher vs PWE_Check_Summary', 'source_query': ep_us_voucher_query, 'target_query': pwe_check_summary_query, 'src_key': 'pwe_check_id', 'tgt_key': 'pwe_check_id'},
    {'name': 'US_Voucher vs PWE_Check_Image', 'source_query': ep_us_voucher_query, 'target_query': pwe_chek_image_query, 'src_key': 'pwe_check_id', 'tgt_key': 'pwe_check_id'},
    {'name': 'US_Benefit vs PWE_Benefit', 'source_query': ep_us_benefit_query, 'target_query': pwe_benefit_query, 'src_key': 'pwe_check_id', 'tgt_key': 'pwe_check_id'},
    {'name': 'US_Deduction vs PWE_Deduction', 'source_query': ep_us_deduction_query, 'target_query': pwe_deduction_query, 'src_key': 'pwe_check_id', 'tgt_key': 'pwe_check_id'},
    {'name': 'US_Paydetail vs PWE_Paydetail', 'source_query': ep_us_paydetail_query, 'target_query': pwe_pay_detail_query, 'src_key': 'pwe_check_id', 'tgt_key': 'pwe_check_id'},
    {'name': 'US_Tax vs PWE_Tax_breakdown', 'source_query': ep_us_tax_breakdown_query, 'target_query': pwe_tax_breakdown_query, 'src_key': 'pwe_check_id', 'tgt_key': 'pwe_check_id'},
    {'name': 'US_Client vs Payroll_client', 'source_query': ep_us_client_query, 'target_query': payroll_client_query, 'src_key': 'client_id', 'tgt_key': 'payroll_client_id'},
    {'name': 'US_Employee vs PWE_Demographic', 'source_query': ep_us_employee_query, 'target_query': pwe_demographic_query, 'src_key': 'pwe_employee_id', 'tgt_key': 'pwe_employee_id'},
    {'name': 'US_Employment vs PWE_Employment_detail', 'source_query': ep_us_employment_query, 'target_query': pwe_employment_detail, 'src_key': 'employment_id', 'tgt_key': 'employment_id'},
    {'name': 'US_Voucher vs PWE_Chek_Supp_Doc','source_query': ep_us_voucher_query,'target_query': pwe_check_supp_doc_query, 'src_key': 'pwe_check_id', 'tgt_key': 'pwe_check_id'},
    {'name': 'SmartHub_SRC vs SMARTHUB_TGT','source_query': smarthub_src,'target_query': smarthub_query,'src_key': 'pwe_check_id', 'tgt_key': 'pwe_check_id','source_conn': 'tgt' }, # <-- Adding this flag to pass tgt_conn as source}
    {'name': 'SmartHub_ON_HOLD_EXCEPTION_CHECK', 'source_query': "SELECT 'NO_ON_HOLD_EXPECTED' AS pwe_check_id WHERE 1 = 0",'target_query': smarthub_on_hold_query, 'src_key': 'pwe_check_id', 'tgt_key': 'pwe_check_id', 'source_conn': 'tgt'}
]

cn_pairs = [
    {'name': 'CN_Voucher vs PWE_Check_Summary', 'source_query': ep_cn_voucher_query, 'target_query': pwe_cn_check_summary_query, 'src_key': 'pwe_check_id', 'tgt_key': 'pwe_check_id'},
    {'name': 'CN_Voucher vs PWE_Check_Image', 'source_query': ep_cn_check_image_query, 'target_query': pwe_cn_chek_image_query, 'src_key': 'pwe_check_id', 'tgt_key': 'pwe_check_id'},
    {'name': 'CN_Benefit vs PWE_Benefit', 'source_query': ep_cn_benefit_query, 'target_query': pwe_cn_benefit_query, 'src_key': 'pwe_check_id', 'tgt_key': 'pwe_check_id'},
    {'name': 'CN_Deduction vs PWE_Deduction', 'source_query': ep_cn_deduction_query, 'target_query': pwe_cn_deduction_query, 'src_key': 'pwe_check_id', 'tgt_key': 'pwe_check_id'},
    {'name': 'CN_Paydetail vs PWE_Paydetail', 'source_query': ep_cn_paydetail_query, 'target_query': pwe_cn_pay_detail_query, 'src_key': 'pwe_check_id', 'tgt_key': 'pwe_check_id'},
    {'name': 'CN_Tax vs PWE_Tax_breakdown', 'source_query': ep_cn_tax_breakdown_query, 'target_query': pwe_cn_tax_breakdown_query, 'src_key': 'pwe_check_id', 'tgt_key': 'pwe_check_id'},
    {'name': 'CN_Client vs Payroll_Client', 'source_query': ep_cn_client_query, 'target_query': payroll_cn_client_query, 'src_key': 'client_id', 'tgt_key': 'payroll_client_id'},
    {'name': 'CN_Employee vs PWE_Demographic', 'source_query': ep_cn_employee_query, 'target_query': pwe_cn_demographic_query, 'src_key': 'employee_id', 'tgt_key': 'pwe_employee_id'}
]


def print_mismatch_keys(pair_name: str, missing_df: pd.DataFrame, src_key: str, limit: int = 99) -> None:
    """
    Print up to `limit` missing key values from the source DataFrame for any mismatch.

    Parameters
    -----------------
    pair_name : str
        Name of the reconciliation pair (e.g., 'US_Voucher vs PWE_Check_Summary').
    missing_df : pd.DataFrame
        DataFrame containing rows that are missing in the target.
    src_key : str
        Column name in `missing_df` (source) that represents the key to print.
    limit : int
        Max number of keys to print (default: 99).
    """

    try:
        if src_key not in missing_df.columns:
            print(f"[{pair_name}] WARNING: src_key '{src_key}' not present in missing_df.")
            return

        # Prepare clean, unique keys
        missing_ids = (missing_df[src_key].dropna().astype(str).str.strip()
                       .drop_duplicates().tolist())

        if not missing_ids:
            print(f"[{pair_name}] No missing keys found for '{src_key}'.")
            return

        # Limit to `limit` (defaults to 99)
        to_print = missing_ids[:limit]
        extra = len(missing_ids) - len(to_print)

        print(f"\n[{pair_name}] Missing '{src_key}' keys: {len(missing_ids)} (showing up to {limit})")
        for k in to_print:
            print(k)

        if extra > 0:
            print(f"...and {extra} more not shown (limit={limit}).")

    except Exception as e:
        # Do not break reconciliation if printing fails
        print(f"[{pair_name}] Exception while printing missing keys: {e}")

def main(region):

    src_conn = None
    tgt_conn = None
    recon_results = []

    try:
        process_date = dt.date.today() - dt.timedelta(days=1) #if region.lower() == 'us' else dt.date.today() - dt.timedelta(days=1)
        print(f"Starting reconciliation for region: {region}, process_date: {process_date}")

        src_conn = initiate_dl_conn(host=ro_host, port=ro_port, username=ro_username, password=ro_password, database=ro_database, stream_flag='Y')
        write_conn = initiate_dl_conn(host=host, port=port, username=username, password=password, database=database, stream_flag=None)
        tgt_conn = initiate_paydatapond_psycopg2_conn()

        # Select pairs based on region
        recon_pairs = us_pairs if region.lower() == 'us' else cn_pairs

        for pair in recon_pairs:
            print(f"\nRunning reconciliation: {pair['name']}")
            try:
                source_conn_type = pair.get('source_conn', 'src')
                source_df = pd.read_sql(pair['source_query'], tgt_conn) if source_conn_type == 'tgt' else pd.read_sql(text(pair['source_query']), src_conn)
                source_count = len(source_df)
                src_key = pair.get('src_key', 'pwe_check_id')
                tgt_key = pair.get('tgt_key', 'pwe_check_id')

                source_ids = source_df[src_key].dropna().unique().tolist() if src_key in source_df.columns else []
                conditions = []
                if source_ids:
                    id_values = ', '.join(f"'{v.strip()}'" for v in source_ids)
                    conditions.append(f"{tgt_key} IN ({id_values})")
                if 'CN_' not in pair['name'] and 'pwe_check_id' in tgt_key:
                    conditions.append("pwe_check_id NOT LIKE 'EPCN%'")
                final_conditions = ' AND '.join(conditions) if conditions else '1=1'

                target_query = pair['target_query'].replace('{CONDITIONS_PLACEHOLDER}', final_conditions)
                target_df = pd.read_sql(target_query, tgt_conn)
                print(f"Source rows: {source_count}, Target rows: {len(target_df)}")

                if tgt_key not in target_df.columns:
                    raise KeyError(f"Target missing expected column: {tgt_key}")

                missing = source_df[~source_df[src_key].isin(target_df[tgt_key])] if src_key in source_df.columns else source_df
                missing_count = len(missing)
                status = 'MATCH' if missing_count == 0 else 'MISMATCH'
                print(f"{pair['name']} Status: {status}")

                # Print missing keys (limit = 99) for any mismatch
                try:
                    if missing_count > 0:
                        print_mismatch_keys(pair_name=pair['name'], missing_df=missing, src_key=src_key, limit=99)
                except Exception as e:
                    print(f"Exception occured while printing missing keys: {e}")

                # Log error for mismatch
                if status == 'MISMATCH':
                    preview_ids = (
                        missing[src_key].dropna().astype(str).str.strip().drop_duplicates().tolist()[:5]
                        if missing_count > 0 and src_key in missing.columns else []
                    )
                    fl.logger.error(
                        f"my_ep-recon-status-Fail | pair={pair['name']} | src_count={source_count} | "
                        f"tgt_count={len(target_df)} | missing_count={missing_count} | key={src_key} | sample={preview_ids}"
                    )

                # Compute final target count for reporting
                target_count_final = source_count if status == 'MATCH' else source_count - missing_count

                recon_results.append({
                    'process_date': process_date,
                    'table_name': pair['name'],
                    'source_count': source_count,
                    'target_count': target_count_final,
                    'missing_count': missing_count,
                    'status': status
                })
            except Exception as e:
                print(f"Error during reconciliation: {e}")
                fl.logger.exception(e)
                logging.exception(e)
                error_dict = {'Process_Name': f'{tgt_table}',
                              'Error_Description': e,
                              'change_ts': dt.datetime.utcnow()}
                exc_log.update_error_log(error_dict)

        if recon_results:
            recon_df = pd.DataFrame(recon_results)
            list_to_update = recon_df.to_dict(orient='records')
            tgt_col_list = list(recon_df.columns)

            upsert_query = f"""
                    INSERT INTO {tgt_schema}.{tgt_table} AS t({','.join(tgt_col_list)})
                    VALUES ({','.join(['%(' + col + ')s' for col in tgt_col_list])})
                    ON CONFLICT ({pk_col})
                    DO UPDATE SET ({','.join(tgt_col_list)}) = ({','.join(['%(' + col + ')s' for col in tgt_col_list])});
                    """
            execute_upload(write_conn, upsert_query, list_to_update, tgt_table)

    except Exception as e:
        fl.logger.exception(e)
        logging.exception(e)
        error_dict = {'Process_Name': f'{tgt_table}',
                      'Error_Description': e,
                      'change_ts': dt.datetime.utcnow()}
        exc_log.update_error_log(error_dict)

    finally:
        if src_conn is not None:
            src_conn.dispose()
        if tgt_conn is not None and tgt_conn.closed == 0:
            tgt_conn.close()

if __name__ == '__main__':
    region = sys.argv[1] if len(sys.argv) > 1 else 'us'
    main(region)