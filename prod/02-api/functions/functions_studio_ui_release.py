# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from config import UI_POLL_ACTIVE_MS, UI_POLL_IDLE_MS
from functions.functions_api_client import ApiClientError
from functions.functions_studio_client import func_studio_client_action, func_studio_client_recipe, func_studio_client_story

# ----------------------------------------------------------------------------------------------------------------------
#%% Functions


def func_studio_ui_release_load(stage, run_by, draft_id, *, status=False):
    try:
        return func_studio_client_story(run_by, draft_id, stage, **({"status": "1"} if status else {})), ""
    except ApiClientError as exc:
        return {}, str(exc)


def func_studio_ui_release_action(action, run_by, draft_id, expected, **options):
    try:
        return func_studio_client_action(draft_id, action, run_by, expected, **options), ""
    except ApiClientError as exc:
        return {}, str(exc)


def func_studio_ui_release_explain(run_by, draft_id, expected, *, stage="test"):
    try:
        return func_studio_client_recipe("explain_failure", run_by, draft_id, expected, stage=stage)["explanation"], ""
    except ApiClientError as exc:
        return None, str(exc)


def func_studio_ui_release_failed(state):
    return (state.get("preflight", {}).get("status") == "failed" or state["check"].get("status") == "error"
            or any(state[key].get("status") == "failed" for key in ("generation", "upload")))


def func_studio_ui_release_interval(active):
    return UI_POLL_ACTIVE_MS if active else UI_POLL_IDLE_MS


def func_studio_ui_release_map(draft, test, upload=None):
    stages = dict(draft["stages"])
    if test.get("status") == "passed":
        stages.update(test="done", dev="cur")
    elif test:
        stages.update(test="cur", dev="todo")
    if upload and upload["status"] == "success":
        stages["dev"] = "done"
    return {**draft, "stages": stages}
