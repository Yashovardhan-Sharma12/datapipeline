# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
import base64
from urllib.parse import quote

from config import STUDIO_API_TIMEOUT_SECONDS, STUDIO_CSV_MAX_BYTES, STUDIO_RELEASE_TIMEOUT_SECONDS
from functions.functions_api_client import func_api_client_json, func_api_client_open
from functions.functions_filenames import func_filenames_is_direct

# ----------------------------------------------------------------------------------------------------------------------
#%% Functions


def func_studio_client_projects():
    return func_api_client_json("runner", "/studio/projects", timeout=STUDIO_API_TIMEOUT_SECONDS)["projects"]


def func_studio_client_usage(run_by, days):
    return func_api_client_json("runner", "/studio/usage", params={"run_by": run_by, "days": days},
                                timeout=STUDIO_API_TIMEOUT_SECONDS)


def func_studio_client_plan_review(run_by, outcome, version):
    return func_api_client_json("runner", "/studio/usage/plan", method="POST", timeout=5,
                                payload={"run_by": run_by, "outcome": outcome, "version": version})


def func_studio_client_query(run_by, draft_id):
    return func_api_client_json("runner", f"/studio/drafts/{quote(draft_id, safe='')}/query",
                                params={"run_by": run_by}, timeout=STUDIO_API_TIMEOUT_SECONDS)["query"]


def func_studio_client_catalogue(project, **params):
    return func_api_client_json(
        "runner", f"/studio/catalogue/{quote(project, safe='')}", params=params, timeout=STUDIO_API_TIMEOUT_SECONDS,
    )


def func_studio_client_drafts(run_by):
    return func_api_client_json(
        "runner", "/studio/drafts", params={"run_by": run_by},
    )["drafts"]


def func_studio_client_draft(run_by, draft_id):
    return func_api_client_json(
        "runner", f"/studio/drafts/{quote(draft_id, safe='')}", params={"run_by": run_by},
    )["draft"]


def func_studio_client_preview(project, key):
    return func_api_client_json(
        "runner", "/studio/preview", method="POST", payload={"project": project, "key": key},
        timeout=STUDIO_API_TIMEOUT_SECONDS,
    )


def func_studio_client_proxy(path, **options):
    timeout = STUDIO_RELEASE_TIMEOUT_SECONDS if any(part in path for part in ("/dev/", "/prod/")) else STUDIO_API_TIMEOUT_SECONDS
    return func_api_client_open("runner", f"/{path}", timeout=timeout, **options)


def func_studio_client_create(run_by, title, project, brief, plan=None):
    return func_api_client_json("runner", "/studio/drafts", method="POST", payload={
        "run_by": run_by, "title": title, "project": project, "request": brief, "plan": plan,
    })["draft"]


def func_studio_client_plan(run_by, project, brief):
    return func_api_client_json(
        "runner", "/studio/recipes/plan", method="POST", timeout=STUDIO_API_TIMEOUT_SECONDS,
        payload={"run_by": run_by, "project": project, "brief": brief},
    )


def func_studio_client_action(draft_id, action, run_by, expected, **fields):
    timeout = STUDIO_RELEASE_TIMEOUT_SECONDS if action.startswith(("dev/", "prod/")) else STUDIO_API_TIMEOUT_SECONDS
    return func_api_client_json(
        "runner", f"/studio/drafts/{quote(draft_id, safe='')}/{action}", method="POST",
        timeout=timeout, payload={"run_by": run_by, "expected": expected, **fields},
    )


def func_studio_client_sources(run_by, draft_id):
    return func_api_client_json(
        "runner", f"/studio/drafts/{quote(draft_id, safe='')}/sources", params={"run_by": run_by},
        timeout=STUDIO_API_TIMEOUT_SECONDS,
    )["sources"]


def func_studio_client_logic(run_by, draft_id):
    return func_api_client_json(
        "runner", f"/studio/drafts/{quote(draft_id, safe='')}/logic", params={"run_by": run_by},
        timeout=STUDIO_API_TIMEOUT_SECONDS,
    )


def func_studio_client_story(run_by, draft_id, stage, **params):
    return func_api_client_json(
        "runner", f"/studio/drafts/{quote(draft_id, safe='')}/{stage}",
        params={"run_by": run_by, **params}, timeout=STUDIO_API_TIMEOUT_SECONDS,
    )


def func_studio_client_columns(run_by, draft_id, expected):
    return func_studio_client_recipe("columns", run_by, draft_id, expected)


def func_studio_client_recipe(recipe, run_by, draft_id, expected, **fields):
    return func_api_client_json(
        "runner", f"/studio/recipes/{quote(recipe, safe='')}", method="POST", timeout=STUDIO_API_TIMEOUT_SECONDS,
        payload={"run_by": run_by, "draft_id": draft_id, "expected": expected, **fields},
    )


def func_studio_client_pipeline_files(env):
    if env not in {"dev", "prod"}:
        raise ValueError("Choose the Dev or Prod pipeline.")
    return func_api_client_json(env, "/output-files", timeout=STUDIO_API_TIMEOUT_SECONDS)["files"]


def func_studio_client_pipeline_input(env, filename):
    if env not in {"dev", "prod"} or not func_filenames_is_direct(filename, ".csv"):
        raise ValueError("Choose a pipeline CSV from the list.")
    with func_api_client_open(env, f"/download-output/{quote(filename, safe='')}", download=True) as stream:
        content = stream.read(STUDIO_CSV_MAX_BYTES + 1)
    if len(content) > STUDIO_CSV_MAX_BYTES:
        raise ValueError("This CSV exceeds Studio's upload limit.")
    return base64.b64encode(content).decode("ascii")
