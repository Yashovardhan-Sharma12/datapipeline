# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from dash import dcc, html

from functions.functions_studio_ui_logic import chart_roles, chart_templates, func_studio_ui_logic_chart_defaults
from layouts.layouts_studio_data import layout_studio_data_page, layout_studio_data_panel
from layouts.layouts_studio_logic import layout_studio_logic_audience, layout_studio_logic_frame

# ----------------------------------------------------------------------------------------------------------------------
#%% Layouts


def layout_studio_chart(draft_id=None, **kwargs):
    return layout_studio_data_page(draft_id, "chart")


def layout_studio_chart_body(draft, message, context):
    if not draft:
        return html.P(message or "", role="status")
    heading = "Chart"
    description = "Choose a layout and map it to the columns from a ContentGen process."
    if draft["draft_id"] == "repeat-contacts":
        return layout_studio_logic_frame(draft, "chart", heading, description, None)
    if not context:
        return layout_studio_logic_frame(draft, "chart", heading, description, html.P(message, role="status"))
    form = func_studio_ui_logic_chart_defaults(draft, context)
    ask = layout_studio_data_panel("Ask", [
        dcc.Store(id="studio-chart-context", data=context),
        dcc.Store(id="studio-chart-revision", data=draft["updated_at"]),
        *layout_studio_logic_audience("chart", context, draft),
        html.Label("Data process", htmlFor="studio-chart-source"),
        dcc.Dropdown(id="studio-chart-source", options=sorted(context["processes"], key=lambda key: (
            context["processes"][key]["origin"] != "draft", key)), value=form["process"]),
        html.Label("Describe the chart", htmlFor="studio-chart-brief"),
        dcc.Textarea(id="studio-chart-brief", value=draft.get("request"), maxLength=2000),
        html.Button("Suggest a layout", id="studio-chart-ai", className="studio-outline-button"),
        html.P(id="studio-chart-ai-status", role="status"),
        html.Details([html.Summary("What AI looked at"),
                      html.P("The selected process’s output columns, template examples and your description.")]),
        html.Fieldset([
            html.Legend("Layout"),
            dcc.RadioItems(id="studio-chart-template", value=form["template"], options=[
                {"label": label, "value": key} for key, (label, _) in chart_templates.items()
            ], className="studio-choice studio-chart-templates"),
        ]),
        *[html.Div([
            html.Label(id=f"studio-chart-{role}-label", htmlFor=f"studio-chart-{role}"),
            dcc.Dropdown(id=f"studio-chart-{role}", value=form["mapping"].get(role)),
        ], id=f"studio-chart-{role}-field", className="studio-logic-field") for role in chart_roles],
        html.Label("Title", htmlFor="studio-chart-title"),
        dcc.Input(id="studio-chart-title", value=form["title"], maxLength=160),
        html.Label("Chart ID", htmlFor="studio-chart-item"),
        dcc.Input(id="studio-chart-item", value=form["item_id"], maxLength=100),
        html.Div([
            html.Button("Preview chart", id="studio-chart-preview", className="studio-outline-button"),
            html.Button("Save chart", id="studio-chart-save", className="studio-action"),
        ], className="studio-logic-actions"),
        dcc.Loading(html.Div(id="studio-chart-status")),
    ])
    see = layout_studio_data_panel("Preview", [dcc.Loading(html.Div(id="studio-chart-result"))])
    return layout_studio_logic_frame(draft, "chart", heading, description, html.Div([ask, see], className="studio-data-work"))
