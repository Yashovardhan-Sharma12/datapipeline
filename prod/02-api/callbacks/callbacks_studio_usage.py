# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from dash import Input, Output, callback, html

from functions.functions_api_client import ApiClientError
from functions.functions_studio_client import func_studio_client_usage
from layouts.layouts_studio_usage import layout_studio_usage_table

# ----------------------------------------------------------------------------------------------------------------------
#%% Callbacks


@callback(Output("studio-usage-body", "children"), Input("ui-store-user-name", "data"), Input("studio-usage-days", "value"))
def callback_studio_usage(run_by, days):
    if not run_by:
        return html.P("Enter Your name in the Refresh Desk header.")
    try:
        return layout_studio_usage_table(func_studio_client_usage(run_by, days)["recipes"])
    except ApiClientError as exc:
        return html.P(str(exc))
