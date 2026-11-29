# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from dash import Input, Output, callback

from functions.functions_studio_ui import func_studio_ui_draft_state
from layouts.layouts_studio_stage import layout_studio_stage_body

# ----------------------------------------------------------------------------------------------------------------------
#%% Callbacks Definitions


@callback(Output("studio-stage-body", "children"), Input("studio-stage-route", "data"),
          Input("ui-store-studio-draft", "data"))
def callback_studio_stage_load(route, state):
    draft, message = func_studio_ui_draft_state(route["draft_id"], state)
    return layout_studio_stage_body(draft, route["stage"], message)
