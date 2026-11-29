# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from dash import dcc, html

from functions.functions_studio_ui import studio_stages
from layouts.layouts_studio_map import layout_studio_map

# ----------------------------------------------------------------------------------------------------------------------
#%% Layouts


def layout_studio_draft(draft_id=None, **kwargs):
    return html.Div([
        dcc.Store(id="studio-draft-route", data=draft_id),
        dcc.Location(id="studio-draft-nav", refresh=True),
        dcc.Loading(html.Div(id="studio-draft-body", className="studio-stack")),
    ], className="screen studio-shell")


def layout_studio_draft_body(draft, message):
    if not draft:
        return html.P(message, role="status")
    stages = {key: label for key, label, *_ in studio_stages}
    next_stage = next((stage for stage, state in draft.get("stages", {}).items() if state == "cur"), None)
    items = draft.get("items", {})
    example = draft["draft_id"] == "repeat-contacts"
    if not example and not items.get("input"):
        planned = next((step["stage"] for step in draft["plan"]["steps"] if step["action"] == "new"), None)
        if next_stage in {None, "definition", "index"}:
            next_stage = planned if planned and planned not in {"definition", "index"} else "input"
        stages["input"] = "Input file"
    check = items.get("index", {}).get("check") if draft["stages"].get("index") == "done" else None
    return [
        dcc.Link("Studio", href="/studio"),
        html.Header([
            html.Div([html.H2(draft["title"]), html.P(f"Dev / {draft['project']}")]),
            dcc.Link(f"Continue to {stages[next_stage]}", href=f"/studio/{draft['draft_id']}/{next_stage}",
                     className="studio-action") if next_stage in stages else None,
        ], className="studio-stage-heading"),
        html.Blockquote(draft["request"], className="studio-panel") if draft.get("request") else None,
        layout_studio_map(draft),
        html.P(f"All {check['sources_loaded']} enabled sources loaded in the sandbox.", role="status") if check else None,
        html.Section([
            html.H3("The plan"),
            html.P("Example draft") if draft["draft_id"] == "repeat-contacts" else None,
            html.Ol([
                html.Li([html.Strong(stages.get(step["stage"], step["stage"])), html.P(step["summary"]),
                         html.Code(step.get("item_id")) if step.get("item_id") else None,
                         html.Span("Reused", className="studio-tag") if step["action"] == "reuse" else None])
                for step in draft["plan"].get("steps", [])
            ], className="studio-plan"),
        ], className="studio-panel studio-stack"),
        html.Div([
            html.Button("Archive draft", id="studio-draft-archive", className="studio-outline-button"),
            html.P(id="studio-draft-archive-status", role="status"),
        ]) if not example else None,
    ]
