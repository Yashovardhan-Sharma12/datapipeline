# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from dash import ALL, Input, Output, State, callback, ctx, no_update
from dash.exceptions import PreventUpdate

from functions.functions_studio_ui import (
    func_studio_ui_drafts, func_studio_ui_item, func_studio_ui_plan, func_studio_ui_plan_draft, func_studio_ui_preview,
    func_studio_ui_plan_review, func_studio_ui_projects, func_studio_ui_search,
)
from layouts.layouts_studio_home import layout_studio_home_detail, layout_studio_home_drafts, layout_studio_home_preview, starters
from functions.functions_studio_ui_data import func_studio_ui_data_create

# ----------------------------------------------------------------------------------------------------------------------
#%% Callbacks Definitions


@callback(Output("studio-home-drafts", "children"), Output("studio-home-drafts-status", "children"),
          Input("ui-store-user-name", "data"))
def callback_studio_home_drafts(run_by):
    drafts, message = func_studio_ui_drafts(run_by)
    return layout_studio_home_drafts(drafts), message


@callback(Output("studio-library-project", "options"), Output("studio-library-project", "value"),
          Output("studio-library-status", "children"), Output("studio-home-project", "options"),
          Output("studio-home-project", "value"), Input("studio-library", "id"))
def callback_studio_home_projects(_):
    projects, selected, message = func_studio_ui_projects()
    return projects, selected, message, projects, selected


@callback(Output("studio-home-nav", "href"), Output("studio-home-create-status", "children"),
          Input("studio-home-create", "n_clicks"), State("ui-store-user-name", "data"),
          State("studio-home-title", "value"), State("studio-home-project", "value"),
          State("studio-home-brief", "value"), State("studio-home-plan-context", "data"),
          State("studio-home-plan-rows", "data"), prevent_initial_call=True)
def callback_studio_home_create(clicks, run_by, title, project, brief, context, rows):
    if not clicks:
        return no_update, no_update
    try:
        plan = func_studio_ui_plan_draft(context, project, brief, rows)
    except ValueError as exc:
        return no_update, str(exc)
    href, message = func_studio_ui_data_create(run_by, title, project, brief, plan)
    if href:
        func_studio_ui_plan_review(run_by, context, "edited", plan)
    return href or no_update, message


@callback(
    Output("studio-home-plan-context", "data"), Output("studio-home-plan-rows", "data"),
    Output("studio-home-plan-status", "children"), Output("studio-home-plan-review", "hidden"),
    Output("studio-home-title", "value"), Output("studio-home-brief", "value"),
    Input("studio-home-plan", "n_clicks"), Input("studio-home-plan-clear", "n_clicks"),
    Input({"type": "studio-home-starter", "name": ALL}, "n_clicks"),
    State("ui-store-user-name", "data"), State("studio-home-project", "value"),
    State("studio-home-brief", "value"), State("studio-home-title", "value"),
    State("studio-home-plan-context", "data"), prevent_initial_call=True,
    running=[(Output("studio-home-plan", "disabled"), True, False)],
)
def callback_studio_home_plan(clicks, clear, starter_clicks, run_by, project, brief, title, context):
    trigger = ctx.triggered_id
    if isinstance(trigger, dict) and any(starter_clicks):
        return None, [], "", True, no_update, starters[trigger["name"]][1]
    if trigger == "studio-home-plan-clear" and clear:
        func_studio_ui_plan_review(run_by, context, "discarded")
        return None, [], "", True, no_update, no_update
    if trigger != "studio-home-plan" or not clicks:
        raise PreventUpdate
    plan, message = func_studio_ui_plan(run_by, project, brief)
    if not plan:
        return no_update, no_update, message, no_update, no_update, no_update
    return ({"project": project, "brief": brief.strip(), "version": plan.get("version"), "run_by": run_by,
             "steps": plan["steps"]}, plan["steps"], message, False,
            title or brief.strip().rstrip(".")[:100], no_update)


@callback(Output("studio-library-item", "options"), Output("studio-library-item", "value"),
          Output("studio-library-search-status", "children"), Input("studio-library-project", "value"),
          Input("studio-library-query", "value"), Input("studio-library-kind", "value"),
          State("studio-library-item", "value"))
def callback_studio_home_search(project, query, kind, selected):
    return func_studio_ui_search(project, query, kind, selected)


@callback(Output("studio-library-detail", "children"), Output("studio-library-preview", "disabled"),
          Input("studio-library-project", "value"), Input("studio-library-item", "value"))
def callback_studio_home_item(project, key):
    item, message = func_studio_ui_item(project, key)
    return layout_studio_home_detail(item, message), not item or item["kind"] not in {"process", "insight"}


@callback(Output("studio-library-output", "children"), Input("studio-library-preview", "n_clicks"),
          Input("studio-library-item", "value"), Input("studio-library-project", "value"))
def callback_studio_home_preview(clicks, key, project):
    if not clicks or ctx.triggered_id != "studio-library-preview":
        return None
    return layout_studio_home_preview(*func_studio_ui_preview(project, key))
