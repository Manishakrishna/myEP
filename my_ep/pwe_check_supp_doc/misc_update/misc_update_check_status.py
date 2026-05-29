import logging
import datetime as dt
import pandas as pd
import yaml

from pathlib import Path
from sqlalchemy import text
from src.my_ep.pwe_check_supp_doc.misc_update import lookup_check_status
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

update_query = lookup_check_status.UPDATE_CHECK_STATUS_QUERY


def misc_update(query, tgt_conn):
    with tgt_conn.cursor() as tgt_cur:
        print(f"query in misc_update function to update {tgt_table} data")
        tgt_cur.execute(query)
    tgt_conn.commit()
    return tgt_cur.rowcount


def main():
    """ update the tgt table as a batch process
    for the missing fields"""

    try:

        tgt_conn = initiate_paydatapond_psycopg2_conn()

        print('Updating misc data from lookup tables...')
        start = dt.datetime.now()

        print('updating check_status data from pwe_check_summary table')
        update_count = misc_update(update_query, tgt_conn)
        print(f'Misc updated table succesfully with pwe_check_summary query - {tgt_table} - {update_count}  in {(dt.datetime.now() - start)} seconds ')
        fl.logger.info(f'Misc updated table succesfully with pwe_check_summary query - {tgt_table} - {update_count}  in {(dt.datetime.now() - start)} seconds ')

        tgt_conn.close()

    except Exception as e:
        fl.logger.exception(e)
        logging.exception(e)
        error_dict = {'Process_Name': f'paydatapond_misc_{tgt_table}',
                      'Error_Description': e,
                      'change_ts': dt.datetime.utcnow()}
        exc_log.update_error_log(error_dict)

if __name__ == '__main__':
    grep_command = 'ps -ef |egrep my_ep'
    process_command = 'src.my_ep.pwe_check_supp_doc.misc_update.misc_update'

    invoke_process(grep_command, process_command, main)

