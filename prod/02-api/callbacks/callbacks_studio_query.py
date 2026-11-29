# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from dash import Input, Output, State, callback, ctx, no_update

from functions.functions_studio_ui import func_studio_ui_draft_state
from functions.functions_studio_ui_query import func_studio_ui_query_actions, func_studio_ui_query_context, func_studio_ui_query_submit
from layouts.layouts_studio_query import layout_studio_query_body, layout_studio_query_publication, layout_studio_query_result, query_buttons

# ----------------------------------------------------------------------------------------------------------------------
#%% Callbacks


@callback(Output("studio-query-body", "children"), Input("studio-query-route", "data"),
          Input("ui-store-studio-draft", "data"), Input("ui-store-user-name", "data"))
def callback_studio_query_load(draft_id, state, run_by):
    draft, message = func_studio_ui_draft_state(draft_id, state)
    context, error = func_studio_ui_query_context(run_by, draft)
    return layout_studio_query_body(draft, context, message or error)


@callback(Output("studio-query-tables", "options"), Output("studio-query-tables", "value"),
          Output("studio-query-catalogue-note", "children"), Input("studio-query-source", "value"),
          State("studio-query-tables", "value"), State("studio-query-context", "data"))
def callback_studio_query_tables(source, selected, context):
    choices = context["catalogue"].get(source, [])
    return choices, [table for table in selected or [] if table in choices], (
        "No tables are configured for this source." if not choices else ""
    )


@callback(Output("studio-query-context", "data"), Output("studio-query-editor", "value"),
          Output("studio-query-note", "children"), Output("studio-query-nav", "href"),
          *[Input(f"studio-query-{key}", "n_clicks") for key, _ in query_buttons],
          State("ui-store-user-name", "data"), State("studio-query-context", "data"),
          State("studio-query-source", "value"), State("studio-query-filename", "value"), State("studio-query-tables", "value"),
          State("studio-query-brief", "value"), State("studio-query-grain", "value"), State("studio-query-editor", "value"),
          prevent_initial_call=True)
def callback_studio_query_action(*values):
    if not ctx.triggered[0]["value"]:
        return (no_update,) * 4
    action = ctx.triggered_id.removeprefix("studio-query-")
    state, sql, note, href = func_studio_ui_query_submit(action, *values[len(query_buttons):])
    return state or no_update, sql or no_update, note, href or no_update


@callback(Output("studio-query-use", "disabled"), Output("studio-query-pr", "disabled"), Output("studio-query-merge", "disabled"),
          Output("studio-query-result", "children"), Output("studio-query-publication", "children"),
          Input("studio-query-context", "data"), Input("studio-query-source", "value"), Input("studio-query-filename", "value"),
          Input("studio-query-tables", "value"), Input("studio-query-editor", "value"))
def callback_studio_query_state(context, source, filename, tables, sql):
    disabled = func_studio_ui_query_actions(context, source, filename, tables, sql)
    return *disabled, layout_studio_query_result(context["result"]), layout_studio_query_publication(context)
