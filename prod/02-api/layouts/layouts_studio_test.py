# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from urllib.parse import urlencode

from dash import dcc, html

from functions.functions_studio_ui_release import func_studio_ui_release_interval
from layouts.layouts_studio_data import layout_studio_data_page, layout_studio_data_panel
from layouts.layouts_studio_logic import layout_studio_logic_frame, layout_studio_logic_status

# ----------------------------------------------------------------------------------------------------------------------
#%% Layouts


def layout_studio_test(draft_id=None, **_kwargs):
    return layout_studio_data_page(draft_id, "test")


def layout_studio_test_body(draft, message, context):
    if not draft:
        return layout_studio_logic_status(message)
    stage = "test"
    heading = "Test it in your sandbox"
    description = "Generate the selected packs in a sandbox and compare them with Dev."
    if not context:
        return layout_studio_logic_frame(draft, stage, heading, description, layout_studio_logic_status(message))
    options = context["options"]
    test = context["test"]
    selected = test.get("selections") or [item["id"] for item in options if item.get("selected_by_default", item["affected"] and item["enabled"])]
    fields = [
        html.Label("Content processes to run", htmlFor="studio-test-processes"),
        dcc.Dropdown(id="studio-test-processes", options=[
            {"label": item["id"] + (" · affected" if item["affected"] else ""), "value": item["id"],
             "disabled": not item["enabled"]} for item in options
        ], value=selected, multi=True, placeholder="Choose content processes"),
        dcc.Checklist(id="studio-test-compare", options=[{"label": "Compare with current Dev", "value": "compare"}],
                      value=["compare"] if test.get("compare", True) else [], className="studio-choice"),
        html.Button("Run the test", id="studio-test-run", className="studio-action",
                    disabled=not context["can_test"] or test.get("status") == "running"),
        html.P(context["test_lock_reason"]) if context.get("test_lock_reason") else None,
        html.Div(id="studio-test-note"),
    ]
    results = [
        html.Div(layout_studio_test_result(test, draft), id="studio-test-result"),
        html.Button("Explain failure", id="studio-test-explain", className="studio-outline-button",
                    hidden=test.get("status") != "failed"),
        html.Div(id="studio-test-explanation"),
    ]
    return layout_studio_logic_frame(draft, stage, heading, description, [
        dcc.Store(id="studio-test-draft", data=draft),
        dcc.Store(id="studio-test-state", data=test),
        dcc.Store(id="studio-test-can-run", data=context["can_test"]),
        dcc.Interval(id="studio-test-poll", interval=func_studio_ui_release_interval(test.get("status") == "running")),
        html.Div([layout_studio_data_panel("Ask", fields), layout_studio_data_panel("Result", results)],
                 className="studio-data-work studio-story-work"),
    ])


def layout_studio_test_result(test, draft=None):
    status = test.get("status")
    if not status:
        return html.P("Run the test to see the packs, their insight changes and any engine errors.")
    if status == "running":
        return html.P("ContentGen is generating the sandbox packs.", role="status")
    log_link = html.A("Download draft engine log", href=(f"/contentgen/studio/drafts/{draft['draft_id']}/test/log?" +
                      urlencode({"run_by": draft["created_by"], "full": 1}))) if draft and draft.get("created_by") and test.get("test_id") else None
    if status != "passed":
        return [*layout_studio_logic_status(test["message"], test.get("messages", ())), log_link]
    result = test["result"]
    stats = [("Audiences generated", result["audiences"]), ("Audiences with draft insights", result["with_draft_insights"]),
             ("Run time", f"{test['seconds']:g}s")]
    comparisons = []
    if test["compare"]:
        totals = ", ".join(f"{total} {kind}" for kind, total in result["counts"].items())
        comparisons.append(html.P(totals + (" · Cached Dev baseline" if test["baseline_cached"] else "")))
        for change in result["changes"]:
            comparisons.append(html.Details([
                html.Summary([change["kind"].capitalize(), " · ", html.Code(change["insight"]), " · ", change["content"]]),
                html.P(f"{change['module']} / {change['edition']} · {change['section']} / {change['subsection']}"),
                *[html.Div([html.Strong(label), html.Pre(change[key], className="studio-output")])
                  for key, label in (("before", "Dev"), ("after", "Draft")) if change[key] is not None],
            ]))
        if sum(result["counts"].values()) > len(result["changes"]):
            comparisons.append(html.P(f"Showing the first {len(result['changes'])} changes."))
    return html.Div([
        html.P(test["message"], role="status"),
        log_link,
        html.Dl([part for label, value in stats for part in (html.Dt(label), html.Dd(value))], className="studio-index-preview"),
        *[html.P(warning, className="studio-placement-warning") for warning in test["warnings"]],
        *comparisons,
    ], className="studio-stack")


def layout_studio_test_explanation(explanation, message, draft_id):
    if not explanation:
        return layout_studio_logic_status(message)
    return html.Div([
        html.P(explanation["summary"]), html.P(explanation["next_step"]),
        html.P(["Recognised in the log · ", html.Code(", ".join(explanation["evidence"]))]) if explanation.get("evidence") else None,
        dcc.Link("Open " + explanation["stage"], href=f"/studio/{draft_id}/{explanation['stage']}"),
    ], className="studio-stack")
