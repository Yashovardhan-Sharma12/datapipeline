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
    func_studio_ui_logic_build, func_studio_ui_logic_column_options, func_studio_ui_logic_context,
    func_studio_ui_logic_process_form, func_studio_ui_logic_process_payload, func_studio_ui_logic_recipe,
)
from layouts.layouts_studio_logic import layout_studio_logic_result, layout_studio_logic_status
from layouts.layouts_studio_process import layout_studio_process_body

# ----------------------------------------------------------------------------------------------------------------------
#%% Configure

spec_fields = ("groups", "metrics", "outputs", "before", "after", "limit", "global")

# ----------------------------------------------------------------------------------------------------------------------
#%% Callbacks Definitions


@callback(Output("studio-process-body", "children"), Input("studio-process-route", "data"),
          Input("ui-store-studio-draft", "data"), State("ui-store-user-name", "data"))
def callback_studio_process_load(draft_id, state, run_by):
    draft, message = func_studio_ui_draft_state(draft_id, state)
    context = None
    if draft and draft_id != "repeat-contacts":
        context, message = func_studio_ui_logic_context(run_by, draft)
    return layout_studio_process_body(draft, message, context)


@callback(
    Output("studio-process-groups", "options"), Output("studio-process-metrics", "options"),
    Output("studio-process-period", "options"), Output("studio-process-outputs", "options"),
    Output("studio-process-sort", "dropdown"), Output("studio-process-evals", "dropdown"),
    Input("studio-process-source", "value"), Input("studio-process-reuse", "value"),
    Input("studio-process-groups", "value"), Input("studio-process-metrics", "value"),
    Input("studio-process-outputs", "value"), State("studio-process-context", "data"),
)
def callback_studio_process_options(data_id, reuse_id, groups, metrics, outputs, context):
    columns = context["sources"].get(data_id, {})
    chosen = {key: columns[key] for key in [*(groups or []), *(metrics or [])] if key in columns}
    reused = context["processes"].get(reuse_id)
    value_columns = reused["columns"] if reused else ({key: chosen[key] for key in outputs if key in chosen} if outputs else chosen)
    presets = [{"label": option["label"], "value": option["value"]} for option in context["periods"].get(data_id, ())]
    items = func_studio_ui_logic_column_options(chosen)
    sort = {"column": {"options": items}, "direction": {"options": [
        {"label": "Highest first", "value": "desc"}, {"label": "Lowest first", "value": "asc"},
    ]}}
    extracts = {"column": {"options": func_studio_ui_logic_column_options(value_columns)}, "template_id": {"options": [
        {"label": "First row", "value": "first_row"}, {"label": "Last row", "value": "last_row"},
        {"label": "Count rows", "value": "count_rows"},
    ]}}
    return (func_studio_ui_logic_column_options(columns, kind="Dimension"),
            func_studio_ui_logic_column_options(columns, kind="Measure"), presets, items, sort, extracts)


@callback(
    Output("studio-process-sort", "data"), Output("studio-process-evals", "data"),
    Output("studio-process-ai-status", "children"), Output("studio-process-period", "value"),
    Output("studio-process-reuse", "value"),
    *[Output(f"studio-process-{field}", "value") for field in spec_fields],
    Input("studio-process-sort-add", "n_clicks"), Input("studio-process-value-add", "n_clicks"),
    Input("studio-process-ai", "n_clicks"), State("studio-process-sort", "data"), State("studio-process-evals", "data"),
    State("studio-process-source", "value"), State("studio-process-item", "value"), State("studio-process-brief", "value"),
    State("studio-process-context", "data"), State("studio-process-revision", "data"),
    State("studio-process-route", "data"), State("ui-store-user-name", "data"), prevent_initial_call=True,
    running=[(Output("studio-process-ai", "disabled"), True, False)],
)
def callback_studio_process_edit(sort_clicks, extract_clicks, ai_clicks, sort, extracts, data_id, item_id, brief,
                                 context, expected, draft_id, run_by):
    preserve = [no_update] * (2 + len(spec_fields))
    if ctx.triggered_id == "studio-process-sort-add" and sort_clicks:
        return [*(sort or []), {"column": "", "direction": "desc"}], no_update, no_update, *preserve
    if ctx.triggered_id == "studio-process-value-add" and extract_clicks:
        return no_update, [*(extracts or []), {"item_id": "", "template_id": "first_row", "column": ""}], no_update, *preserve
    if ctx.triggered_id != "studio-process-ai" or not ai_clicks:
        return no_update, no_update, no_update, *preserve
    result, message = func_studio_ui_logic_recipe("data_process", run_by, draft_id, expected, data_id=data_id,
                                                   item_id=item_id, brief=brief)
    if not result.get("spec"):
        return no_update, no_update, message, *preserve
    form = func_studio_ui_logic_process_form(result["spec"], context["sources"][data_id])
    values = [{"item_id": value["item_id"], "template_id": value["spec"]["template_id"],
               "column": value["spec"]["parameters"].get("column", "")} for value in result["values"]]
    return form["sort"], values, message, None, None, *(form[key] for key in spec_fields)


@callback(
    Output("studio-process-result", "children"), Output("studio-process-status", "children"),
    Output("studio-process-revision", "data"),
    Input("studio-process-preview", "n_clicks"), Input("studio-process-save", "n_clicks"),
    State("studio-process-route", "data"), State("studio-process-context", "data"),
    State("studio-process-revision", "data"), State("ui-store-user-name", "data"),
    State("studio-process-item", "value"), State("studio-process-reuse", "value"),
    State("studio-process-source", "value"), State("studio-process-groups", "value"),
    State("studio-process-metrics", "value"), State("studio-process-outputs", "value"),
    State("studio-process-period", "value"), State("studio-process-before", "value"), State("studio-process-after", "value"),
    State("studio-process-sort", "data"), State("studio-process-limit", "value"),
    State("studio-process-global", "value"), State("studio-process-evals", "data"),
    State("studio-process-audience", "value"), prevent_initial_call=True,
    running=[(Output("studio-process-preview", "disabled"), True, False), (Output("studio-process-save", "disabled"), True, False)],
)
def callback_studio_process_build(preview_clicks, save_clicks, draft_id, context, expected, run_by,
                                  item_id, reuse_id, data_id, groups, metrics, outputs, period, before, after,
                                  sort, limit, global_filters, values, audience):
    save = ctx.triggered_id == "studio-process-save"
    if not (save_clicks if save else preview_clicks):
        return no_update, no_update, no_update
    try:
        build = func_studio_ui_logic_process_payload(
            context, item_id=item_id, reuse_id=reuse_id, data_id=data_id, groups=groups, metrics=metrics, outputs=outputs,
            period=period, before=before, after=after, sort=sort, limit=limit, global_filters=global_filters, values=values,
        )
    except ValueError as exc:
        return None, layout_studio_logic_status(str(exc)), no_update
    result, revision, message, errors = func_studio_ui_logic_build("process", run_by, draft_id, expected, build, save,
                                                                  audience_process=audience)
    return layout_studio_logic_result(result), layout_studio_logic_status(message, errors), revision
