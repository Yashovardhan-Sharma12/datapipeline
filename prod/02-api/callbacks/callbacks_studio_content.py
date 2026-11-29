# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from dash import ALL, Input, Output, State, callback, ctx, no_update
from dash.exceptions import PreventUpdate

from functions.functions_api_client import ApiClientError
from functions.functions_studio_client import func_studio_client_action, func_studio_client_recipe, func_studio_client_story
from functions.functions_studio_ui import func_studio_ui_draft_state
from layouts.layouts_studio_content import (
    func_studio_content_label, layout_studio_content_body, layout_studio_content_outline, layout_studio_content_review,
)
from layouts.layouts_studio_logic import layout_studio_logic_status
from layouts.layouts_studio_map import layout_studio_map

# ----------------------------------------------------------------------------------------------------------------------
#%% Callbacks Definitions


@callback(Output("studio-content-body", "children"), Input("studio-content-route", "data"),
          Input("ui-store-studio-draft", "data"), State("ui-store-user-name", "data"))
def callback_studio_content_load(draft_id, state, run_by):
    draft, message = func_studio_ui_draft_state(draft_id, state)
    context = None
    if draft and draft_id != "repeat-contacts":
        try:
            context = func_studio_client_story(run_by, draft_id, "content")
        except ApiClientError as exc:
            message = str(exc)
    return layout_studio_content_body(draft, message, context)


@callback(Output("studio-content-context", "data"), Input("studio-content-definition", "value"),
          Input("studio-content-revision", "data"), State("studio-content-route", "data"),
          State("ui-store-user-name", "data"))
def callback_studio_content_context(definition, _revision, draft_id, run_by):
    if not definition:
        raise PreventUpdate
    try:
        return func_studio_client_story(run_by, draft_id, "content", definition_file=definition)
    except ApiClientError as exc:
        return {"error": str(exc), "definition_file": definition}


@callback(Output("studio-content-outline", "children"), Output("studio-content-accept", "children"),
          Input("studio-content-context", "data"), Input("studio-content-location", "value"),
          Input("studio-content-insight", "value"))
def callback_studio_content_outline(context, selected, insight):
    card = f"Place {insight}" if insight else "Place it where suggested"
    if context and context.get("error"):
        return layout_studio_logic_status(context["error"]), card
    return layout_studio_content_outline(context, selected), card


def func_studio_content_find(context, placement):
    for index, entry in enumerate(context["outline"]):
        if (entry["section"], entry["subsection"]) == (placement.get("section"), placement.get("subsection")):
            return index
    return None


@callback(
    output={
        "options": Output("studio-content-location", "options"), "location": Output("studio-content-location", "value"),
        "suggestion": Output("studio-content-suggestion", "children"), "suggested": Output("studio-content-suggested-position", "data"),
        "trigger": Output("studio-content-trigger", "value"), "condition": Output("studio-content-condition", "value"),
        "ranking": Output("studio-content-ranking", "value"), "scaling": Output("studio-content-scaling", "value"),
        "use_flag": Output("studio-content-use", "value"), "description": Output("studio-content-description", "value"),
    },
    inputs=[
        Input("studio-content-context", "data"), Input("studio-content-ai", "n_clicks"),
        Input("studio-content-accept", "n_clicks"), Input("studio-content-drop", "data"),
        Input({"type": "studio-content-section", "index": ALL}, "n_clicks"), Input("studio-content-insight", "value"),
    ],
    state=[
        State("studio-content-route", "data"), State("studio-content-revision", "data"),
        State("ui-store-user-name", "data"), State("studio-content-brief", "value"),
        State("studio-content-definition", "value"), State("studio-content-location", "value"),
        State("studio-content-suggested-position", "data"), State("studio-content-position", "data"),
    ],
    running=[(Output("studio-content-ai", "disabled"), True, False)],
)
def callback_studio_content_select(context, ai, accept, drop, sections, insight, draft_id, expected, run_by,
                                   brief, definition, location, suggested, saved):
    if not context or context["definition_file"] != definition or "outline" not in context:
        return dict(options=[], location=None, **dict.fromkeys(
            ("suggestion", "suggested", "trigger", "condition", "ranking", "scaling", "use_flag", "description"), no_update))
    outline = context["outline"]
    action = ctx.triggered_id
    result = dict.fromkeys(("options", "location", "suggestion", "suggested", "trigger", "condition", "ranking",
                            "scaling", "use_flag", "description"), no_update)
    if isinstance(action, dict):
        if not any(entry.get("value") for entry in ctx.inputs_list[4] if entry["id"] == action):
            raise PreventUpdate
        result["location"] = action["index"]
    elif action == "studio-content-drop" and drop and drop["definition"] == definition:
        if 0 <= drop["position"] < len(outline):
            result["location"] = drop["position"]
    elif action == "studio-content-accept" and accept:
        position = func_studio_content_find(context, suggested) if suggested else location
        result["location"] = position if position is not None else (0 if outline else None)
    elif action == "studio-content-ai" and ai:
        try:
            response = func_studio_client_recipe("placement", run_by, draft_id, expected, definition_file=definition,
                                                 insight_id=insight, brief=brief)
        except ApiClientError as exc:
            result.update(suggestion=str(exc), suggested=None)
            return result
        if spec := response.get("spec"):
            where = f"{func_studio_content_label(spec['section'])} / {func_studio_content_label(spec['subsection'])}"
            result.update(
                location=func_studio_content_find(context, spec), suggestion=f"Suggested placement · {where}",
                suggested=spec, trigger=spec["trigger_type"], condition=spec["trigger_condition"],
                ranking=str(spec["ranking_value"]), scaling=spec["ranking_scaling"],
                use_flag=["on"] if spec["use_flag"] else [], description=spec["description"],
            )
        else:
            message = "Choose a subsection in the outline."
            if response.get("fallback_reason") == "disabled":
                message = "AI is off. " + message
            result.update(suggestion=message, suggested=None)
    elif action == "studio-content-insight":
        result.update(suggestion=None, suggested=None)
    else:
        position = func_studio_content_find(context, saved) if saved.get("definition_file") == definition else None
        result.update(options=[
            {"label": f"{func_studio_content_label(entry['section'])} / {func_studio_content_label(entry['subsection'])}",
             "value": idx} for idx, entry in enumerate(outline)
        ], location=position, suggestion=None, suggested=None)
    return result


@callback(
    Output("studio-content-status", "children"), Output("studio-content-result", "children"),
    Output("studio-content-revision", "data"), Output("studio-content-position", "data"), Output("studio-content-map", "children"),
    Input("studio-content-review", "n_clicks"), Input("studio-content-save", "n_clicks"),
    State("studio-content-route", "data"), State("studio-content-revision", "data"), State("ui-store-user-name", "data"),
    State("studio-content-context", "data"), State("studio-content-definition", "value"), State("studio-content-location", "value"),
    State("studio-content-insight", "value"), State("studio-content-trigger", "value"), State("studio-content-condition", "value"),
    State("studio-content-ranking", "value"), State("studio-content-scaling", "value"),
    State("studio-content-use", "value"), State("studio-content-description", "value"), prevent_initial_call=True,
    running=[(Output(f"studio-content-{button}", "disabled"), True, False) for button in ("review", "save")],
)
def callback_studio_content_build(review, save, draft_id, expected, run_by, context, definition, location,
                                   insight, trigger, condition, rank, scaling, flags, description):
    should_save = ctx.triggered_id == "studio-content-save"
    if not (save if should_save else review):
        raise PreventUpdate
    if not context or context["definition_file"] != definition or location is None:
        return layout_studio_logic_status("Choose a subsection in the outline."), None, no_update, no_update, no_update
    section = context["outline"][location]
    try:
        rank = float(rank)
    except (TypeError, ValueError):
        rank = rank or None
    build = {
        "definition_file": definition, "section": section["section"], "subsection": section["subsection"],
        "insight_id": insight, "use_flag": "on" in (flags or []), "trigger_type": trigger,
        "trigger_condition": (condition or "").strip() or None if trigger == "Condition" else None,
        "ranking_value": rank, "ranking_scaling": scaling, "description": description or None,
    }
    try:
        response = func_studio_client_action(draft_id, "content", run_by, expected, build=build, save=should_save)
    except ApiClientError as exc:
        return layout_studio_logic_status(str(exc), exc.details), None, no_update, no_update, no_update
    status = "Placement saved to draft." if should_save else "Placement ready for review."
    draft = response.get("draft")
    return (layout_studio_logic_status(status), layout_studio_content_review(response["placement"]),
            draft["updated_at"] if draft else no_update, build if draft else no_update,
            layout_studio_map(draft, current="content", compact=True) if draft else no_update)
