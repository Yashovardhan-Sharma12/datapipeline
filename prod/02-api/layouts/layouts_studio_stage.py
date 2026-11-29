# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from dash import dcc, html

from functions.functions_studio_ui import studio_stages
from layouts.layouts_studio_common import layout_studio_common_panels, layout_studio_common_release
from layouts.layouts_studio_map import layout_studio_map

# ----------------------------------------------------------------------------------------------------------------------
#%% Layouts


def layout_studio_stage(draft_id=None, stage=None, **kwargs):
    return html.Div([
        dcc.Store(id="studio-stage-route", data={"draft_id": draft_id, "stage": stage}),
        dcc.Loading(html.Div(id="studio-stage-body", className="studio-stack")),
    ], className="screen studio-shell")


def layout_studio_stage_body(draft, stage, message):
    if not draft:
        return html.P(message, role="status")
    labels = {key: (label, description) for key, label, description, _ in studio_stages}
    if stage == "data":
        stage = "definition"
    if stage not in labels:
        return html.P("Studio stage was not found.", role="status")
    index = list(labels).index(stage)
    label, description = labels[stage]
    next_stage = list(labels)[index + 1] if index + 1 < len(labels) else None
    base = f"/studio/{draft['draft_id']}"
    return [
        dcc.Link(draft["title"], href=base),
        layout_studio_map(draft, current=stage, compact=True),
        html.Header([html.H2(label), html.P(description)], className="studio-stage-heading"),
        layout_studio_common_release(stage) if stage in {"dev", "prod"} else layout_studio_common_panels(description),
        html.Nav([
            dcc.Link("Back to draft", href=base),
            dcc.Link(f"Next · {labels[next_stage][0]}", href=f"{base}/{next_stage}", className="studio-action")
            if next_stage else None,
        ], className="studio-next", **{"aria-label": "Stage navigation"}),
    ]
