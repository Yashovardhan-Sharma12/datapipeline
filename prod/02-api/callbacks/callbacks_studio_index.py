# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from dash import Input, Output, State, callback, html, no_update

from functions.functions_studio_ui import func_studio_ui_draft_state
from functions.functions_studio_ui_data import (
    func_studio_ui_data_index_sources, func_studio_ui_data_join, func_studio_ui_data_save_index,
)
from layouts.layouts_studio_index import layout_studio_index_body

# ----------------------------------------------------------------------------------------------------------------------
#%% Callbacks Definitions


@callback(Output("studio-index-body", "children"), Input("studio-index-route", "data"),
          Input("ui-store-studio-draft", "data"), State("ui-store-user-name", "data"))
def callback_studio_index_load(draft_id, state, run_by):
    draft, message = func_studio_ui_draft_state(draft_id, state)
    sources, error = ({}, "")
    if draft and draft_id != "repeat-contacts" and draft["stages"].get("definition") == "done":
        sources, error = func_studio_ui_data_index_sources(run_by, draft)
    return layout_studio_index_body(draft, message, sources, error)


@callback(Output("studio-index-merge-keys", "options"), Output("studio-index-merge-keys", "value"),
          Output("studio-index-merge-columns", "options"), Output("studio-index-merge-columns", "value"),
          Output("studio-index-merge-how", "disabled"), Input("studio-index-merge-source", "value"),
          State("studio-index-merge-lookup", "data"), State("studio-index-merge-keys", "value"),
          State("studio-index-merge-columns", "value"))
def callback_studio_index_join(merge_id, lookup, keys, columns):
    return func_studio_ui_data_join(lookup, merge_id, keys, columns)


@callback(Output("studio-index-nav", "href"), Output("studio-index-status", "children"),
          Input("studio-index-save", "n_clicks"), State("ui-store-user-name", "data"),
          State("ui-store-studio-draft", "data"), State("studio-index-merge-source", "value"),
          State("studio-index-merge-keys", "value"), State("studio-index-merge-columns", "value"),
          State("studio-index-merge-how", "value"), State("studio-index-notes", "value"), prevent_initial_call=True,
          running=[(Output("studio-index-save", "disabled"), True, False)])
def callback_studio_index_save(clicks, run_by, state, merge_id, keys, columns, how, notes):
    if not clicks:
        return no_update, no_update
    href, message, details = func_studio_ui_data_save_index(run_by, state["draft"], merge_id, keys, columns, how, notes)
    return href or no_update, [html.P(message), html.Pre("\n".join(details), className="studio-output studio-engine-error")
                                if details else None]
