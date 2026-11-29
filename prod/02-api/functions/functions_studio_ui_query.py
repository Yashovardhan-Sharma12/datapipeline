# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from functions.functions_api_client import ApiClientError
from functions.functions_studio_client import (
    func_studio_client_action, func_studio_client_query, func_studio_client_recipe,
)

# ----------------------------------------------------------------------------------------------------------------------
#%% Functions


def func_studio_ui_query_context(run_by, draft):
    if not draft or draft["draft_id"] == "repeat-contacts":
        return None, ""
    try:
        return func_studio_client_query(run_by, draft["draft_id"]), ""
    except ApiClientError as exc:
        return None, str(exc)


def func_studio_ui_query_actions(context, source, filename, tables, sql):
    tested = context.get("tested") or {}
    result = context["result"]
    matches = tested == {"source": source, "filename": filename, "tables": sorted(tables or []),
                         "sql": (sql or "").replace("\r\n", "\n").replace("\r", "\n").removeprefix("\ufeff")}
    can_use = matches and result.get("status") == "success" and not result.get("truncated")
    can_publish = matches and result.get("status") in {"success", "empty"} and not context["publication"]
    return not can_use, not can_publish, not context["publication"] or context["merge_state"] in {"synced", "closed"}


def func_studio_ui_query_submit(action, run_by, context, source, filename, tables, brief, grain, sql):
    draft = context["draft"]
    fields = {"source": source, "filename": filename or "", "tables": tables or []}
    try:
        if action == "suggest":
            recipe = func_studio_client_recipe("query", run_by, draft["draft_id"], draft["updated_at"],
                                               **fields, brief=brief or None, grain=grain or "")
            result = recipe["query"]
            notice = "AI is off. " if recipe.get("fallback_reason") == "disabled" else ""
            return None, result["sql"] or None, notice + result["summary"], None
        fields = {} if action == "merge" else {**fields, "sql": sql or ""}
        response = func_studio_client_action(draft["draft_id"], f"query/{action}", run_by, draft["updated_at"], **fields)
        return response["query"], None, "", f"/studio/{draft['draft_id']}/definition" if action == "use" else None
    except ApiClientError as exc:
        return None, None, str(exc), None
