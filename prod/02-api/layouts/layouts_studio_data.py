# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from dash import dcc, html

from layouts.layouts_studio_map import layout_studio_map

# ----------------------------------------------------------------------------------------------------------------------
#%% Layouts


def layout_studio_data_page(draft_id, stage):
    return html.Div([
        dcc.Store(id=f"studio-{stage}-route", data=draft_id),
        dcc.Location(id=f"studio-{stage}-nav", refresh=True),
        dcc.Loading(html.Div(id=f"studio-{stage}-body", className="studio-stack")),
    ], className="screen studio-shell")


def layout_studio_data_frame(draft, stage, children):
    base = f"/studio/{draft['draft_id']}"
    substeps = (("Query (optional)", "query"), ("Test query", "query#studio-query-result"), ("Input file", "input"),
                ("Definition", "definition"), ("Data index", "index"))
    tabs = []
    for title, name in substeps:
        tabs.append(html.A(title, href=f"{base}/{name}", className="studio-data-tab",
                           **{"aria-current": "step" if stage == name else "false"}))
    if draft["draft_id"] == "repeat-contacts":
        children = html.Section([
            html.H3("Repeat contacts example"),
            html.P("Create your own draft to choose a CSV and build a definition and data index."),
            dcc.Link("Studio drafts", href="/studio#studio-home-new"),
        ], className="studio-panel studio-stack")
    return [
        dcc.Link(draft["title"], href=base),
        layout_studio_map(draft, current="definition" if stage == "input" else stage, compact=True),
        html.Header([
            html.H2("Data: definition and index"),
            html.P("Pick the input file, describe its columns and add it to the data index."),
        ], className="studio-stage-heading"),
        html.Nav(tabs, className="studio-data-tabs", **{"aria-label": "Data steps"}),
        children,
        html.Nav(dcc.Link("Back to draft", href=base), className="studio-next", **{"aria-label": "Stage navigation"}),
    ]


def layout_studio_data_panel(title, children, *, style=None, component_id=None):
    kwargs = {"style": style} if style else {}
    if component_id:
        kwargs["id"] = component_id
    return html.Section([html.H3(title), *children], className="studio-panel studio-stack", **kwargs)
