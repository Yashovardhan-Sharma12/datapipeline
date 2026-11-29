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

query_buttons = (("suggest", "Draft the SQL"), ("test", "Run rollback test"), ("use", "Use as input file"),
                 ("pr", "Open Dev query pull request"), ("merge", "Check query merge"))


def layout_studio_query(draft_id=None, **_kwargs):
    return layout_studio_data_page(draft_id, "query")


def layout_studio_query_body(draft, context, message):
    if not draft:
        return html.P(message, role="status")
    if not context:
        return layout_studio_data_frame(draft, "query", html.P(message, role="status"))
    tested = context["tested"] or {}
    actions = {key: html.Button(label, id=f"studio-query-{key}",
                                disabled=key in {"use", "pr", "merge"}, className="studio-outline-button")
               for key, label in query_buttons}
    ask = layout_studio_data_panel("Ask", [
        html.Label("Source", htmlFor="studio-query-source"),
        dcc.Dropdown(id="studio-query-source", options=[{"label": "Customer", "value": "customer"},
                                                       {"label": "Colleague", "value": "colleague"}],
                     value=tested.get("source", "customer"), clearable=False),
        html.Label("Catalogue tables", htmlFor="studio-query-tables"),
        dcc.Dropdown(id="studio-query-tables", multi=True, value=tested.get("tables", []),
                     placeholder="Choose the tables to query"),
        html.P(id="studio-query-catalogue-note", role="status"),
        html.Label("SQL filename", htmlFor="studio-query-filename"),
        dcc.Input(id="studio-query-filename", value=tested.get("filename", ""), placeholder="weekly_contacts.sql", maxLength=84),
        html.Label("What should the query return?", htmlFor="studio-query-brief"),
        dcc.Textarea(id="studio-query-brief", maxLength=2000, value=draft.get("request", "")),
        html.Label("One row per", htmlFor="studio-query-grain"),
        dcc.Input(id="studio-query-grain", maxLength=160, placeholder="For example, week and business area"),
        actions["suggest"],
        dcc.Link("Choose an existing CSV", href=f"/studio/{draft['draft_id']}/input"),
    ])
    see = layout_studio_data_panel("SQL and test result", [
        html.Label("Read-only SQL", htmlFor="studio-query-editor"),
        dcc.Textarea(id="studio-query-editor", className="studio-query-editor", value=tested.get("sql", ""),
                     maxLength=32000, spellCheck=False),
        html.P("The Dev database test rolls back its transaction. Use a complete result to start a definition."),
        actions["test"],
        dcc.Loading(html.Div(id="studio-query-note", role="status")),
        html.Div(id="studio-query-result"),
        html.Div([actions[key] for key in ("use", "pr", "merge")], className="studio-logic-actions"),
        html.Div(id="studio-query-publication"),
    ])
    return layout_studio_data_frame(draft, "query", html.Div([
        dcc.Store(id="studio-query-context", data=context),
        html.Div([ask, see], className="studio-data-work"),
    ]))


def layout_studio_query_result(result):
    if not result:
        return None
    if result["status"] == "error":
        error = result.get("error", {})
        line = f"Line {error['line_number']}. " if error.get("line_number") else ""
        return html.P(line + error.get("message", "The rollback test failed."), role="status")
    count = f"At least {result['row_count']} rows" if result.get("truncated") else f"{result['row_count']} rows"
    return [html.P(f"{count} · {result['duration_seconds']:g} s · Rolled back", role="status"),
            html.P("The result exceeds the snapshot limit. Use a pipeline CSV for the full result.") if result.get("truncated") else None,
            html.P("Showing the first 25 rows.") if result.get("display_truncated") else None,
            html.Div(html.Table([
                html.Thead(html.Tr([html.Th(column, scope="col") for column in result["columns"]])),
                html.Tbody([html.Tr([html.Td(cell) for cell in row]) for row in result["rows"]]),
            ]), className="studio-query-table") if result["columns"] else None]


def layout_studio_query_publication(context):
    if not (publication := context["publication"]):
        return None
    pull = publication.get("pull_request")
    message = {"open": "Waiting for review and merge.", "merged": "Waiting for the Dev checkout.",
               "synced": "The reviewed query is in the Dev checkout.", "closed": "The Dev query pull request was closed."}
    return [html.A(f"Dev query pull request #{pull['number']}" if pull else "Open the pull request in GitHub",
                   href=pull["url"] if pull else publication["create_url"], target="_blank", rel="noopener noreferrer"),
            html.P(message[context["merge_state"]], role="status")]
