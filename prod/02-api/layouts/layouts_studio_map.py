# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from dash import html

from functions.functions_studio_ui import studio_stages

# ----------------------------------------------------------------------------------------------------------------------
#%% Layouts


def layout_studio_map(draft, *, current=None, compact=False):
    draft_id = draft["draft_id"]
    states = draft.get("stages", {})
    plan = draft.get("plan", {})
    reused = {step["stage"] for step in plan.get("steps", []) if step["action"] == "reuse"}
    groups = {}
    for index, (stage, label, description, band) in enumerate(studio_stages):
        state = states.get(stage, "reuse" if stage in reused else "todo")
        if current == stage:
            state = "cur"
        state_label = {"done": "Done", "cur": "Current", "reuse": "Reused", "todo": "To do"}.get(state, "To do")
        group = groups.setdefault(band, [])
        group.append(html.A([
            html.Span("✓" if state == "done" else "·" if index == 0 else index, className="studio-node-circle"),
            html.Span(label, className="studio-node-label"),
            html.Small(description),
        ], href=f"/studio/{draft_id}/{stage}", title=f"{label} · {state_label}",
            className=f"studio-node studio-node-{state}" + (" studio-node-optional" if stage == "query" else ""),
            **{"aria-current": "step" if current == stage else "false"}))
    return html.Nav([
        html.Div([html.Div(band, className="studio-band"), html.Div(nodes, className="studio-map-group")],
                 className=f"studio-map-band studio-band-{band.lower()}")
        for band, nodes in groups.items()
    ], className="studio-map " + ("studio-map-compact" if compact else ""), **{"aria-label": "Studio pipeline"})
