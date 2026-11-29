# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from dash import Input, Output, State, callback, ctx, no_update

from functions.functions_studio_ui import func_studio_ui_draft_state
from functions.functions_studio_ui_data import (
    func_studio_ui_data_add_calculated, func_studio_ui_data_ai, func_studio_ui_data_save_definition, func_studio_ui_data_undo,
)
from layouts.layouts_studio_definition import layout_studio_definition_body

# ----------------------------------------------------------------------------------------------------------------------
#%% Callbacks Definitions


@callback(Output("studio-definition-body", "children"), Input("studio-definition-route", "data"),
          Input("ui-store-studio-draft", "data"))
def callback_studio_definition_load(draft_id, state):
    return layout_studio_definition_body(*func_studio_ui_draft_state(draft_id, state))


@callback(Output("studio-definition-rows", "data"), Output("studio-definition-ai", "data"),
          Output("studio-definition-suggestions-status", "children"), Output("studio-definition-rows", "style_data_conditional"),
          Input("studio-definition-add", "n_clicks"), Input("studio-definition-suggest", "n_clicks"),
          Input("studio-definition-undo", "n_clicks"), State("studio-definition-rows", "data"),
          State("studio-definition-rows", "selected_rows"), State("studio-definition-ai", "data"),
          State("ui-store-user-name", "data"), State("ui-store-studio-draft", "data"), prevent_initial_call=True,
          running=[(Output("studio-definition-suggest", "disabled"), True, False)])
def callback_studio_definition_edit(add, suggest, undo, rows, selected, info, run_by, state):
    info = info or {}
    event = ctx.triggered_id
    if event == "studio-definition-add" and add:
        rows, message = func_studio_ui_data_add_calculated(rows), "Calculated column added."
    elif event == "studio-definition-suggest" and suggest:
        rows, info, message = func_studio_ui_data_ai(run_by, state["draft"], rows)
    elif event == "studio-definition-undo" and undo:
        rows, info, message = func_studio_ui_data_undo(rows, info, selected)
    else:
        return no_update, no_update, no_update, no_update
    styles = [{"if": {"row_index": index}, "backgroundColor": "#f1edff", "color": "#463391"}
              for index, row in enumerate(rows) if row["column_name"] in info.get("suggested", [])]
    return rows, info, message, styles


@callback(Output("studio-definition-nav", "href"), Output("studio-definition-status", "children"),
          Input("studio-definition-save", "n_clicks"), State("ui-store-user-name", "data"),
          State("ui-store-studio-draft", "data"), State("studio-definition-data-id", "value"),
          State("studio-definition-rows", "data"), prevent_initial_call=True,
          running=[(Output("studio-definition-save", "disabled"), True, False)])
def callback_studio_definition_save(clicks, run_by, state, data_id, rows):
    if not clicks:
        return no_update, no_update
    href, message = func_studio_ui_data_save_definition(run_by, state["draft"], data_id, rows)
    return href or no_update, message
