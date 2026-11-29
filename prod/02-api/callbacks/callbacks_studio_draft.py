# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from dash import Input, Output, State, callback, no_update

from functions.functions_studio_ui import func_studio_ui_draft_state, func_studio_ui_locate_draft
from layouts.layouts_studio_draft import layout_studio_draft_body
from functions.functions_api_client import ApiClientError
from functions.functions_studio_ui_data import func_studio_ui_data_action

# ----------------------------------------------------------------------------------------------------------------------
#%% Callbacks Definitions


@callback(Output("ui-store-studio-draft", "data"), Input("ui-location", "pathname"), Input("ui-store-user-name", "data"))
def callback_studio_draft_locate(pathname, run_by):
    return func_studio_ui_locate_draft(pathname, run_by)


@callback(Output("studio-draft-body", "children"), Input("studio-draft-route", "data"),
          Input("ui-store-studio-draft", "data"))
def callback_studio_draft_load(draft_id, state):
    return layout_studio_draft_body(*func_studio_ui_draft_state(draft_id, state))


@callback(Output("studio-draft-nav", "href"), Output("studio-draft-archive-status", "children"),
          Input("studio-draft-archive", "n_clicks"), State("ui-store-user-name", "data"),
          State("ui-store-studio-draft", "data"), prevent_initial_call=True)
def callback_studio_draft_archive(clicks, run_by, state):
    if not clicks:
        return no_update, no_update
    try:
        func_studio_ui_data_action("archive", run_by, state["draft"])
    except (ApiClientError, ValueError) as exc:
        return no_update, str(exc)
    return "/studio", ""
