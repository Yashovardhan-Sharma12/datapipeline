# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from dash import Input, Output, State, callback, ctx, no_update

from functions.functions_studio_ui import func_studio_ui_draft_state
from functions.functions_studio_ui_release import (
    func_studio_ui_release_action, func_studio_ui_release_explain, func_studio_ui_release_failed, func_studio_ui_release_interval,
    func_studio_ui_release_load, func_studio_ui_release_map,
)
from layouts.layouts_studio_dev import (
    dev_actions, layout_studio_dev_body, layout_studio_dev_changes, layout_studio_dev_check,
    layout_studio_dev_merge, layout_studio_dev_pull, layout_studio_dev_run,
)
from layouts.layouts_studio_logic import layout_studio_logic_status
from layouts.layouts_studio_map import layout_studio_map
from layouts.layouts_studio_test import layout_studio_test_explanation

# ----------------------------------------------------------------------------------------------------------------------
#%% Callbacks Definitions


@callback(Output("studio-dev-body", "children"), Input("studio-dev-route", "data"),
          Input("ui-store-studio-draft", "data"), State("ui-store-user-name", "data"))
def callback_studio_dev_load(draft_id, state, run_by):
    draft, message = func_studio_ui_draft_state(draft_id, state)
    context = None
    if draft and draft_id != "repeat-contacts":
        context, message = func_studio_ui_release_load("dev", run_by, draft_id)
    return layout_studio_dev_body(draft, message, context)


@callback(
    Output("studio-dev-state", "data"), Output("studio-dev-note", "children"),
    *[Input(f"studio-dev-{step}", "n_clicks") for step in dev_actions], Input("studio-dev-poll", "n_intervals"),
    State("studio-dev-draft", "data"), State("ui-store-user-name", "data"),
    prevent_initial_call=True,
)
def callback_studio_dev_action(pr, merge, run, check, upload, ticks, draft, run_by):
    action = (ctx.triggered_id or "").removeprefix("studio-dev-")
    if action in dev_actions and ctx.triggered[0]["value"]:
        response, message = func_studio_ui_release_action(f"dev/{action}", run_by, draft["draft_id"], draft["updated_at"])
    else:
        response, message = func_studio_ui_release_load("dev", run_by, draft["draft_id"])
    return response.get("dev", no_update), layout_studio_logic_status(message) if message else None


@callback(
    *[Output(f"studio-dev-{step}", "disabled") for step in dev_actions],
    *[Output(f"studio-dev-{step}-status", "children") for step in dev_actions],
    Output("studio-dev-upload", "hidden"), Output("studio-dev-poll", "interval"), Output("studio-dev-map", "children"),
    Output("studio-dev-message", "children"), Output("studio-dev-changes", "children"),
    Output("studio-dev-explain", "hidden"),
    Input("studio-dev-state", "data"), State("studio-dev-draft", "data"),
)
def callback_studio_dev_render(dev, draft):
    dev_map = func_studio_ui_release_map(draft, dev["test"], dev["upload"])
    note = dev["message"]
    if dev["fake_upload"] and dev["upload"].get("status") == "success":
        note = "Dev upload completed in the simulated database."
    return (
        *(step not in dev["available"] for step in dev_actions),
        layout_studio_dev_pull(dev["pr"], dev["test"]), layout_studio_dev_merge(dev),
        layout_studio_dev_run(dev["generation"], "content_gen"), layout_studio_dev_check(dev["check"]),
        layout_studio_dev_run(dev["upload"], "upload_dev_module"), dev["check"].get("status") != "ok",
        func_studio_ui_release_interval(dev["poll"]), layout_studio_map(dev_map, current="dev", compact=True),
        layout_studio_logic_status(note) if note else None, layout_studio_dev_changes(draft, dev["pr"]),
        not func_studio_ui_release_failed(dev),
    )


@callback(Output("studio-dev-explanation", "children"), Input("studio-dev-explain", "n_clicks"),
          Input("studio-dev-state", "data"), State("studio-dev-draft", "data"), State("ui-store-user-name", "data"),
          prevent_initial_call=True)
def callback_studio_dev_explain(clicks, state, draft, run_by):
    if not func_studio_ui_release_failed(state):
        return None
    if ctx.triggered_id == "studio-dev-explain" and clicks:
        result, message = func_studio_ui_release_explain(run_by, draft["draft_id"], draft["updated_at"], stage="dev")
        return layout_studio_test_explanation(result, message, draft["draft_id"])
    return no_update
