# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from functions.functions_api_client import ApiClientError
from functions.functions_studio_client import (
    func_studio_client_catalogue, func_studio_client_draft, func_studio_client_drafts,
    func_studio_client_plan, func_studio_client_plan_review, func_studio_client_preview, func_studio_client_projects,
)

# ----------------------------------------------------------------------------------------------------------------------
#%% Configure

studio_stages = (
    ("query", "Query", "Optional input query", "Data"),
    ("definition", "Definition", "Data columns and display formats", "Data"),
    ("index", "Data index", "Source and merge settings", "Data"),
    ("process", "Process", "Data processes and value evals", "Logic"),
    ("chart", "Chart", "Tables and charts", "Logic"),
    ("insight", "Insight", "Wording and visual blocks", "Story"),
    ("content", "Content definition", "Choose a section in the pack", "Story"),
    ("test", "Test", "Compare the sandbox with dev", "Release"),
    ("dev", "Dev", "Project, then module", "Release"),
    ("prod", "Prod", "Project, then module", "Release"),
)
studio_example = {
    "draft_id": "repeat-contacts", "project": "ccec", "title": "Repeat contacts by business area",
    "request": ("Add a weekly insight on repeat contacts by business area to the Contacts section. "
                "Show which area is worst and how it moved on last week."),
    "stages": {"query": "done", "definition": "done", "index": "done", "process": "done",
               "chart": "done", "insight": "done", "content": "cur"},
    "plan": {"steps": [
        {"stage": "definition", "action": "new", "summary": "Define the weekly repeat contacts source and add it to the index."},
        {"stage": "index", "action": "reuse", "item_id": "ccec_latest_year_week_number",
         "summary": "Reuse the calendar value to pick the latest week."},
        {"stage": "process", "action": "new", "summary": "Build the repeat rate table, change and worst area."},
        {"stage": "chart", "action": "new", "summary": "Show one ranked bar for each business area."},
        {"stage": "insight", "action": "new", "summary": "Add the weekly wording and the chart."},
        {"stage": "content", "action": "new", "summary": "Place the insight in the Contacts section."},
    ]},
}

# ----------------------------------------------------------------------------------------------------------------------
#%% Functions


def func_studio_ui_projects():
    try:
        projects = func_studio_client_projects()
        return projects, "ccec" if "ccec" in projects else next(iter(projects), None), ""
    except ApiClientError as exc:
        return [], None, str(exc)


def func_studio_ui_plan(run_by, project, brief):
    if not isinstance(run_by, str) or not run_by.strip():
        return None, "Enter Your name in the Refresh Desk header."
    if not project or not isinstance(brief, str) or not brief.strip():
        return None, "Choose a project and describe what to add to the pack."
    try:
        result = func_studio_client_plan(run_by, project, brief.strip())
    except ApiClientError as exc:
        return None, str(exc)
    message = "Review and edit the plan, then create a draft."
    if result["outcome"] == "fallback":
        message = "A standard plan is ready to edit."
    if result.get("fallback_reason") == "disabled":
        message = "AI is off. A standard plan is ready to edit."
    plan = dict(result["plan"])
    if result.get("version"):
        plan["version"] = result["version"]
    return plan, message


def func_studio_ui_plan_draft(context, project, brief, rows):
    if not rows:
        return None
    if not context or context.get("project") != project or context.get("brief") != (brief or "").strip():
        raise ValueError("Update the plan after changing the project or brief.")
    return {"steps": [{**step, "item_id": step.get("item_id") or None, "summary": step.get("summary") or ""}
                      for step in rows]}


def func_studio_ui_plan_review(run_by, context, outcome, plan=None):
    if (not context or not context.get("version") or context.get("run_by") != run_by
            or outcome == "edited" and (not plan or plan["steps"] == context["steps"])):
        return
    try:
        func_studio_client_plan_review(run_by, outcome, context["version"])
    except ApiClientError:
        log_message("Could not record the Studio plan review outcome.", 'WARNING')


def func_studio_ui_drafts(run_by):
    try:
        drafts = func_studio_client_drafts(run_by) if isinstance(run_by, str) and run_by.strip() else []
        return [studio_example, *drafts], ""
    except ApiClientError as exc:
        return [studio_example], str(exc)


def func_studio_ui_draft(draft_id, run_by):
    if not draft_id:
        return None, "Draft was not found."
    if draft_id == studio_example["draft_id"]:
        return studio_example, ""
    if not run_by:
        return None, "Enter Your name to open your saved drafts."
    try:
        return func_studio_client_draft(run_by, draft_id), ""
    except ApiClientError as exc:
        return None, str(exc)


def func_studio_ui_locate_draft(pathname, run_by):
    parts = (pathname or "").strip("/").split("/")
    if len(parts) not in {2, 3} or parts[0] != "studio" or parts[1] == "usage":
        return None
    draft_id = parts[1]
    draft, message = func_studio_ui_draft(draft_id, run_by)
    return {"draft_id": draft_id, "draft": draft, "message": message}


def func_studio_ui_draft_state(draft_id, state):
    if not state or state["draft_id"] != draft_id:
        return None, ""
    return state["draft"], state["message"]


def func_studio_ui_search(project, query, kind, current_key):
    if not project:
        return [], None, ""
    try:
        items = func_studio_client_catalogue(project, q=(query or "").strip(), kind=kind or "")["items"]
    except ApiClientError as exc:
        return [], None, str(exc)
    options = [
        {"label": f"{item.get('label', item['item_id'])} · {item.get('label_type', item['kind'].replace('_', ' '))}",
         "value": item["key"]}
        for item in items
    ]
    return options, current_key if any(option["value"] == current_key for option in options) else None, (
        "" if options else "No matching items in this project."
    )


def func_studio_ui_item(project, key):
    if not project or not key:
        return None, ""
    try:
        return func_studio_client_catalogue(project, key=key)["item"], ""
    except ApiClientError as exc:
        return None, str(exc)


def func_studio_ui_preview(project, key):
    if not project or not key:
        return None, []
    try:
        result = func_studio_client_preview(project, key)
    except ApiClientError as exc:
        return None, [str(exc)]
    if result["status"] != "ok":
        return None, result.get("messages") or [result.get("message", "Preview failed")]
    return result["items"].get(key), []
