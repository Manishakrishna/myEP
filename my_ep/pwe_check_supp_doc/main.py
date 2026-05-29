#python 3.9
# -*-coding:utf-8 -*-
'''
@Author  :  Manisha Gadugi
@Time    :   2025/04/01
@Version :   5.0
@DataDictionary :  v0.24
@Contact :   mgadugi@ep.com
'''

import logging
import yaml
import datetime as dt
import pandas as pd
import json

from pathlib import Path
from sqlalchemy import text
from src.my_ep.pwe_check_supp_doc import lookup
from src.common.exception_logging import table_log as exc_log
from src.common.exception_logging import file_log as fl
from src.common.utility.connections import initiate_paydatapond_psycopg2_conn, initiate_dl_conn
from src.common.utility.util import (df_to_list_of_dict, replace_str_NaN_pd_df,invoke_process,
                                    form_tgt_upsert_query, execute_upload)

pd.set_option('display.max_columns', None)

"""
Initialises the variables.
Config parameters are stored in config.yaml.
Columns in the target table is defined in lookup.
"""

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

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent

with open(f'{get_project_root_path()}/config.yaml') as fp:
    config = yaml.safe_load(fp)


tgt_schema = config['TGT_SCHEMA']
tgt_table = config['TGT_TABLE']


internal_batch_size = config['INTERNAL_BATCH']
pk_col = config['PK']

select_query = lookup.SELECT_QUERY_USA


def main():
    src_conn = None
    tgt_conn = None
    rows_updated = 0

    try:
        src_conn = initiate_dl_conn(host=ro_host,
                                    port=ro_port,
                                    username=ro_username,
                                    password=ro_password,
                                    database=ro_database,
                                    stream_flag='Y')
        tgt_conn = initiate_paydatapond_psycopg2_conn()

        select_query_usa = lookup.SELECT_QUERY_USA

        for df in pd.read_sql(text(select_query_usa), src_conn, chunksize=internal_batch_size):

            if df.empty:
                return

            df = replace_str_NaN_pd_df(df)

            list_to_update = df.to_dict(orient='records')

            tgt_col_list = [key for key in list_to_update[0].keys()]

            upsert_query = f"""INSERT INTO {tgt_schema}.{tgt_table} as t({",".join([str(col) for col in tgt_col_list])})
                                            VALUES ({",".join(['%(' + col + ')s' for col in tgt_col_list])})
                            ON CONFLICT ({pk_col})
                            DO UPDATE SET 
                            ({",".join([str(col) for col in tgt_col_list])}) =
                            ({','.join(['%(' + col + ')s' for col in tgt_col_list])});"""

            execute_upload(tgt_conn, upsert_query, list_to_update, tgt_table)
            rows_updated += len(df)
            print(f'Upsert usa data successfull - {tgt_table} - {rows_updated}')

        src_conn.dispose()
        tgt_conn.close()

        fl.logger.info(f'USA rows updated in {tgt_table}- {rows_updated}')

    except Exception as e:
        fl.logger.exception(e)
        logging.exception(e)
        error_dict = {'Process_Name': f'Paypond_{tgt_table}',
                      'Error_Description': e,
                      'change_ts': dt.datetime.utcnow()}
        exc_log.update_error_log(error_dict)

    finally:
        if src_conn is not None:
            src_conn.dispose()
        if tgt_conn is not None and tgt_conn.closed == 0:
            tgt_conn.close()

if __name__ == '__main__':
    grep_command = 'ps -ef |egrep my_ep'
    process_command = 'src.my_ep.pwe_check_supp_doc.main'

    invoke_process(grep_command, process_command, main)
