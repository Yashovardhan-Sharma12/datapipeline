# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from dash import dcc, html

from functions.functions_studio_ui_release import func_studio_ui_release_interval
from layouts.layouts_studio_data import layout_studio_data_page, layout_studio_data_panel
from layouts.layouts_studio_dev import layout_studio_dev_check, layout_studio_dev_pull, layout_studio_dev_run
from layouts.layouts_studio_logic import layout_studio_logic_frame, layout_studio_logic_status

# ----------------------------------------------------------------------------------------------------------------------
#%% Configure

prod_actions = ("query", "preflight", "pr", "merge", "run", "check", "schedule", "cancel", "upload")

# ----------------------------------------------------------------------------------------------------------------------
#%% Layouts


def layout_studio_prod(draft_id=None, **_kwargs):
    return layout_studio_data_page(draft_id, "prod")


def layout_studio_prod_body(draft, message, context):
    if not draft:
        return layout_studio_logic_status(message)
    heading = "Prod: the project, then the module"
    description = "Check the draft against Prod, review the pull requests and release the checked pack."
    if not context:
        return layout_studio_logic_frame(draft, "prod", heading, description, layout_studio_logic_status(message))
    state = context["prod"]

    def action(name, label):
        return html.Button(label, id=f"studio-prod-{name}", disabled=name not in state["available"],
                           className="studio-outline-button")

    steps = html.Ol([
        html.Li([
            html.H4("Check and open pull requests"),
            html.Details([
                html.Summary("Promote the query used by this draft" if state.get("query_source") else
                             "Link a reviewed Dev query (optional)"),
                html.Label("Merged Dev datapipeline PR number", htmlFor="studio-prod-query-number"),
                dcc.Input(id="studio-prod-query-number", type="number", min=1, step=1,
                          value=state.get("query_source"), readOnly=bool(state.get("query_source"))),
                action("query", "Promote the query"),
            ]),
            html.Div(id="studio-prod-queries"),
            html.Div(id="studio-prod-preflight-status"),
            html.Div([action("preflight", "Run Prod checks"), action("pr", "Open ContentGen pull request")],
                     className="studio-logic-actions"),
            html.Div(id="studio-prod-requests"),
        ]),
        html.Li([
            html.H4("Wait for review, merge and checkout"),
            html.Div(id="studio-prod-merge-status"), action("merge", "Check now"),
        ]),
        html.Li([
            html.H4("Run Prod ContentGen"),
            html.Div(id="studio-prod-run-status"),
            html.P(id="studio-prod-schedule-status", role="status"),
            html.Div([action("run", "Run now"), action("schedule", "Leave it to the schedule"),
                      action("cancel", "Cancel scheduled release")], className="studio-logic-actions"),
        ]),
        html.Li([
            html.H4("Upload to the Prod module"),
            html.Div(id="studio-prod-check-status"),
            html.Div([action("check", "Check upload"), action("upload", "Upload to Prod")], className="studio-logic-actions"),
            html.Div(id="studio-prod-upload-status"),
        ]),
    ], className="studio-release-steps")
    return layout_studio_logic_frame(draft, "prod", heading, description, [
        dcc.Store(id="studio-prod-draft", data=draft),
        dcc.Store(id="studio-prod-state", data=state),
        dcc.Interval(id="studio-prod-poll", interval=func_studio_ui_release_interval(state["poll"])),
        layout_studio_data_panel("Prod release", [
            html.Div(id="studio-prod-note"), html.Div(id="studio-prod-message"), steps,
            html.Button("Explain failure", id="studio-prod-explain", hidden=True, className="studio-outline-button"),
            html.Div(id="studio-prod-explanation"),
        ]),
    ])


def layout_studio_prod_preflight(check):
    status = check.get("status")
    if not status:
        return html.P("Run the Prod checks before opening the ContentGen pull request.")
    if status == "running":
        return html.P("Running the sandbox checks with Prod’s engine.", role="status")
    if status != "passed":
        return html.Div(layout_studio_logic_status(check["message"], check.get("messages", [])))
    result = check["result"]
    return html.Div([
        html.P(check["message"], role="status"),
        html.P(f"{result['audiences']} audiences · " + ", ".join(f"{value} {key}" for key, value in result["counts"].items())),
        *[html.P(warning, className="studio-placement-warning") for warning in check["warnings"]],
    ])


def layout_studio_prod_query(query):
    if not query:
        return None
    status = {"open": "Waiting for merge.", "merged": "Waiting for the pipeline checkout.",
              "synced": "The reviewed query is in the pipeline checkout.", "closed": "Closed without merge."}
    pr = query.get("pr")
    return html.Div([
        html.A(f"Datapipeline pull request #{pr['number']}", href=pr["url"], target="_blank", rel="noopener noreferrer")
        if pr else html.A("Reviewed query", href=query["source_url"], target="_blank", rel="noopener noreferrer"),
        html.P(status[query["merge_state"]]),
    ])


def layout_studio_prod_requests(state):
    links = [layout_studio_dev_pull(state["pr"], state["preflight"])] if state["pr"] else []
    if state["dev_pr"]:
        pr = state["dev_pr"]
        links.append(html.A(f"Dev ContentGen review #{pr['number']}", href=pr["url"], target="_blank",
                            rel="noopener noreferrer"))
    return links


def layout_studio_prod_merge(state):
    status = state.get("merge_state")
    text = {"open": "Waiting for merge in GitHub.", "merged": "Waiting for the merged commit in the checkout.",
            "synced": "The merged commit is in the Prod checkout.", "closed": "Closed without merge."}
    return html.P(text.get(status, "Waiting for the ContentGen pull request."), role="status")


def layout_studio_prod_queue(state):
    scheduled = state["generation"].get("status") == "waiting_for_refresh"
    waiting = html.P("Waiting for a successful scheduled Prod refresh.", role="status") if scheduled else None
    details = layout_studio_dev_run(state["generation"], "content_gen")
    return html.Div([waiting, details])


def layout_studio_prod_upload_check(state):
    if not state["check"]:
        return html.P("Check module and audience IDs before uploading or scheduling the release.")
    return layout_studio_dev_check(state["check"])
