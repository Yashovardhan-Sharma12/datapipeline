# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from dash import Input, Output, State, callback, no_update

from functions.functions_studio_ui import func_studio_ui_draft_state
from functions.functions_studio_ui_data import func_studio_ui_data_files, func_studio_ui_data_input
from layouts.layouts_studio_input import layout_studio_input_body

# ----------------------------------------------------------------------------------------------------------------------
#%% Callbacks Definitions


@callback(Output("studio-input-body", "children"), Input("studio-input-route", "data"),
          Input("ui-store-studio-draft", "data"))
def callback_studio_input_load(draft_id, state):
    return layout_studio_input_body(*func_studio_ui_draft_state(draft_id, state))


@callback(Output("studio-input-file", "options"), Output("studio-input-files-status", "children"),
          Output("studio-input-pipeline", "style"), Output("studio-input-upload-panel", "style"),
          Input("studio-input-environment", "value"), Input("studio-input-mode", "value"))
def callback_studio_input_files(env, mode):
    return func_studio_ui_data_files(env, mode)


@callback(Output("studio-input-upload-name", "children"), Input("studio-input-upload", "filename"))
def callback_studio_input_filename(name):
    return name or ""


@callback(Output("studio-input-nav", "href"), Output("studio-input-status", "children"),
          Input("studio-input-use", "n_clicks"), State("ui-store-user-name", "data"), State("ui-store-studio-draft", "data"),
          State("studio-input-mode", "value"), State("studio-input-environment", "value"),
          State("studio-input-file", "value"), State("studio-input-upload", "contents"),
          State("studio-input-upload", "filename"), prevent_initial_call=True,
          running=[(Output("studio-input-use", "disabled"), True, False)])
def callback_studio_input_save(clicks, run_by, state, mode, env, file, upload, uploaded_name):
    if not clicks:
        return no_update, no_update
    href, status = func_studio_ui_data_input(run_by, state["draft"], mode, env, file, upload, uploaded_name)
    return href or no_update, status
