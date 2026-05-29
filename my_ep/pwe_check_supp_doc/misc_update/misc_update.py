import logging
import datetime as dt
import pandas as pd
import yaml

from pathlib import Path
from sqlalchemy import text
from src.my_ep.pwe_check_supp_doc.misc_update import lookup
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

select_query = lookup.SELECT_CHECK_SUPP_DOC
update_query = lookup.UPDATE_QUERY


def process_data(select_query,update_query, src_conn, tgt_conn):
    try:
        # Step 1: Read data from source database
        df = pd.read_sql(text(select_query), src_conn)
        # print(df.head(2))
        if df.empty:
            return
        df.dropna(inplace= True)

        # Step 2: Prepare the parameterized update query in lookup file
        # Step 3: Convert DataFrame to list of dictionaries for executemany
        params = df.to_dict(orient='records')
        print("selected datalake data from select_query")

        # Step 4: Execute batch update

        with tgt_conn:
             with tgt_conn.cursor() as tgt_cur:
                 for param in params:
                     try:
                         tgt_cur.execute(update_query, (
                            param['inv_source'],
                            param['jc_trans_num'],
                            param['ep_code'],
                            param['last4_ssn'],
                            param['pwe_check_id']))
                         # print("updated successfully")
                     except Exception as e:
                         # print("Exception occured:",e)
                         fl.logger.exception(e)
                         logging.exception(e)
                         error_dict = {'Process_Name': f'Paypond_misc_{tgt_table}',
                                       'Error_Description': e,
                                       'change_ts': dt.datetime.utcnow()}
                         exc_log.update_error_log(error_dict)
        return tgt_cur.rowcount

    except Exception as e:
        fl.logger.exception(e)
        logging.exception(e)
        error_dict = {'Process_Name': f'Paypond_misc_{tgt_table}',
                      'Error_Description': e,
                      'change_ts': dt.datetime.utcnow()}
        exc_log.update_error_log(error_dict)


def main():

    src_conn = None
    tgt_conn = None
    update_count = 0
    try:

        """ read sql alchemy connection-  pass stream = 'Y' """
        src_conn = initiate_dl_conn(host=ro_host,
                                    port=ro_port,
                                    username=ro_username,
                                    password=ro_password,
                                    database=ro_database,
                                    stream_flag='Y')
        tgt_conn = initiate_paydatapond_psycopg2_conn()

        print('Updating misc data from lookup tables...')

        update_count = process_data(select_query,update_query, src_conn, tgt_conn)

        fl.logger.info(f'Misc data updated successfully - {tgt_table} - {update_count}')
        print(f'Misc data updated successfully - {tgt_table} - {update_count}')

        tgt_conn.close()
        src_conn.dispose()

    except Exception as e:
        fl.logger.exception(e)
        logging.exception(e)
        error_dict = {'Process_Name': f'Paydatapond_misc_{tgt_table}',
                      'Error_Description': e,
                      'change_ts': dt.datetime.utcnow()}
        exc_log.update_error_log(error_dict)


    finally:
        if src_conn is not None:
            src_conn.dispose()
        if tgt_conn is not None and tgt_conn.closed == 0:
            tgt_conn.closed()


if __name__ == '__main__':
    grep_command = 'ps -ef |egrep my_ep'
    process_command = 'src.my_ep.pwe_check_supp_doc.misc_update.misc_update'

    invoke_process(grep_command, process_command, main)

