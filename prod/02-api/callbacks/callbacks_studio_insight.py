# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
import re
from copy import deepcopy

from dash import ALL, Input, Output, State, callback, ctx, no_update
from dash.exceptions import PreventUpdate

from functions.functions_api_client import ApiClientError
from functions.functions_studio_client import func_studio_client_action, func_studio_client_recipe, func_studio_client_story
from functions.functions_studio_ui import func_studio_ui_draft_state
from layouts.layouts_studio_insight import (
    layout_studio_insight_blocks, layout_studio_insight_body, layout_studio_insight_pack,
    layout_studio_insight_versions, wording_choices,
)
from layouts.layouts_studio_logic import layout_studio_logic_status
from layouts.layouts_studio_map import layout_studio_map

# ----------------------------------------------------------------------------------------------------------------------
#%% Callbacks Definitions


@callback(Output("studio-insight-body", "children"), Input("studio-insight-route", "data"),
          Input("ui-store-studio-draft", "data"), State("ui-store-user-name", "data"))
def callback_studio_insight_load(draft_id, state, run_by):
    draft, message = func_studio_ui_draft_state(draft_id, state)
    context = None
    if draft and draft_id != "repeat-contacts":
        try:
            context = func_studio_client_story(run_by, draft_id, "insight")
        except ApiClientError as exc:
            message = str(exc)
    return layout_studio_insight_body(draft, message, context)


@callback(Output("studio-insight-block-editor", "children"), Input("studio-insight-model", "data"))
def callback_studio_insight_editor(model):
    return layout_studio_insight_blocks(model)


@callback(Output("studio-insight-blocks", "hidden"), Output("studio-insight-pack", "hidden"),
          Input("studio-insight-view", "value"))
def callback_studio_insight_view(view):
    return view != "Blocks", view != "Preview"


@callback(Output("studio-insight-render", "children"), Output("studio-insight-wording", "options"),
          Input("studio-insight-renders", "data"), Input("studio-insight-wording", "value"))
def callback_studio_insight_pack(preview, wording):
    enabled = set(preview["renders"]) if preview else {"now"}
    return layout_studio_insight_pack(preview, wording), [
        {"label": label, "value": value, "disabled": value not in enabled} for value, label in wording_choices.items()
    ]


def func_studio_insight_ui_blocks(model, ids, values):
    updated = deepcopy(model["blocks"])
    for field, value in zip(ids, values):
        block = updated[field["index"]]
        name = field["field"]
        if name == "parts":
            chunks = re.split(r"(@\{[^{}]+\})", value or "")
            block[name] = [{"ref": chunk[2:-1]} if idx % 2 else chunk
                           for idx, chunk in enumerate(chunks) if chunk]
        elif name == "flags":
            for flag in ("bullet", "line_break"):
                block[flag] = flag in (value or [])
        else:
            block[name] = value or (None if name == "show" else "")
    return updated


def func_studio_insight_ui_new_block(kind, ref):
    if kind in {"variants", "chart", "table", "value"} and not ref:
        raise ValueError("Choose a reference for the new block.")
    if kind == "heading":
        return {"kind": "heading", "text": "New heading"}
    if kind in {"sentence", "value"}:
        return {"kind": "sentence", "parts": [{"ref": ref}] if kind == "value" else ["New sentence."]}
    if kind == "variants":
        return {"kind": kind, "ref": ref, "up": "Rose by {value}.", "down": "Fell by {value}.", "flat": "Held steady."}
    if kind in {"chart", "table"}:
        return {"kind": kind, "ref": ref}
    raise ValueError("Choose a block type.")


@callback(
    output={
        "model": Output("studio-insight-model", "data"), "id": Output("studio-insight-id", "value"),
        "view": Output("studio-insight-view", "value"), "preview": Output("studio-insight-renders", "data"),
        "wording": Output("studio-insight-wording", "value"), "status": Output("studio-insight-status", "children"),
        "revision": Output("studio-insight-revision", "data"), "versions": Output("studio-insight-versions", "data"),
        "version_options": Output("studio-insight-version", "options"), "map": Output("studio-insight-map", "children"),
    },
    inputs=[
        Input("studio-insight-ai", "n_clicks"), Input("studio-insight-load", "n_clicks"),
        Input("studio-insight-restore", "n_clicks"), Input("studio-insight-preview", "n_clicks"),
        Input("studio-insight-save", "n_clicks"), Input("studio-insight-drop", "data"),
        Input({"type": "studio-block-add", "kind": ALL}, "n_clicks"),
        Input({"type": "studio-block-action", "index": ALL, "action": ALL}, "n_clicks"),
    ],
    state=[
        State("ui-store-user-name", "data"), State("studio-insight-route", "data"), State("studio-insight-revision", "data"),
        State("studio-insight-model", "data"), State("studio-insight-id", "value"), State("studio-insight-brief", "value"),
        State("studio-insight-references", "value"), State("studio-insight-library", "value"),
        State("studio-insight-version", "value"), State("studio-insight-versions", "data"), State("studio-insight-add-ref", "value"),
        State({"type": "studio-block-field", "index": ALL, "field": ALL}, "id"),
        State({"type": "studio-block-field", "index": ALL, "field": ALL}, "value"),
        State("studio-insight-audience", "value"),
    ],
    prevent_initial_call=True,
    running=[(Output(f"studio-insight-{button}", "disabled"), True, False) for button in ("ai", "preview", "save")],
)
def callback_studio_insight_edit(ai, load, restore, preview, save, drop, adds, actions,
                                run_by, draft_id, expected, model, item_id, brief, refs, origin, version,
                                versions, ref, field_ids, values, audience):
    action = ctx.triggered_id
    if isinstance(action, dict):
        active = any(entry.get("value") for entries in ctx.inputs_list[6:] for entry in entries if entry["id"] == action)
    else:
        active = action and ctx.triggered[0]["value"]
    if not active:
        raise PreventUpdate
    result = dict.fromkeys(("model", "id", "view", "preview", "wording", "status", "revision", "versions",
                            "version_options", "map"), no_update)
    try:
        blocks = func_studio_insight_ui_blocks(model, field_ids, values)
        if isinstance(action, dict):
            if action["type"] == "studio-block-add":
                blocks.append(func_studio_insight_ui_new_block(action["kind"], ref))
            else:
                index, move = action["index"], action["action"]
                block = blocks.pop(index)
                if move != "remove":
                    blocks.insert(index + (1 if move == "down" else -1), block)
            result.update(model={**model, "blocks": blocks}, preview=None, status=None)
        elif action == "studio-insight-drop":
            if "add" in drop:
                position = max(0, min(len(blocks), drop["position"]))
                blocks.insert(position, func_studio_insight_ui_new_block(drop["add"], ref))
            else:
                order = [int(index) for index in drop["order"]]
                if sorted(order) != list(range(len(blocks))):
                    raise ValueError("The block list changed. Try the reorder again.")
                blocks = [blocks[index] for index in order]
            result.update(model={**model, "blocks": blocks}, preview=None, status=None)
        elif action == "studio-insight-load":
            if not origin:
                raise ValueError("Choose a Library insight.")
            source = func_studio_client_story(run_by, draft_id, "insight", origin=origin)["library"]
            name = item_id if item_id and not model["blocks"] else f"{origin}_copy"
            result.update(model={"origin": origin, "origin_hash": source["origin_hash"], "blocks": source["blocks"]}, id=name,
                          view="Blocks", preview=None, status=None)
        elif action == "studio-insight-restore":
            if version is None or not 0 <= version < len(versions):
                raise ValueError("Choose a saved version.")
            build = versions[version]["build"]
            result.update(model={"origin": build["origin"], "origin_hash": build.get("origin_hash"),
                                 "blocks": build["blocks"]}, id=build["item_id"],
                          view="Blocks", preview=None, status=layout_studio_logic_status("Version loaded into the editor."))
        elif action == "studio-insight-ai":
            response = func_studio_client_recipe("insight", run_by, draft_id, expected, item_id=(item_id or "").strip(),
                                                 brief=brief, references=refs or [])
            if build := response.get("spec"):
                result.update(model={"origin": None, "blocks": build["blocks"]}, preview=response["preview"],
                              wording="now", view="Preview", status=layout_studio_logic_status("Review the generated insight."))
            elif response.get("fallback_reason") == "disabled":
                result["status"] = layout_studio_logic_status("AI is off. Build the insight with blocks.")
            else:
                result["status"] = layout_studio_logic_status("Build with blocks or revise the brief.", response["errors"])
        else:
            build = {"item_id": (item_id or "").strip(), "origin": model["origin"],
                     "origin_hash": model.get("origin_hash"), "blocks": blocks}
            should_save = action == "studio-insight-save"
            response = func_studio_client_action(draft_id, "insight", run_by, expected, build=build, save=should_save,
                                                audience_process=audience)
            result.update(preview=response["preview"], wording="now", view="Preview",
                          status=layout_studio_logic_status("Insight saved to draft." if should_save else "Preview ready."))
            if saved := response.get("draft"):
                entry = saved["items"]["insights"][build["item_id"]]
                versions = [{"build": entry["build"], "saved_at": entry["saved_at"]}, *entry.get("history", [])]
                result.update(revision=saved["updated_at"], versions=versions,
                              version_options=layout_studio_insight_versions(versions),
                              map=layout_studio_map(saved, current="insight", compact=True))
    except ApiClientError as exc:
        result["status"] = layout_studio_logic_status(str(exc), exc.details)
    except (TypeError, ValueError) as exc:
        result["status"] = layout_studio_logic_status(str(exc))
    return result
