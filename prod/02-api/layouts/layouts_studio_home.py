# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
import json

from dash import dash_table, dcc, html

from functions.functions_studio_ui import studio_example, studio_stages

# ----------------------------------------------------------------------------------------------------------------------
#%% Layouts

starters = {
    "insight": ("An insight from existing data", "A weekly insight on GHS refunds by reason, using existing data."),
    "data": ("A new data source", "Add weekly complaints by business area and channel."),
    "chart": ("A chart for an insight", "A 13-week trend chart of Clubcard NPS for the Customer Experience insight."),
    "placement": ("Rearrange a section", "Move the quality refunds insight above the top drivers of refunds."),
}


def layout_studio_home():
    return html.Div([
        dcc.Location(id="studio-home-nav", refresh=True),
        dcc.Store(id="studio-home-plan-context"),
        html.Section([
            html.H2("What do you want to add to the pack?"),
            html.Label("Project", htmlFor="studio-home-project"),
            dcc.Dropdown(id="studio-home-project", clearable=False),
            html.Label("Describe what to add", htmlFor="studio-home-brief"),
            dcc.Textarea(id="studio-home-brief", maxLength=2000, placeholder=studio_example["request"]),
            html.Button("Plan it", id="studio-home-plan", className="studio-action"),
            html.P(id="studio-home-plan-status", role="status"),
            html.Div([
                *[html.Button(label, id={"type": "studio-home-starter", "name": key}, n_clicks=0,
                              className="studio-outline-button") for key, (label, _) in starters.items()],
                dcc.Link("Open example draft", href="/studio/repeat-contacts", className="studio-outline-button"),
                dcc.Link("Recipe usage", href="/studio/usage", className="studio-outline-button"),
            ], className="studio-logic-actions"),
        ], className="studio-hero"),
        html.Section([
            html.H3("Your drafts"),
            html.Div(id="studio-home-drafts", className="studio-drafts"),
            html.P(id="studio-home-drafts-status", role="status"),
        ], className="studio-stack"),
        html.Section([
            html.H3("New draft"),
            html.Label("Draft title", htmlFor="studio-home-title"),
            dcc.Input(id="studio-home-title", maxLength=120),
            html.Div([
                html.H4("Review the plan"),
                dash_table.DataTable(
                    id="studio-home-plan-rows", data=[], editable=True,
                    columns=[{"id": "stage", "name": "Stage", "editable": False},
                             {"id": "action", "name": "Build or reuse", "presentation": "dropdown"},
                             {"id": "item_id", "name": "Library item ID"},
                             {"id": "summary", "name": "Summary"}],
                    dropdown={"action": {"options": [{"label": "Build", "value": "new"},
                                                      {"label": "Reuse", "value": "reuse"}]}},
                    style_table={"overflowX": "auto"},
                    style_cell={"minWidth": 105, "maxWidth": 240, "whiteSpace": "normal", "textAlign": "left"},
                ),
                html.Button("Clear plan", id="studio-home-plan-clear", className="studio-outline-button"),
            ], id="studio-home-plan-review", hidden=True, className="studio-stack"),
            html.Button("Create draft", id="studio-home-create", className="studio-action"),
            html.P(id="studio-home-create-status", role="status"),
        ], id="studio-home-new", className="studio-panel studio-stack"),
        html.Section([
            html.Div([html.H3("Library"), html.P("Explore existing data sources, columns, processes and insights in dev.")]),
            html.Div([
                html.Div([html.Label("Project", htmlFor="studio-library-project"),
                          dcc.Dropdown(id="studio-library-project", clearable=False)]),
                html.Div([html.Label("Search the Library", htmlFor="studio-library-query"),
                          dcc.Input(id="studio-library-query", type="search", debounce=True, placeholder="Try CSAT")]),
                html.Div([html.Label("Item type", htmlFor="studio-library-kind"),
                          dcc.Dropdown(id="studio-library-kind", options=[
                              {"label": label, "value": key} for key, label in (
                                  ("data", "Data sources"), ("definition", "Definitions"), ("column", "Columns"),
                                  ("process", "Processes and evals"), ("insight", "Insights"), ("content", "Content processes"),
                                  ("placement", "Placements"),
                              )
                          ], placeholder="All items")]),
            ], className="studio-library-controls"),
            html.P(id="studio-library-status", role="status"),
            html.Label("Matching items", htmlFor="studio-library-item"),
            dcc.Dropdown(id="studio-library-item", placeholder="Choose an item to see its dependencies"),
            html.P(id="studio-library-search-status", role="status"),
            dcc.Loading(html.Div(id="studio-library-detail")),
            html.Button("Run preview", id="studio-library-preview", disabled=True, className="studio-action"),
            dcc.Loading(html.Div(id="studio-library-output", role="status")),
        ], className="studio-panel studio-stack", id="studio-library"),
    ], className="screen studio-shell")


def layout_studio_home_drafts(drafts):
    return [
        dcc.Link([
            html.Strong(draft["title"]),
            html.Div([html.Span(className="studio-mini-" + draft.get("stages", {}).get(stage, "todo"))
                      for stage, *_ in studio_stages], className="studio-minimap", **{"aria-hidden": "true"}),
            html.Span("Example draft" if draft["draft_id"] == "repeat-contacts" else f"Dev / {draft['project']}"),
        ], href=f"/studio/{draft['draft_id']}", className="studio-draft-card")
        for draft in drafts
    ]


def layout_studio_home_detail(item, message):
    if not item:
        return html.P(message, role="status") if message else None
    return html.Div([
        html.H4(item.get("label", item["item_id"])),
        html.P(item.get("description")) if item.get("description") else None,
        html.Code(item["path"]),
        *[html.Details([html.Summary(title), html.Ul([html.Li(value) for value in item[key]])])
          for key, title in (("uses", "Uses"), ("used_by", "Used by"), ("impact", "Affected content processes"),
                             ("warnings", "Warnings")) if item.get(key)],
    ], className="studio-stack")


def layout_studio_home_preview(result, messages):
    if messages:
        return html.Pre("\n".join(messages), className="studio-output")
    if result is None:
        return None
    if isinstance(result, dict) and "text" in result:
        return html.Pre(result["text"], className="studio-output")
    if isinstance(result, dict) and "layout" in result and "data" in result:
        return dcc.Graph(figure=result, config={"displayModeBar": False, "responsive": True})
    if isinstance(result, dict) and {"columns", "rows"} <= result.keys():
        return html.Div(html.Table([
            html.Thead(html.Tr([html.Th(column, scope="col") for column in result["columns"]])),
            html.Tbody([html.Tr([html.Td(value) for value in row]) for row in result["rows"]]),
        ]), className="studio-table", tabIndex=0, **{"aria-label": "Preview table"})
    return html.Pre(json.dumps(result, ensure_ascii=False, indent=2), className="studio-output")
