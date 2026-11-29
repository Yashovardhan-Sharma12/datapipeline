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
from layouts.layouts_studio_logic import layout_studio_logic_frame, layout_studio_logic_status

# ----------------------------------------------------------------------------------------------------------------------
#%% Configure

dev_actions = ("pr", "merge", "run", "check", "upload")

# ----------------------------------------------------------------------------------------------------------------------
#%% Layouts


def layout_studio_dev(draft_id=None, **_kwargs):
    return layout_studio_data_page(draft_id, "dev")


def layout_studio_dev_body(draft, message, context):
    if not draft:
        return layout_studio_logic_status(message)
    heading = "Dev: the project, then the module"
    description = "Open a pull request, wait for the merge, run ContentGen and check the Dev module before uploading."
    if not context:
        return layout_studio_logic_frame(draft, "dev", heading, description, layout_studio_logic_status(message))
    dev = context["dev"]
    available = dev["available"]

    def action(step, name):
        return html.Button(name, id=f"studio-dev-{step}", disabled=step not in available,
                           className="studio-action" if step in available else "studio-outline-button")

    steps = html.Ol([
        html.Li([html.H4("Open a pull request into the Dev project"), html.Div(id="studio-dev-pr-status"),
                 action("pr", "Open pull request")]),
        html.Li([html.H4("Wait for the merge and checkout"), html.Div(id="studio-dev-merge-status"),
                 action("merge", "Check now")]),
        html.Li([html.H4("Run dev ContentGen"), html.Div(id="studio-dev-run-status"), action("run", "Run")]),
        html.Li([html.H4("Upload to the Dev module"), html.Div(id="studio-dev-check-status"),
                 html.Div([action("check", "Check upload"), action("upload", "Upload to Dev")], className="studio-logic-actions"),
                 html.Div(id="studio-dev-upload-status")]),
    ], className="studio-release-steps")
    return layout_studio_logic_frame(draft, "dev", heading, description, [
        dcc.Store(id="studio-dev-draft", data=draft),
        dcc.Store(id="studio-dev-state", data=dev),
        dcc.Interval(id="studio-dev-poll", interval=func_studio_ui_release_interval(dev["poll"])),
        layout_studio_data_panel("Dev release", [
            html.Div(id="studio-dev-note"), html.Div(id="studio-dev-message"), steps,
            html.Button("Explain failure", id="studio-dev-explain", hidden=True, className="studio-outline-button"),
            html.Div(id="studio-dev-explanation"),
        ]),
        layout_studio_data_panel("Changes into Dev", [html.Div(id="studio-dev-changes")]),
    ])


def layout_studio_dev_pull(pr, test):
    if not pr:
        return html.P("Ready to open." if test.get("status") == "passed" else "Run a passing sandbox test.")
    review = {"requested": "Review requested.", "assigned": "Reviewers assigned and studio-review label added.",
              "fallback_incomplete": "Review request was refused and fallback was incomplete."}.get(pr["review"], "")
    return html.P([html.A(f"GitHub pull request #{pr['number']}", href=pr["url"], target="_blank", rel="noopener noreferrer"),
                   " · " + review if review else None])


def layout_studio_dev_merge(dev):
    messages = {
        "open": "Waiting for review and merge in GitHub. Studio checks every minute.",
        "merged": "Merged. Waiting for the commit to reach the Dev checkout.",
        "synced": "The merged commit is present in the Dev checkout.",
        "closed": "The pull request was closed without a merge.",
    }
    return html.P(messages.get(dev.get("merge_state"), "Waiting for a pull request."), role="status")


def layout_studio_dev_run(run, step):
    if not run:
        return None
    status = run["status"].capitalize()
    run_id = run["run_id"]
    children = [html.Strong(status), " · ", html.Code(run_id)]
    if run.get("error"):
        children.append(html.P(run["error"]))
    if run["status"] not in {"queued", "running", "waiting_for_refresh"}:
        children.extend([" · ", html.A("Download log", href=f"/contentgen/runs/{run_id}/log/{step}?full=1")])
    return html.Div(children, className="studio-run-status")


def layout_studio_dev_check(check):
    if not check:
        return html.P("Run the upload check to see the target module and audience IDs.")
    if check["status"] != "ok":
        return layout_studio_logic_status("The upload check failed.", check.get("messages", ()))
    return html.Div([
        html.P("Simulated database check passed." if check["fake"] else "Read-only database check passed."),
        html.Ul([
            html.Li([
                html.Code(module["module_key"]), f" · module ID {module['module_id']}",
                html.Ul([html.Li([html.Code(key), f" · content ID {value}"])
                         for key, value in module["contents"].items()]),
            ])
            for module in check["modules"]
        ]),
    ])


def layout_studio_dev_changes(draft, pr):
    files = {}
    for change in pr["diffs"] if pr else draft["changes"]:
        operation = change.get("operation", "Rows changed").replace("_", " ")
        files.setdefault(change["path"], set()).add(operation)
    entries = [html.Li([html.Code(path), " · " + ", ".join(sorted(operations))]) for path, operations in sorted(files.items())]
    return html.Ul(entries) if entries else html.P("Save project changes to preview what the pull request will contain.")
