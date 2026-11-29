# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from dash import Input, Output, State, callback, ctx, no_update
from dash import html

from functions.functions_studio_ui import func_studio_ui_draft_state
from functions.functions_studio_ui_release import (
    func_studio_ui_release_action, func_studio_ui_release_explain, func_studio_ui_release_failed,
    func_studio_ui_release_interval, func_studio_ui_release_load,
)
from layouts.layouts_studio_dev import layout_studio_dev_run
from layouts.layouts_studio_logic import layout_studio_logic_status
from layouts.layouts_studio_map import layout_studio_map
from layouts.layouts_studio_test import layout_studio_test_explanation
from layouts.layouts_studio_prod import (
    layout_studio_prod_body, layout_studio_prod_merge, layout_studio_prod_preflight, layout_studio_prod_query,
    layout_studio_prod_queue, layout_studio_prod_requests, layout_studio_prod_upload_check, prod_actions,
)

# ----------------------------------------------------------------------------------------------------------------------
#%% Callbacks Definitions


@callback(Output("studio-prod-body", "children"), Input("studio-prod-route", "data"),
          Input("ui-store-studio-draft", "data"), State("ui-store-user-name", "data"))
def callback_studio_prod_load(draft_id, state, run_by):
    draft, message = func_studio_ui_draft_state(draft_id, state)
    context = None
    if draft and draft_id != "repeat-contacts":
        context, message = func_studio_ui_release_load("prod", run_by, draft_id)
    return layout_studio_prod_body(draft, message, context)


@callback(
    Output("studio-prod-state", "data"), Output("studio-prod-note", "children"),
    *[Input(f"studio-prod-{step}", "n_clicks") for step in prod_actions], Input("studio-prod-poll", "n_intervals"),
    State("studio-prod-draft", "data"), State("ui-store-user-name", "data"), State("studio-prod-query-number", "value"),
    prevent_initial_call=True,
)
def callback_studio_prod_action(*values):
    draft, run_by, source_pr = values[-3:]
    action = (ctx.triggered_id or "").removeprefix("studio-prod-")
    if action in prod_actions and ctx.triggered[0]["value"]:
        data = {"source_pr": source_pr} if action == "query" else {}
        response, message = func_studio_ui_release_action(
            f"prod/{action}", run_by, draft["draft_id"], draft["updated_at"], **data,
        )
    else:
        response, message = func_studio_ui_release_load("prod", run_by, draft["draft_id"])
    return response.get("prod", no_update), layout_studio_logic_status(message) if message else None


@callback(
    *[Output(f"studio-prod-{step}", "disabled") for step in prod_actions],
    Output("studio-prod-preflight-status", "children"), Output("studio-prod-queries", "children"),
    Output("studio-prod-requests", "children"), Output("studio-prod-merge-status", "children"),
    Output("studio-prod-run-status", "children"), Output("studio-prod-check-status", "children"),
    Output("studio-prod-upload-status", "children"), Output("studio-prod-upload", "hidden"),
    Output("studio-prod-poll", "interval"), Output("studio-prod-map", "children"), Output("studio-prod-message", "children"),
    Output("studio-prod-explain", "hidden"),
    Output("studio-prod-schedule-status", "children"),
    Input("studio-prod-state", "data"), State("studio-prod-draft", "data"),
)
def callback_studio_prod_render(state, draft):
    success = state["upload"].get("status") == "success"
    stages = {**draft["stages"], "prod": "done" if success else "cur" if state["dev_pr"] else "todo"}
    message = state["message"]
    if success:
        message = "Prod upload completed in the simulated database." if state["fake"] else "Prod module upload completed."
    return (
        *(step not in state["available"] for step in prod_actions),
        layout_studio_prod_preflight(state["preflight"]), layout_studio_prod_query(state["query"]),
        layout_studio_prod_requests(state), layout_studio_prod_merge(state), layout_studio_prod_queue(state),
        layout_studio_prod_upload_check(state), layout_studio_dev_run(state["upload"], "upload_prod_module"),
        "upload" not in state["available"], func_studio_ui_release_interval(state["poll"]),
        layout_studio_map({**draft, "stages": stages}, current="prod", compact=True),
        html.P(message, role="status") if message else None,
        not func_studio_ui_release_failed(state),
        state.get("schedule_message", ""),
    )


@callback(Output("studio-prod-explanation", "children"), Input("studio-prod-explain", "n_clicks"),
          Input("studio-prod-state", "data"), State("studio-prod-draft", "data"), State("ui-store-user-name", "data"),
          prevent_initial_call=True)
def callback_studio_prod_explain(clicks, state, draft, run_by):
    if not func_studio_ui_release_failed(state):
        return None
    if ctx.triggered_id == "studio-prod-explain" and clicks:
        result, message = func_studio_ui_release_explain(run_by, draft["draft_id"], draft["updated_at"], stage="prod")
        return layout_studio_test_explanation(result, message, draft["draft_id"])
    return no_update
