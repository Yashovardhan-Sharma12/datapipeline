# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from dash import dash_table, dcc, html

from functions.functions_studio_ui_logic import func_studio_ui_logic_process_defaults
from layouts.layouts_studio_data import layout_studio_data_page, layout_studio_data_panel
from layouts.layouts_studio_logic import layout_studio_logic_audience, layout_studio_logic_frame

# ----------------------------------------------------------------------------------------------------------------------
#%% Layouts


def layout_studio_process(draft_id=None, **kwargs):
    return layout_studio_data_page(draft_id, "process")


def layout_studio_process_table(name, fields, data):
    return dash_table.DataTable(
        id=f"studio-process-{name}", columns=[{"id": key, "name": label, **({"presentation": "dropdown"} if dropdown else {})}
                                               for label, key, dropdown in fields], data=data, editable=True,
        row_deletable=True, style_table={"width": "100%", "maxWidth": "100%"},
        style_cell={"minWidth": "0", "whiteSpace": "normal", "textAlign": "left", "overflowWrap": "anywhere"},
        style_header={"fontWeight": "bold", "backgroundColor": "#edf5fb"},
    )


def layout_studio_process_body(draft, message, context):
    if not draft:
        return html.P(message or "", role="status")
    heading = "Process"
    description = "Choose the source, metric and level. Preview the numbers before saving."
    if draft["draft_id"] == "repeat-contacts":
        return layout_studio_logic_frame(draft, "process", heading, description, None)
    if not context:
        return layout_studio_logic_frame(draft, "process", heading, description, html.P(message, role="status"))
    form = func_studio_ui_logic_process_defaults(draft, context)
    fields = [
        ("Source", "source", dcc.Dropdown(id="studio-process-source", options=sorted(context["sources"]), value=form["data_id"])),
        ("Metric", "metrics", dcc.Dropdown(id="studio-process-metrics", multi=True, value=form["metrics"])),
        ("Level", "groups", dcc.Dropdown(id="studio-process-groups", multi=True, value=form["groups"], placeholder="Overall")),
        ("Period", "period", dcc.Dropdown(id="studio-process-period", placeholder="All available rows")),
    ]
    ask = layout_studio_data_panel("Ask", [
        dcc.Store(id="studio-process-context", data=context),
        dcc.Store(id="studio-process-revision", data=draft["updated_at"]),
        *layout_studio_logic_audience("process", context, draft),
        html.Label("Describe it", htmlFor="studio-process-brief"),
        dcc.Textarea(id="studio-process-brief", value=draft.get("request"), maxLength=2000),
        html.Button("Fill in the answers", id="studio-process-ai", className="studio-outline-button"),
        html.P(id="studio-process-ai-status", role="status"),
        html.Details([html.Summary("What AI looked at"),
                      html.P("The selected source’s column metadata, available profile figures, Library examples and your description.")]),
        html.Label("Reuse a Library process (optional)", htmlFor="studio-process-reuse"),
        dcc.Dropdown(id="studio-process-reuse", value=form["reuse_id"], options=sorted(
            key for key, value in context["processes"].items() if value["origin"] == "library"
        ), placeholder="Build a new process"),
        html.Label("Process ID", htmlFor="studio-process-item"),
        dcc.Input(id="studio-process-item", value=form["item_id"], maxLength=100),
        *[html.Div([html.Label(label, htmlFor=f"studio-process-{name}"), control], className="studio-logic-field")
          for label, name, control in fields],
        html.Details([
            html.Summary("Filters, output and sort"),
            html.Div([
                html.Label("Before aggregation", htmlFor="studio-process-before"),
                dcc.Textarea(id="studio-process-before", value=form["before"], maxLength=2000,
                             placeholder="business_area != 'Whoosh'"),
                html.Label("After aggregation", htmlFor="studio-process-after"),
                dcc.Textarea(id="studio-process-after", value=form["after"], maxLength=2000),
                html.Label("Output columns", htmlFor="studio-process-outputs"),
                dcc.Dropdown(id="studio-process-outputs", multi=True, value=form["outputs"], placeholder="All selected fields"),
                html.Label("Row limit", htmlFor="studio-process-limit"),
                dcc.Input(id="studio-process-limit", type="number", min=1, step=1, value=form["limit"]),
                dcc.Checklist(id="studio-process-global", options=[
                    {"label": "Apply content filters", "value": "include"}
                ], value=form["global"]),
                html.H4("Sort order"),
                layout_studio_process_table("sort", [("Column", "column", True), ("Direction", "direction", True)], form["sort"]),
                html.Button("Add sort column", id="studio-process-sort-add", className="studio-outline-button"),
            ], className="studio-stack"),
        ]),
        html.Details([
            html.Summary("Values for sentences"),
            html.Div([
                layout_studio_process_table("evals", [("Value ID", "item_id", False), ("Template", "template_id", True),
                                                     ("Column", "column", True)], form["values"]),
                html.Button("Add value", id="studio-process-value-add", className="studio-outline-button"),
            ], className="studio-stack"),
        ]),
        html.Div([
            html.Button("Build and test", id="studio-process-preview", className="studio-outline-button"),
            html.Button("Save process", id="studio-process-save", className="studio-action"),
        ], className="studio-logic-actions"),
        dcc.Loading(html.Div(id="studio-process-status")),
    ])
    see = layout_studio_data_panel("See", [dcc.Loading(html.Div(id="studio-process-result"))])
    return layout_studio_logic_frame(draft, "process", heading, description, html.Div([ask, see], className="studio-data-work"))
