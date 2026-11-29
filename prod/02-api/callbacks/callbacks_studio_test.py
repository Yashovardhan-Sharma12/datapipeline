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
    func_studio_ui_release_action, func_studio_ui_release_explain, func_studio_ui_release_interval,
    func_studio_ui_release_load, func_studio_ui_release_map,
)
from layouts.layouts_studio_logic import layout_studio_logic_status
from layouts.layouts_studio_map import layout_studio_map
from layouts.layouts_studio_test import (
    layout_studio_test_body, layout_studio_test_explanation, layout_studio_test_result,
)

# ----------------------------------------------------------------------------------------------------------------------
#%% Callbacks Definitions


@callback(Output("studio-test-body", "children"), Input("studio-test-route", "data"),
          Input("ui-store-studio-draft", "data"), State("ui-store-user-name", "data"))
def callback_studio_test_load(draft_id, state, run_by):
    draft, message = func_studio_ui_draft_state(draft_id, state)
    context = None
    if draft and draft_id != "repeat-contacts":
        context, message = func_studio_ui_release_load("test", run_by, draft_id)
    return layout_studio_test_body(draft, message, context)


@callback(
    Output("studio-test-state", "data"), Output("studio-test-note", "children"),
    Input("studio-test-run", "n_clicks"), Input("studio-test-poll", "n_intervals"),
    State("studio-test-draft", "data"), State("ui-store-user-name", "data"),
    State("studio-test-processes", "value"), State("studio-test-compare", "value"),
    prevent_initial_call=True,
)
def callback_studio_test_action(clicks, ticks, draft, run_by, selections, compare):
    if ctx.triggered_id == "studio-test-run" and clicks:
        response, message = func_studio_ui_release_action(
            "test", run_by, draft["draft_id"], draft["updated_at"], selections=selections or [],
            compare="compare" in (compare or ()),
        )
    else:
        response, message = func_studio_ui_release_load("test", run_by, draft["draft_id"], status=True)
    return response.get("test", no_update), layout_studio_logic_status(message) if message else None


@callback(
    Output("studio-test-result", "children"), Output("studio-test-explain", "hidden"),
    Output("studio-test-run", "disabled"), Output("studio-test-poll", "interval"), Output("studio-test-map", "children"),
    Input("studio-test-state", "data"), State("studio-test-can-run", "data"), State("studio-test-draft", "data"),
)
def callback_studio_test_render(test, can_run, draft):
    active = test.get("status") == "running"
    return (
        layout_studio_test_result(test, draft), test.get("status") != "failed", not can_run or active,
        func_studio_ui_release_interval(active), layout_studio_map(func_studio_ui_release_map(draft, test), current="test", compact=True),
    )


@callback(Output("studio-test-explanation", "children"), Input("studio-test-explain", "n_clicks"),
          Input("studio-test-state", "data"), State("studio-test-draft", "data"), State("ui-store-user-name", "data"),
          prevent_initial_call=True)
def callback_studio_test_explain(clicks, test, draft, run_by):
    if ctx.triggered_id == "studio-test-explain" and clicks and test.get("status") == "failed":
        explanation, message = func_studio_ui_release_explain(run_by, draft["draft_id"], draft["updated_at"])
        return layout_studio_test_explanation(explanation, message, draft["draft_id"])
    return None if test.get("status") != "failed" else no_update
