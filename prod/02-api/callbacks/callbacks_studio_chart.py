# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from dash import Input, Output, State, callback, ctx, no_update

from functions.functions_studio_ui import func_studio_ui_draft_state
from functions.functions_studio_ui_logic import (
    chart_roles, func_studio_ui_logic_build, func_studio_ui_logic_chart_mapping, func_studio_ui_logic_chart_payload,
    func_studio_ui_logic_context, func_studio_ui_logic_recipe,
)
from layouts.layouts_studio_chart import layout_studio_chart_body
from layouts.layouts_studio_logic import layout_studio_logic_result, layout_studio_logic_status

# ----------------------------------------------------------------------------------------------------------------------
#%% Callbacks Definitions


@callback(Output("studio-chart-body", "children"), Input("studio-chart-route", "data"),
          Input("ui-store-studio-draft", "data"), State("ui-store-user-name", "data"))
def callback_studio_chart_load(draft_id, state, run_by):
    draft, message = func_studio_ui_draft_state(draft_id, state)
    context = None
    if draft and draft_id != "repeat-contacts":
        context, message = func_studio_ui_logic_context(run_by, draft)
    return layout_studio_chart_body(draft, message, context)


@callback(
    *[output for role in chart_roles for output in (Output(f"studio-chart-{role}-label", "children"),
                                                   Output(f"studio-chart-{role}", "options"),
                                                   Output(f"studio-chart-{role}-field", "style"))],
    Input("studio-chart-source", "value"), Input("studio-chart-template", "value"), State("studio-chart-context", "data"),
)
def callback_studio_chart_options(process, template, context):
    return tuple(value for options in func_studio_ui_logic_chart_mapping(context, process, template) for value in options)


@callback(
    Output("studio-chart-ai-status", "children"), Output("studio-chart-template", "value"),
    Output("studio-chart-title", "value"), *[Output(f"studio-chart-{role}", "value") for role in chart_roles],
    Input("studio-chart-ai", "n_clicks"), State("studio-chart-source", "value"), State("studio-chart-brief", "value"),
    State("studio-chart-route", "data"), State("studio-chart-revision", "data"), State("ui-store-user-name", "data"),
    prevent_initial_call=True, running=[(Output("studio-chart-ai", "disabled"), True, False)],
)
def callback_studio_chart_ai(clicks, process, brief, draft_id, expected, run_by):
    preserve = [no_update] * len(chart_roles)
    if not clicks:
        return no_update, no_update, no_update, *preserve
    result, message = func_studio_ui_logic_recipe("chart", run_by, draft_id, expected, process_id=process, brief=brief)
    if not result.get("spec"):
        return message, no_update, result.get("title") or no_update, *preserve
    spec = result["spec"]
    return message, spec["template_id"], spec["title"], *(spec["column_mapping"].get(role) for role in chart_roles)


@callback(
    Output("studio-chart-result", "children"), Output("studio-chart-status", "children"), Output("studio-chart-revision", "data"),
    Input("studio-chart-preview", "n_clicks"), Input("studio-chart-save", "n_clicks"), State("studio-chart-route", "data"),
    State("studio-chart-revision", "data"), State("ui-store-user-name", "data"), State("studio-chart-item", "value"),
    State("studio-chart-source", "value"), State("studio-chart-template", "value"), State("studio-chart-title", "value"),
    State("studio-chart-audience", "value"),
    *[State(f"studio-chart-{role}", "value") for role in chart_roles], prevent_initial_call=True,
    running=[(Output("studio-chart-preview", "disabled"), True, False), (Output("studio-chart-save", "disabled"), True, False)],
)
def callback_studio_chart_build(preview_clicks, save_clicks, draft_id, expected, run_by, item_id, process, template, title, audience, *mapping):
    save = ctx.triggered_id == "studio-chart-save"
    if not (save_clicks if save else preview_clicks):
        return no_update, no_update, no_update
    try:
        build = func_studio_ui_logic_chart_payload(item_id, process, template, title, dict(zip(chart_roles, mapping)))
    except ValueError as exc:
        return None, layout_studio_logic_status(str(exc)), no_update
    result, revision, message, errors = func_studio_ui_logic_build("chart", run_by, draft_id, expected, build, save, audience_process=audience)
    return layout_studio_logic_result(result, chart=build), layout_studio_logic_status(message, errors), revision
