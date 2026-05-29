from pathlib import Path
import yaml

def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent


with open(f'{get_project_root_path()}/config.yaml') as fp:
    config = yaml.safe_load(fp)


tgt_schema = config['TGT_SCHEMA']
ep_analytics_schema = config['EP_ANALYTICS_SCHEMA']
ep_canada_schema = config['EP_CANADA_SCHEMA']


ep_analytics_voucher_tab = config['EP_ANALYTICS_VOUCHER_TAB']
PP_payroll_document_tab = config['PP_PAYROLL_DOCUMENT_TAB']
ep_canada_voucher_tab = config['EP_CANADA_VOUCHER_TAB']
ep_canada_voucher_document_tab = config['EP_CANADA_VOUCHER_DOCUMENT_TAB']
tgt_table = config['TGT_TABLE']


def get_project_root_path():
    """Returns the project root path"""
    return Path(__file__).parent.parent.parent.parent


with open(f'{get_project_root_path()}/config/config_timeinterval.yaml') as fp:
    config_timinterval = yaml.safe_load(fp)

time_zone = config_timinterval['TIME_ZONE']
interval = config_timinterval['MY_EP_INTERVAL']

pk_col = config['PK']

paypond_temp_table = config['PAYPOND_TEMP_TABLE']

SELECT_QUERY_USA = f"""
select trim(cast(coalesce(v.tax_year ,2019) as varchar(10)))||trim(coalesce(v.voucher_transaction_no  ,' ')) || (left(v.fid,4))::int ||substring(v.fid,6)  ||trim(cast(v.client_id  as varchar(10)))||
				coalesce(substring(v.payroll_employee_id,6) ,'0000000000')|| trim(coalesce(v.check_number,'00000000'))
	 as pwe_check_id
        , '' as check_image_name --, payroll_document.document_id as check_image_name(populate through misc_update)
        , NULL as check_stub_image_name
        , NULL as image_location
        , NULL as image_type --,payroll_document.document_type as image_type(populate through misc_update)
        ,v.check_number as image_desc
        , timezone('UTC'::text, now()) as change_ts  	
from {ep_analytics_schema}.{ep_analytics_voucher_tab} v
where v.change_ts >= current_timestamp at time zone '{time_zone}' - interval '{interval}'
and v.payroll_source= 'EP USA'
;
"""
# print(SELECT_QUERY_USA)

SELECT_QUERY_CANADA = f"""
select Trim(v.primary_src_system)||trim(cast(coalesce(v.tax_year,2019) as varchar(10)))||trim(coalesce(v.trans_num,' '))||
		 v.prt_co_id ||v.fid_id ||v.client_id||coalesce(v.employee_id  ,'0000000000')|| trim(coalesce(v.check_number ,'00000000')) 
 as pwe_check_id
		, vd.document_name as check_image_name
	    , '' as check_stub_image_name
		, vd.document_location as image_location
		, vd.document_type as image_type
		, vd.document_short_description	as image_desc
        ,  timezone('UTC'::text, now()) as change_ts  	
from {ep_canada_schema}.{ep_canada_voucher_tab} v
join {ep_canada_schema}.{ep_canada_voucher_document_tab} vd
on v.voucher_id  = vd.voucher_id and v.primary_src_system =vd.primary_src_system
where v.change_ts >= current_date --current_timestamp at time zone '{time_zone}' - interval '{interval}'
;
"""

# print(SELECT_QUERY_CANADA)

