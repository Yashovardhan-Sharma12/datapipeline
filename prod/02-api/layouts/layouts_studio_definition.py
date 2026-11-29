# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from dash import dash_table, dcc, html

from functions.functions_studio_ui_data import func_studio_ui_data_definition_rows
from layouts.layouts_studio_data import layout_studio_data_frame, layout_studio_data_page, layout_studio_data_panel

# ----------------------------------------------------------------------------------------------------------------------
#%% Configure

definition_columns = (
    ("Column", "column_name"), ("Use", "use_flag"), ("Column type", "column_type"), ("Data type", "data_type"),
    ("Total", "aggregation_method"), ("Calculate", "calculation_method"),
    ("Expression", "calculation_expression"), ("Display name", "display_name"), ("Format", "style_format"),
    ("Color direction", "style_color"),
)
definition_dropdowns = {
    "use_flag": (("Yes", "yes"), ("No", "no")),
    "data_type": (("Dimension", "Dimension"), ("Measure", "Measure")),
    "aggregation_method": (("None", ""), *((name, name) for name in (
        "sum", "mean", "median", "min", "max", "count", "nunique", "first", "last",
    ))),
    "calculation_method": (("None", ""), ("Before aggregation", "Pre-aggregation"),
                           ("After aggregation", "Post-aggregation")),
    "style_format": (("Text", ""), ("Whole number", "{:,.0f}"), ("Decimal", "{:,.1f}"),
                     ("Percentage", "{:,.1%}"), ("Percentage change", "[>0]+{:,.1%};[<0]-{:,.1%};-")),
    "style_color": (("None", ""), ("Higher is better", "[>0]blue;[<0]red;grey"),
                    ("Lower is better", "[>0]red;[<0]blue;grey")),
}

# ----------------------------------------------------------------------------------------------------------------------
#%% Layouts


def layout_studio_definition(draft_id=None, **kwargs):
    return layout_studio_data_page(draft_id, "definition")


def layout_studio_definition_editor(draft, source):
    rows = func_studio_ui_data_definition_rows(draft)
    fields = [{"name": label, "id": key, "editable": key != "column_type",
               **({"presentation": "dropdown"} if key in definition_dropdowns else {})}
              for label, key in definition_columns]
    return [
        html.P(f"{source['profile']['rows']:,} CSV rows · {len(source['profile']['columns'])} source columns"),
        dash_table.DataTable(
            id="studio-definition-rows", columns=fields, data=rows, editable=True, row_selectable="single",
            selected_rows=[], page_size=15, dropdown={
                key: {"options": [{"label": label, "value": value} for label, value in choices]}
                for key, choices in definition_dropdowns.items()
            }, style_table={"overflowX": "auto", "maxWidth": "100%"},
            style_cell={"minWidth": "125px", "maxWidth": "240px", "textAlign": "left", "whiteSpace": "normal"},
            style_header={"fontWeight": "bold", "backgroundColor": "#edf5fb"},
        ),
        html.Details([
            html.Summary("CSV profile"),
            html.Ul([
                html.Li(f"{column['name']} · {column['distinct']:,} distinct"
                        + (f" · {column['minimum']:g} to {column['maximum']:g}" if "minimum" in column else ""))
                for column in source["profile"]["columns"]
            ]),
        ]),
    ]


def layout_studio_definition_body(draft, message):
    if not draft:
        return html.P(message or "", role="status")
    if draft["draft_id"] == "repeat-contacts":
        return layout_studio_data_frame(draft, "definition", None)
    source = draft["items"].get("input")
    if not source:
        link = dcc.Link("Choose an input file", href=f"/studio/{draft['draft_id']}/input")
        return layout_studio_data_frame(draft, "definition", layout_studio_data_panel("Input file", [link]))
    saved = draft["items"].get("definition")
    data_id = saved["data_id"] if saved else source["data_id_hint"]
    ask = layout_studio_data_panel("Ask", [
        html.Label("Data ID", htmlFor="studio-definition-data-id"),
        dcc.Input(id="studio-definition-data-id", value=data_id, maxLength=100, readOnly=bool(saved)),
        html.P("Studio fills in types and totals from the CSV. Edit the rows and add calculations as needed."),
        html.Button("Draft with AI", id="studio-definition-suggest", className="studio-outline-button"),
        html.Details([html.Summary("What AI looked at"),
                      html.P("Column names, types, formats, profile figures, house-style examples and the draft brief.")]),
        html.Button("Add a calculated column", id="studio-definition-add", className="studio-outline-button"),
        html.Button("Undo selected suggestion", id="studio-definition-undo", className="studio-outline-button"),
        dcc.Store(id="studio-definition-ai"),
        dcc.Loading(html.P(id="studio-definition-suggestions-status", role="status")),
        html.Button("Save definition", id="studio-definition-save", className="studio-action"),
        dcc.Loading(html.P(id="studio-definition-status", role="status")),
    ])
    see = layout_studio_data_panel("See", [
        html.Code(f"{data_id}-DEFINITION.xlsx"),
        *layout_studio_definition_editor(draft, source),
    ])
    return layout_studio_data_frame(draft, "definition", html.Div([ask, see], className="studio-data-work"))
