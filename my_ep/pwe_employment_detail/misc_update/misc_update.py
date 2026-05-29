# python 3.9
# -*-coding:utf-8 -*-
'''
@Author  :  Manisha Gadugi
@Time    :   2025/01/17
@Version :   5.0
@DataDictionary :  v0.24
@Contact :   mgadugi@ep.com
'''

import logging
import datetime as dt
import pandas as pd
import yaml

from pathlib import Path
from sqlalchemy import text
from src.my_ep.pwe_employment_detail.misc_update import lookup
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
    return Path(__file__).parent.parent


with open(f'{get_project_root_path()}/config.yaml') as fp:
    config = yaml.safe_load(fp)


tgt_schema = config['TGT_SCHEMA']
tgt_table = config['TGT_TABLE']

internal_batch_size = config['INTERNAL_BATCH']

pk_col = config['PK']

update_pwe_demographic_key = lookup.PWE_DEMOGRAPHIC_KEY_UPDATE


def misc_update(query, tgt_conn):
    with tgt_conn.cursor() as tgt_cur:
        print("query in misc_update function to update foreign key")
        tgt_cur.execute(query)
    tgt_conn.commit()
    return tgt_cur.rowcount


def main():
    """ update the tgt table as a batch process
    for the missing fields"""

    try:

        tgt_conn = initiate_paydatapond_psycopg2_conn()

        print('Updating misc data from lookup tables...')

        print('updating pwe_demographic_key')
        update_count1 = misc_update(update_pwe_demographic_key, tgt_conn)
        fl.logger.info(f'Misc updated table succesfully with pwe_demographic_key query - {tgt_table} - {update_count1}')

        tgt_conn.close()

    except Exception as e:
        fl.logger.exception(e)
        logging.exception(e)
        error_dict = {'Process_Name': f'Stg_Tgt_misc_{tgt_table}',
                      'Error_Description': e,
                      'change_ts': dt.datetime.utcnow()}
        exc_log.update_error_log(error_dict)


if __name__ == '__main__':
    grep_command = 'ps -ef |egrep my_ep'
    process_command = 'src.my_ep.pwe_employment_detail.misc_update.misc_update'

    invoke_process(grep_command, process_command, main)
