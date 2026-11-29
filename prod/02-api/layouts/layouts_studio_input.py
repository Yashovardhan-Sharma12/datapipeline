# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from dash import dcc, html

from config import STUDIO_CSV_MAX_BYTES
from layouts.layouts_studio_data import layout_studio_data_frame, layout_studio_data_page, layout_studio_data_panel

# ----------------------------------------------------------------------------------------------------------------------
#%% Layouts


def layout_studio_input(draft_id=None, **kwargs):
    return layout_studio_data_page(draft_id, "input")


def layout_studio_input_body(draft, message):
    if not draft:
        return html.P(message or "", role="status")
    if draft["draft_id"] == "repeat-contacts":
        return layout_studio_data_frame(draft, "input", None)
    source = draft["items"].get("input")
    selected_mode = "upload" if source and source["provenance"] == "upload" else "pipeline"
    env = source["provenance"] if source and source["provenance"] in {"dev", "prod"} else "dev"
    ask = layout_studio_data_panel("Ask", [
        html.Fieldset([
            html.Legend("Where does the data come from?"),
            dcc.RadioItems(id="studio-input-mode", options=[
                {"label": "A file the pipeline already makes", "value": "pipeline"},
                {"label": "A CSV I upload", "value": "upload"},
            ], value=selected_mode, className="studio-choice"),
        ]),
        html.Div([
            html.Label("Pipeline environment", htmlFor="studio-input-environment"),
            dcc.Dropdown(id="studio-input-environment", options=[
                {"label": "Dev", "value": "dev"}, {"label": "Prod", "value": "prod"},
            ], value=env, clearable=False),
            html.Label("Output file", htmlFor="studio-input-file"),
            dcc.Dropdown(id="studio-input-file", placeholder="Choose a CSV"),
            html.P(id="studio-input-files-status", role="status"),
        ], id="studio-input-pipeline", className="studio-stack"),
        html.Div([
            dcc.Upload(id="studio-input-upload", accept=".csv,text/csv", max_size=STUDIO_CSV_MAX_BYTES,
                       children=html.Button("Choose a CSV", type="button", className="studio-outline-button")),
            html.P(id="studio-input-upload-name", role="status"),
        ], id="studio-input-upload-panel", className="studio-stack", style={"display": "none"}),
        html.Button("Use input file", id="studio-input-use", className="studio-action"),
        dcc.Link("Use an optional query instead", href=f"/studio/{draft['draft_id']}/query"),
        dcc.Loading(html.P(id="studio-input-status", role="status")),
    ])
    details = [html.P("Studio profiles the CSV when you choose it.")]
    if source:
        details = [
            html.Code(source["filename"]),
            html.P("From the rollback test in this draft.") if source["provenance"] == "query" else None,
            html.P("This upload is available for sandbox tests. Choose a Dev pipeline CSV and retest before release.")
            if source["provenance"] == "upload" else None,
            html.P(f"{source['profile']['rows']:,} rows · {len(source['profile']['columns'])} columns"),
        ]
    see = layout_studio_data_panel("Where the data lands", details)
    return layout_studio_data_frame(draft, "input", html.Div([ask, see], className="studio-data-work"))
