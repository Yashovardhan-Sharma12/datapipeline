# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
import re
from ipaddress import ip_address

from flask import Response, jsonify, request

from config import CONTENTGEN_RUNNER_ENABLED, ENV_NAME, STUDIO_CSV_MAX_BYTES
from functions.functions_api_client import (
    ApiClientError,
    func_api_client_iter_download,
    func_api_client_open,
    func_api_client_run_contentgen,
)
from functions.functions_studio_client import func_studio_client_proxy
from functions.functions_git import GitQueryError, func_git_pull
from functions.functions_sql_test import func_sql_test_safety_error
from functions.functions_studio_sql import func_studio_sql_payload, func_studio_sql_pr, func_studio_sql_test

# ----------------------------------------------------------------------------------------------------------------------
#%% Routes


def route_contentgen_run():
    data = request.get_json(silent=True) or {}
    include_diagnostics = bool(data.get("include_diagnostics", False))
    payload, status = func_api_client_run_contentgen(include_diagnostics)
    return jsonify(payload), status


def func_contentgen_local_request():
    try:
        local = ip_address(request.remote_addr or "").is_loopback
    except ValueError:
        local = False
    return local and not any(header in request.headers for header in ("Forwarded", "X-Forwarded-For"))


def route_contentgen_git_pull():
    if not func_contentgen_local_request():
        return jsonify(status="error", message="Git pull is available only on this server."), 403
    return jsonify(status="ok", pulled=bool(func_git_pull()))


def route_contentgen_studio_schedule():
    if ENV_NAME != "prod" or not func_contentgen_local_request():
        return jsonify(status="error", message="Schedule status is available only on the Prod server."), 403
    if not CONTENTGEN_RUNNER_ENABLED:
        return jsonify(status="ok", ready=False, reason="The Prod refresh is not configured to hand off to ContentGen.")
    from functions.functions_schedules import func_schedules_read_config

    slots = func_schedules_read_config()["schedules"]
    ready = any(slot["run_contentgen"] and not slot["paused"] and slot.get("days") for slot in slots)
    return jsonify(status="ok", ready=ready, reason="" if ready else "No active Prod refresh includes ContentGen.")


def route_contentgen_git_check_query():
    if not func_contentgen_local_request():
        return jsonify(status="error", message="Query checks are available only on this server."), 403
    request.max_content_length = 1024 * 1024
    data = request.get_json(silent=True)
    sql = data.get("sql") if isinstance(data, dict) else None
    if not isinstance(sql, str) or not sql.strip():
        return jsonify(status="error", message="Query text is required."), 400
    if details := func_sql_test_safety_error(sql):
        return jsonify(status="error", message=details["message"]), 400
    return jsonify(status="ok")


def route_contentgen_studio_query(action):
    if ENV_NAME != "dev" or not func_contentgen_local_request():
        return jsonify(status="error", message="Studio query operations are available only on the Dev server."), 403
    request.max_content_length = 1024 * 1024
    payload = request.get_json(silent=True)
    try:
        if action == "check":
            func_studio_sql_payload(payload)
            return jsonify(status="ok")
        if action == "test":
            result = func_studio_sql_test(payload)
            response = jsonify(result)
            if response.calculate_content_length() > STUDIO_CSV_MAX_BYTES:
                return jsonify(status="error", message="The results are too large to use as a query input."), 422
            return response
        if action == "pr":
            return jsonify(func_studio_sql_pr(payload))
        return jsonify(status="error", message="Unknown query action."), 404
    except ValueError as exc:
        return jsonify(status="error", message=str(exc)), 400
    except GitQueryError as exc:
        return jsonify(status="error", message=str(exc)), exc.status
    except OSError:
        return jsonify(status="error", message="The Dev query checkout could not be accessed."), 503


def route_contentgen_proxy(path):
    run = r"runs/[0-9a-f-]{36}"
    read_path = path in {"health", "projects", "runs"} or re.fullmatch(
        rf"{run}(?:/log/(?:diagnostics|content_gen|upload|upload_dev_module|upload_prod_module))?", path,
    )
    write_path = path == "runs" or re.fullmatch(rf"{run}/stop", path)
    studio = path.startswith("studio/")
    if studio:
        read_path = path in {"studio/projects", "studio/drafts", "studio/usage"} or re.fullmatch(
            r"studio/(?:catalogue/[A-Za-z0-9_-]+|drafts/[0-9a-f-]{36}(?:/(?:sources|logic|insight|content|test(?:/log)?|dev|prod|query))?)", path,
        )
        write_path = path in {"studio/preview", "studio/drafts", "studio/usage/plan"} or re.fullmatch(
            r"studio/(?:recipes/(?:columns|data_process|chart|insight|placement|explain_failure|plan|query)|"
            r"drafts/[0-9a-f-]{36}/(?:archive|input|definition|index|process|chart|insight|content|test|"
            r"query/(?:test|use|pr|merge)|dev/(?:pr|merge|run|check|upload)|"
            r"prod/(?:query|preflight|pr|merge|run|check|schedule|cancel|upload)))", path,
        )
        request.max_content_length = 4 * ((STUDIO_CSV_MAX_BYTES + 2) // 3) + 524288
    if (request.method in {"GET", "HEAD"} and not read_path) or (request.method == "POST" and not write_path):
        return jsonify({"status": "error", "message": "ContentGen endpoint not found"}), 404
    try:
        options = dict(
            method=request.method,
            params=request.args.to_dict(flat=False),
            payload=request.get_json(silent=True) if request.method == "POST" else None,
            download=request.args.get("full") == "1",
        )
        upstream = func_studio_client_proxy(path, **options) if studio else func_api_client_open(
            "runner", f"/{path}", **options,
        )
    except ApiClientError as exc:
        return jsonify({"status": "error", "message": str(exc), **({"details": exc.details} if exc.details else {})}), exc.status
    response = Response(
        func_api_client_iter_download(upstream), status=upstream.status,
        headers={key: upstream.headers[key] for key in ("Content-Type", "Content-Disposition") if key in upstream.headers},
    )
    response.call_on_close(upstream.close)
    return response
