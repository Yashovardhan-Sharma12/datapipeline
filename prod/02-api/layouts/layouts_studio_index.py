# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from dash import dcc, html

from layouts.layouts_studio_data import layout_studio_data_frame, layout_studio_data_page, layout_studio_data_panel

# ----------------------------------------------------------------------------------------------------------------------
#%% Layouts


def layout_studio_index(draft_id=None, **kwargs):
    return layout_studio_data_page(draft_id, "index")


def layout_studio_index_body(draft, message, sources, sources_error):
    if not draft:
        return html.P(message or "", role="status")
    if draft["draft_id"] == "repeat-contacts":
        return layout_studio_data_frame(draft, "index", None)
    definition = draft["items"].get("definition")
    if not definition or draft["stages"].get("definition") != "done":
        link = dcc.Link("Open the definition", href=f"/studio/{draft['draft_id']}/definition")
        return layout_studio_data_frame(draft, "index", layout_studio_data_panel("Save the definition first", [link]))
    source = draft["items"]["input"]
    index = draft["items"].get("index", {})
    spec = index.get("spec", {})
    own = [row["column_name"] for row in definition["spec"]["rows"]
           if row["use_flag"] and row["column_type"] == "Source"]
    ask = layout_studio_data_panel("Ask", [
        html.P("Save one row to the data index and check that all sources load in the sandbox."),
        dcc.Store(id="studio-index-merge-lookup", data={"own": own, "targets": sources}),
        html.Label("Merge source (optional)", htmlFor="studio-index-merge-source"),
        dcc.Dropdown(id="studio-index-merge-source", options=sorted(sources), value=spec.get("merge_data_id")),
        html.P(sources_error, role="status") if sources_error else None,
        html.Label("Join keys", htmlFor="studio-index-merge-keys"),
        dcc.Dropdown(id="studio-index-merge-keys", multi=True, value=spec.get("merge_on_list", [])),
        html.Label("Columns to add", htmlFor="studio-index-merge-columns"),
        dcc.Dropdown(id="studio-index-merge-columns", multi=True, value=spec.get("merge_columns_list", [])),
        html.Label("Join type", htmlFor="studio-index-merge-how"),
        dcc.Dropdown(id="studio-index-merge-how", options=[
            {"label": name.title(), "value": name} for name in ("left", "inner", "right", "outer")
        ], value=spec.get("merge_how") or "left", clearable=False),
        html.Label("Notes", htmlFor="studio-index-notes"),
        dcc.Textarea(id="studio-index-notes", value=spec.get("notes"), maxLength=1000),
        html.Button("Check and save index", id="studio-index-save", className="studio-action"),
        dcc.Loading(html.Div(id="studio-index-status", role="status")),
    ])
    see = layout_studio_data_panel("data-INDEX.xlsx", [
        html.Dl([
            html.Dt("Data ID"), html.Dd(definition["data_id"]),
            html.Dt("Data location"), html.Dd(source["filename"]),
            html.Dt("Definition location"), html.Dd(definition["path"].split("/")[-1]),
        ], className="studio-index-preview"),
        html.P(f"All {index['check']['sources_loaded']} enabled sources loaded.") if
        index.get("check") and draft["stages"].get("index") == "done" else
        html.P("The full engine check runs when you save this row."),
    ])
    return layout_studio_data_frame(draft, "index", html.Div([ask, see], className="studio-data-work"))
