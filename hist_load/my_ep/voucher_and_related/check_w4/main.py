#python 3.9
# -*-coding:utf-8 -*-
'''
@Author  :  Manisha Gadugi
@Time    :   2025/07/30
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
from src.hist_load.my_ep.voucher_and_related.check_w4 import lookup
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
    return Path(__file__).parent.parent.parent.parent.parent.parent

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

batch_size = config['INTERNAL_BATCH']


def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent.parent

with open(f'{get_project_root_path()}/config_utils.yaml') as fp:
    config_utils = yaml.safe_load(fp)

tax_year = config_utils.get("tax_year")
client_no = config_utils.get("client_no")
emp_id = config_utils.get("employee_id")
check_no = config_utils.get("check_no")
voucher_id = config_utils.get("voucher_id")
invoice_no = config_utils.get("invoice_no")

payroll_flag_usa = config_utils.get("payroll_flag_usa")

# Start building query
conditions = []

# Add conditions dynamically

if tax_year:
    tax_years = tuple(tax_year)
    tax_year_values = ', '.join(f"'{v.strip()}'" for v in tax_years)
    conditions.append(f"v.tax_year IN ({tax_year_values})")

if emp_id:
    emp_ids = tuple(emp_id)
    emp_id_values = ', '.join(f"'{v.strip()}'" for v in emp_ids)
    conditions.append(f"e.isam_employee_id IN ({emp_id_values})")

if check_no:
    check_nos = tuple(check_no)
    check_values = ', '.join(f"'{v.strip()}'" for v in check_nos)
    conditions.append(f"v.check_number IN ({check_values})")

if voucher_id:
    voucher_ids = tuple(voucher_id)
    voucher_values = ', '.join(f"'{v.strip()}'" for v in voucher_ids)
    conditions.append(f"v.voucher_transaction_no IN ({voucher_values})")

if invoice_no:
    invoice_nos = tuple(invoice_no)
    invoice_values = ', '.join(f"'{v.strip()}'" for v in invoice_nos)
    conditions.append(f"v.internal_invoice_number IN ({invoice_values})")

def process_data(select_query, src_conn, tgt_conn):
    rows_updated = 0
    # print("select_query:",select_query)
    for df in pd.read_sql(text(select_query), src_conn, chunksize=internal_batch_size):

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
        print(f'Upsert data successfull - {tgt_table} - {rows_updated}')
        fl.logger.info(f'rows updated in {tgt_table}  - {rows_updated}')

        src_conn.dispose()
    return


def main():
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
        select_query = lookup.SELECT_QUERY

        # Assemble final query
        if conditions:
            all_conditions =  " and " + " and ".join(conditions)
            select_query_conditions = select_query.replace('placeholder', ' ' + all_conditions + ' ')
            process_data(select_query_conditions,src_conn, tgt_conn)
        else:
            select_query = select_query.replace('placeholder', ' ')
            process_data(select_query,src_conn, tgt_conn)

        tgt_conn.close()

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
    main()
