
import logging
import yaml
import datetime as dt
import pandas as pd
from pathlib import Path
from sqlalchemy import text
from src.common.exception_logging import table_log as exc_log
from src.common.exception_logging import file_log as fl
from src.common.utility.connections import initiate_paydatapond_psycopg2_conn, initiate_dl_conn
from src.common.utility.util import (invoke_process, execute_upload)
from src.myEP_Recon.Amount_recon.lookup import (
    ep_analytics_USA_query,
    ep_analytics_canada_query,
    pwe_check_summary_USA_query,
    pwe_check_summary_CN_query
)

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent.parent.parent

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


def compare_amounts(source_df, target_df, region):
    comparison = []

    # Explicit empty check
    if source_df.empty or target_df.empty:
        print(f"No data for {region} comparison. Source empty: {source_df.empty}, Target empty: {target_df.empty}")
        return pd.DataFrame()

    process_date = source_df['process_date'].iloc[0] if not source_df.empty else target_df['process_date'].iloc[0]

    try:
        for col in source_df.columns:
            # Iterates over source columns ending with _source.
            if col.endswith('_source'):
                # Maps to target columns by replacing _source with _target.
                target_col = col.replace('_source', '_target')
                # print(f"Checking column: {col} -> target: {target_col}")

                if target_col in target_df.columns:
                    src_sum = source_df[col].sum()
                    tgt_sum = target_df[target_col].sum()

                    # Collapse Series to scalar if needed, converts to scalar
                    if isinstance(src_sum, pd.Series):
                        src_sum = src_sum.sum()
                    if isinstance(tgt_sum, pd.Series):
                        tgt_sum = tgt_sum.sum()

                    # scalar conversion for sums to avoid Series ambiguity
                    src_sum = float(src_sum) if not pd.isna(src_sum) else 0.0
                    tgt_sum = float(tgt_sum) if not pd.isna(tgt_sum) else 0.0

                    status = 'MATCH' if src_sum == tgt_sum else 'MISMATCH'
                    if status == 'MISMATCH':
                        print(f"MISMATCH in {region} for column {col}: source={src_sum}, target={tgt_sum}")

                    comparison.append({
                        'process_date': process_date,
                        'region': region,
                        'column_name': col.replace('_source', ''),
                        'amount_source': src_sum,
                        'amount_target': tgt_sum,
                        'status': status
                    })
                # print("Appended comparison row:", comparison[-1])

    except Exception as e:
        fl.logger.exception(e)
        logging.exception(e)
        error_dict = {'Process_Name': f'Paydatapond_{tgt_table}',
                      'Error_Description': e,
                      'change_ts': dt.datetime.utcnow()}
        exc_log.update_error_log(error_dict)

    appended_data = pd.DataFrame(comparison)
    # print("appended_data:", appended_data)
    return appended_data

def main():
    src_conn = None
    tgt_conn = None
    list_to_update = None
    usa_comparison = pd.DataFrame()
    canada_comparison = pd.DataFrame()
    final_comparison = pd.DataFrame()

    try:
        process_date = dt.date.today() - dt.timedelta(1)
        print(f"Starting my_ep amounts reconciliation for date: {process_date}")

        src_conn = initiate_dl_conn(host=ro_host, port=ro_port, username=ro_username, password=ro_password,
                                    database=ro_database, stream_flag='Y')
        write_conn = initiate_dl_conn(host=host, port=port, username=username, password=password,
                                      database=database, stream_flag=None)
        tgt_conn = initiate_paydatapond_psycopg2_conn()

        usa_source_df = pd.read_sql(text(ep_analytics_USA_query), src_conn)
        usa_target_df = pd.read_sql(pwe_check_summary_USA_query, tgt_conn)
        canada_source_df = pd.read_sql(text(ep_analytics_canada_query), src_conn)
        canada_target_df = pd.read_sql(pwe_check_summary_CN_query, tgt_conn)

        print(f"USA source rows: {len(usa_source_df)}, USA target rows: {len(usa_target_df)}")
        print(f"Canada source rows: {len(canada_source_df)}, Canada target rows: {len(canada_target_df)}")

        try:
            usa_comparison = compare_amounts(usa_source_df, usa_target_df, 'USA')
        except Exception as e:
            print(f"Error during usa_comparison: {e}")

        try:
            canada_comparison = compare_amounts(canada_source_df, canada_target_df, 'Canada')
        except Exception as e:
            print(f"Error during canada_comparison: {e}")

        print("Before final comparison")
        if usa_comparison.empty and canada_comparison.empty:
            print("Both comparisons empty. Skipping final comparison.")
            return

        # Concatenates USA and Canada comparison DataFrames
        final_comparison = pd.concat([usa_comparison, canada_comparison], ignore_index=True)
        print(f"Final comparison rows: {len(final_comparison)}")
        print(final_comparison)

        if not final_comparison.empty:
            # Converts NumPy scalars to Python scalars using .applymap()
            final_comparison = final_comparison.applymap(lambda x: x.item() if hasattr(x, 'item') else x)
            list_to_update = final_comparison.to_dict(orient='records')
            tgt_col_list = list(final_comparison.columns)

            upsert_query = f"""
            INSERT INTO {tgt_schema}.{tgt_table} AS t({','.join(tgt_col_list)})
            VALUES ({','.join(['%(' + col + ')s' for col in tgt_col_list])})
            ON CONFLICT ({pk_col}) DO UPDATE SET
            ({','.join(tgt_col_list)}) = ({','.join(['%(' + col + ')s' for col in tgt_col_list])});
            """

            execute_upload(write_conn, upsert_query, list_to_update, tgt_table)
            print("Reconciliation completed and data upserted.")
        else:
            print("No comparison data to upsert.")


    except Exception as e:
        fl.logger.exception(e)
        logging.exception(e)
        error_dict = {'Process_Name': f'ep_analytics_{tgt_table}',
                      'Error_Description': e,
                      'change_ts': dt.datetime.utcnow()}
        exc_log.update_error_log(error_dict)

    finally:
        if src_conn is not None:
            src_conn.dispose()
        if tgt_conn is not None and tgt_conn.closed == 0:
            tgt_conn.close()

if __name__ == '__main__':
    grep_command = 'ps -ef | egrep my_ep_amounts_recon'
    process_command = 'src.myEP_Recon.Amount_recon.main'
    invoke_process(grep_command, process_command, main)