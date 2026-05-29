import logging
import datetime as dt
import pandas as pd
import yaml

from pathlib import Path
from sqlalchemy import text
from src.my_ep.pwe_check_summary.misc_update import lookup_check_status
from src.common.exception_logging import table_log as exc_log
from src.common.exception_logging import file_log as fl
from src.common.utility.connections import initiate_paydatapond_psycopg2_conn, initiate_dl_conn
from src.common.utility.util import (df_to_list_of_dict, replace_str_NaN_pd_df,invoke_process,
                                    form_tgt_upsert_query, execute_upload)

pd.set_option('display.max_columns', None)

"""
Initialises the variables.
Config parameters are stored in config.yaml.
Columns in the target table is defined in lookup.yaml
"""
def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent.parent.parent.parent

with open(f'{get_project_root_path()}/config/config.yaml') as file_path:
    config = yaml.safe_load(file_path)

# postgres read only connections config
ro_database=config['RO_DL_DATABASE']
ro_username=config['RO_USERNAME']
ro_password= config['RO_PASSWORD']
ro_host= config['RO_HOST']
ro_port= config['RO_PORT']

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent


with open(f'{get_project_root_path()}/config.yaml') as fp:
    config = yaml.safe_load(fp)


tgt_schema = config['TGT_SCHEMA']
tgt_table = config['TGT_TABLE']

internal_batch_size = config['INTERNAL_BATCH']

pk_col = config['PK']

select_query = lookup_check_status.SELECT_CHECK_SATUS_UPDATE
update_query = lookup_check_status.UPDATE_QUERY


def process_data(select_query,update_query, src_conn, tgt_conn):
    try:
        current_year = dt.datetime.utcnow().year
        rows_updated = 0

        # Step 1: Read prhbnk data from ep_analytics
        df_prhbnk = pd.read_sql(text(select_query), src_conn)
        if df_prhbnk.empty:
            print("No data retrieved from prhbnk.")
            return

        df_prhbnk.dropna(inplace=True)

        # Step 2: Read current Outstanding records from paydatpond
        target_query = f"""
                SELECT pwe_check_id, check_status_code, check_status_desc
                FROM {tgt_schema}.{tgt_table}
                WHERE tax_year >= EXTRACT(YEAR FROM CURRENT_DATE) - 1
                  AND check_status_desc = 'Outstanding';
            """
        df_target = pd.read_sql(target_query, tgt_conn)
        # print("df_target columns:", df_target.columns.tolist())
        # print("df_prhbnk columns:", df_prhbnk.columns.tolist())

        # Step 3: Merge and filter only changed records
        df_merged = df_target.merge(df_prhbnk, on='pwe_check_id', suffixes=('_old', '_new'))
        df_updates = df_merged[
            (df_merged['check_status_description'] != 'Outstanding') &
            (df_merged['check_status_code'] != df_merged['check_status_codes'])
            ]

        if df_updates.empty:
            print("No updates required.")
            return

        params = df_updates.to_dict(orient='records')
        print(f"Records identified for update: {len(params)}")
        # print(params)

        # Step 4: Execute updates
        with tgt_conn:
            with tgt_conn.cursor() as tgt_cur:
                for param in params:
                    try:
                        tgt_cur.execute(update_query, (
                            param['check_status_codes'],
                            param['check_status_description'],
                            param['pwe_check_id']
                                ))
                        rows_updated += tgt_cur.rowcount
                    except Exception as e:
                        fl.logger.exception(e)
                        logging.exception(e)
                        error_dict = {
                            'Process_Name': f'Paypond_misc_{tgt_table}',
                            'Error_Description': str(e),
                            'change_ts': dt.datetime.utcnow()
                        }
                        exc_log.update_error_log(error_dict)

        return rows_updated

    except Exception as e:
        fl.logger.exception(e)
        logging.exception(e)
        error_dict = {'Process_Name': f'Paypond_misc_{tgt_table}',
                      'Error_Description': e,
                      'change_ts': dt.datetime.utcnow()}
        exc_log.update_error_log(error_dict)

def main():
    """get the pwe_check_ids from payatapond where data is missing ,
        pass the list of ids into datalake tgt for
        joining with look up tables and update the paydatpond
        table with required data in the column only if null.
    """
    src_conn = None
    tgt_conn = None

    try:

        src_conn = initiate_dl_conn(host=ro_host,
                                    port=ro_port,
                                    username=ro_username,
                                    password=ro_password,
                                    database=ro_database,
                                    stream_flag='Y')
        tgt_conn = initiate_paydatapond_psycopg2_conn()
        # print("tgt_conn:",tgt_conn)

        print('Updating misc data from lookup tables...')
        start = dt.datetime.now()

        select_query = lookup_check_status.SELECT_CHECK_SATUS_UPDATE
        update_count = process_data(select_query,update_query, src_conn, tgt_conn)

        fl.logger.info(f'Misc Check_status data updated successfully - {tgt_table} - {update_count}  in {(dt.datetime.now() - start)} seconds')
        print(f'Misc Check_status data updated successfully - {tgt_table} - {update_count}  in {(dt.datetime.now() - start)} seconds ')


        tgt_conn.close()
        src_conn.dispose()


    except Exception as e:
        fl.logger.exception(e)
        logging.exception(e)
        error_dict = {'Process_Name': f'Paypond_{tgt_table}',
                      'Error_Description': e,
                      'change_ts': dt.datetime.utcnow()}
        exc_log.update_error_log(error_dict)


if __name__ == '__main__':
    grep_command = 'ps -ef |egrep my_ep'
    process_command = 'src.my_ep.pwe_check_summary.misc_update.misc_update_check_status'

    invoke_process(grep_command, process_command, main)

