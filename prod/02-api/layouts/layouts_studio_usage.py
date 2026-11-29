# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from dash import dcc, html

# ----------------------------------------------------------------------------------------------------------------------
#%% Layouts

recipe_names = {"plan": "Plan", "query": "SQL drafting", "columns": "Definitions", "data_process": "Data process",
                "chart": "Chart", "insight": "Insight", "placement": "Placement", "explain_failure": "Failure explanation"}
usage_fields = (("requests", "Requests"), ("accepted", "Validated"), ("fallback", "Manual form"), ("edited", "Edited"),
                ("discarded", "Discarded"), ("cache_hits", "Cache hits"), ("tokens", "Tokens reported"), ("average_ms", "Avg. ms"))


def layout_studio_usage():
    return html.Section([
        dcc.Link("Back to Studio", href="/studio"),
        html.H2("Recipe usage and outcomes"),
        html.Label("Date range", htmlFor="studio-usage-days"),
        dcc.Dropdown(id="studio-usage-days", options=[{"label": f"Last {days} days", "value": days} for days in (7, 30, 90)],
                     value=30, clearable=False),
        html.P("Validated counts suggestions that passed Studio’s checks. Manual form counts fallback requests. Edited and Discarded record Home plan reviews."),
        dcc.Loading(html.Div(id="studio-usage-body", role="status")),
    ], className="screen studio-shell studio-stack")


def layout_studio_usage_table(rows):
    if not rows:
        return html.P("No recipe requests for this name and date range.")
    return html.Div(html.Table([
        html.Thead(html.Tr([html.Th(label, scope="col") for label in ("Recipe", *(label for _, label in usage_fields))])),
        html.Tbody([html.Tr([html.Th(recipe_names[row["recipe"]], scope="row"),
                             *[html.Td(f"{row[key]:,}") for key, _ in usage_fields]]) for row in rows]),
    ]), className="studio-query-table")
