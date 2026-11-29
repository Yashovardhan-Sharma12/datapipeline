# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from config import STUDIO_CSV_MAX_BYTES
from functions.functions_api_client import ApiClientError
from functions.functions_studio_client import (
    func_studio_client_action, func_studio_client_columns, func_studio_client_create, func_studio_client_pipeline_files,
    func_studio_client_pipeline_input, func_studio_client_sources,
)

# ----------------------------------------------------------------------------------------------------------------------
#%% Functions


def func_studio_ui_data_create(run_by, title, project, brief, plan=None):
    if not isinstance(run_by, str) or not run_by.strip():
        return None, "Enter Your name in the Refresh Desk header."
    if not title or not title.strip() or not project:
        return None, "Choose a project and enter a draft title."
    try:
        draft = func_studio_client_create(run_by, title.strip(), project, brief or "", plan)
        return f"/studio/{draft['draft_id']}" + ("" if plan else "/input"), ""
    except ApiClientError as exc:
        return None, str(exc)


def func_studio_ui_data_action(action, run_by, draft, **fields):
    if not draft or not run_by:
        raise ValueError("Reload the draft and enter Your name.")
    return func_studio_client_action(draft["draft_id"], action, run_by, draft["updated_at"], **fields)


def func_studio_ui_data_files(env, source):
    hide = {"display": "none"}
    if source == "upload":
        return [], "", hide, {}
    try:
        files = func_studio_client_pipeline_files(env)
        options = [
            {"label": file["name"], "value": file["name"]}
            for file in files if file["size"] <= STUDIO_CSV_MAX_BYTES
        ]
        return options, "" if options else "No eligible CSV files in this pipeline output.", {}, hide
    except (ApiClientError, ValueError) as exc:
        return [], str(exc), {}, hide


def func_studio_ui_data_input(run_by, draft, mode, env, file, upload, uploaded_name):
    try:
        if mode == "upload":
            if not upload or not uploaded_name:
                raise ValueError("Choose a CSV to upload.")
            _, separator, encoded = upload.partition(";base64,")
            if not separator:
                raise ValueError("Could not read the uploaded CSV.")
            file, provenance = uploaded_name, "upload"
        else:
            if not file:
                raise ValueError("Choose a pipeline output file.")
            provenance, encoded = env, func_studio_client_pipeline_input(env, file)
        response = func_studio_ui_data_action("input", run_by, draft, filename=file,
                                             provenance=provenance, encoded=encoded)
        return f"/studio/{response['draft']['draft_id']}/definition", ""
    except (ApiClientError, ValueError) as exc:
        return None, str(exc)


def func_studio_ui_data_form_rows(rows):
    return [{**row, "use_flag": "yes" if row.get("use_flag") else "no"} for row in rows]


def func_studio_ui_data_definition_rows(draft):
    source = draft["items"]["input"]
    saved = draft["items"].get("definition")
    if saved and saved["input_digest"] == source["digest"]:
        return func_studio_ui_data_form_rows(saved["spec"]["rows"])
    return func_studio_ui_data_form_rows(source["default_rows"])


def func_studio_ui_data_add_calculated(rows):
    return [*rows, {"column_name": "", "column_type": "Calculated", "data_type": "Measure",
                    "use_flag": "yes", "calculation_method": "Post-aggregation", "aggregation_method": "sum"}]


def func_studio_ui_data_ai(run_by, draft, rows):
    try:
        result = func_studio_client_columns(run_by, draft["draft_id"], draft["updated_at"])
    except ApiClientError as exc:
        return rows, {}, str(exc)
    suggested = set(result["suggested"])
    suggestions = {row["column_name"]: row for row in func_studio_ui_data_form_rows(result["rows"])}
    present = {row["column_name"] for row in rows}
    updates = [{**row, **{key: suggestions[row["column_name"]][key]
                          for key in ("display_name", "style_format", "style_color")}}
               if row["column_name"] in suggested and row["column_name"] in suggestions else row
               for row in rows]
    updates.extend(suggestions[name] for name in result["suggested"]
                   if name not in present and suggestions[name]["column_type"] == "Calculated")
    undo_rows = {row["column_name"]: row for row in rows if row["column_name"] in suggested}
    info = {"suggested": [name for name in result["suggested"] if any(row["column_name"] == name for row in updates)],
            "before": undo_rows}
    status = ("Review the highlighted suggestions." if suggested else "Edit the profiled defaults in the form.")
    if result.get("fallback_reason") == "disabled":
        status = "AI is off. " + status
    elif result["outcome"] == "fallback":
        status = "AI suggestions were unavailable or incomplete. " + status
    return updates, info, status


def func_studio_ui_data_undo(rows, info, selected):
    if not selected or selected[0] >= len(rows):
        return rows, info, "Select a highlighted row to undo its suggestion."
    index = selected[0]
    name = rows[index]["column_name"]
    if name not in info.get("suggested", []):
        return rows, info, "The selected row has no AI suggestion."
    before = info.get("before", {}).get(name)
    replacement = [] if before is None else [
        {**rows[index], **{key: before.get(key) for key in ("display_name", "style_format", "style_color")}}
    ]
    return [*rows[:index], *replacement, *rows[index + 1:]], {
        "before": info["before"], "suggested": [value for value in info["suggested"] if value != name],
    }, "Suggestion removed."


def func_studio_ui_data_save_definition(run_by, draft, data_id, rows):
    try:
        formatted = [{**{key: value if value != "" else None for key, value in row.items()},
                      "use_flag": row.get("use_flag", "yes") == "yes"} for row in rows or ()]
        response = func_studio_ui_data_action("definition", run_by, draft, data_id=data_id, rows=formatted)
        return f"/studio/{response['draft']['draft_id']}/index", ""
    except (ApiClientError, ValueError) as exc:
        return None, str(exc)


def func_studio_ui_data_index_sources(run_by, draft):
    try:
        return func_studio_client_sources(run_by, draft["draft_id"]), ""
    except ApiClientError as exc:
        return {}, str(exc)


def func_studio_ui_data_join(lookup, merge_id, keys, columns):
    own = set(lookup["own"])
    target = set(lookup["targets"].get(merge_id, []))
    valid_keys = sorted(own & target)
    valid_columns = sorted(target - own)
    return valid_keys, [key for key in keys or [] if key in valid_keys], valid_columns, [
        column for column in columns or [] if column in valid_columns
    ], not merge_id


def func_studio_ui_data_save_index(run_by, draft, merge_id, keys, columns, how, notes):
    options = {"merge_data_id": merge_id, "merge_on_list": keys or None, "merge_columns_list": columns or None,
               "merge_how": how if merge_id else None, "notes": notes or None}
    try:
        response = func_studio_ui_data_action("index", run_by, draft, options=options)
        return f"/studio/{response['draft']['draft_id']}", "", []
    except ApiClientError as exc:
        return None, str(exc), exc.details
    except ValueError as exc:
        return None, str(exc), []
