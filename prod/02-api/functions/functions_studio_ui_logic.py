# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
import re

from functions.functions_api_client import ApiClientError
from functions.functions_studio_client import func_studio_client_action, func_studio_client_logic, func_studio_client_recipe

# ----------------------------------------------------------------------------------------------------------------------
#%% Configure

chart_templates = {
    "ranked_bars": ("Ranked bars", {"label": "Labels", "value": "Bar length", "change": "Beside each bar (optional)"}),
    "trend_line": ("Trend line", {"x": "Time or category", "y": "Trend measure"}),
    "two_axis_trend": ("Two-axis trend", {"x": "Time or category", "y": "Primary measure", "secondary_y": "Secondary measure"}),
    "table_with_changes": ("Table with changes", {"label": "Labels", "value": "Value", "change": "Change"}),
}
chart_roles = ("label", "value", "change", "x", "y", "secondary_y")
chart_measures = frozenset({"value", "change", "y", "secondary_y"})

# ----------------------------------------------------------------------------------------------------------------------
#%% Functions


def func_studio_ui_logic_context(run_by, draft):
    try:
        return func_studio_client_logic(run_by, draft["draft_id"]), ""
    except ApiClientError as exc:
        return {}, str(exc)


def func_studio_ui_logic_build(stage, run_by, draft_id, expected, build, save, *, audience_process=None):
    try:
        options = {} if audience_process is None else {"audience_process": audience_process}
        response = func_studio_client_action(draft_id, stage, run_by, expected, build=build, save=save, **options)
    except ApiClientError as exc:
        return None, expected, str(exc), exc.details
    current = response.get("draft", {}).get("updated_at", expected)
    message = "Saved in your sandbox." if save else "Preview ready."
    return response["preview"], current, message, []


def func_studio_ui_logic_recipe(recipe, run_by, draft_id, expected, **fields):
    try:
        result = func_studio_client_recipe(recipe, run_by, draft_id, expected, **fields)
    except ApiClientError as exc:
        return {}, str(exc)
    if result["outcome"] == "accepted":
        return result, "Review the AI suggestions before building."
    if result.get("fallback_reason") == "disabled":
        return result, "AI is off. Complete the form manually."
    if result.get("spec") or result.get("title"):
        return result, "Review the available AI suggestions and complete the form."
    return result, "AI suggestions are unavailable. You can complete the form manually."


def func_studio_ui_logic_column_options(columns, *, kind=None):
    return [{"label": f"{str(info['display']).strip()} ({name})" if str(info["display"]).strip() != name else name, "value": name}
            for name, info in columns.items() if kind is None or info["kind"] == kind]


def func_studio_ui_logic_process_defaults(draft, context):
    items = draft["items"]
    item_id = items.get("last_process")
    saved = items.get("processes", {}).get(item_id)
    sources = context["sources"]
    index_source = items.get("index", {}).get("spec", {}).get("data_id")
    spec = saved.get("spec") if saved else {}
    data_id = spec.get("data_id") if spec.get("data_id") in sources else (
        index_source if index_source in sources else next(iter(sources), None)
    )
    form = func_studio_ui_logic_process_form(spec, sources.get(data_id, {}))
    form["values"] = [
        {"item_id": key, "template_id": entry["spec"]["template_id"],
         "column": entry["spec"]["parameters"].get("column", "")}
        for key, entry in items.get("evals", {}).items() if entry.get("process") == item_id
    ]
    form.update(data_id=data_id, item_id=item_id if saved and saved["origin"] == "draft" else "",
                reuse_id=item_id if saved and saved["origin"] == "library" else None)
    return form


def func_studio_ui_logic_filter(expression):
    return " ".join(expression) if isinstance(expression, list) else expression or ""


def func_studio_ui_logic_process_form(spec, columns):
    selected = spec.get("process_columns_list", [])
    groups = [name for name in selected if columns.get(name, {}).get("kind") == "Dimension"]
    return {
        "groups": groups, "metrics": [name for name in selected if name not in groups],
        "outputs": spec.get("output_columns_list") or [],
        "before": func_studio_ui_logic_filter(spec.get("preagg_filter_condition")),
        "after": func_studio_ui_logic_filter(spec.get("postagg_filter_condition")), "limit": spec.get("limit_rows"),
        "global": ["include"] if spec.get("use_global_filters") is not False else [],
        "sort": [{"column": name, "direction": order.lower()} for name, order in (spec.get("sort_columns_dict") or {}).items()],
    }


def func_studio_ui_logic_process_payload(context, *, item_id, reuse_id, data_id, groups, metrics, outputs,
                                        period, before, after, sort, limit, global_filters, values):
    target = reuse_id or (item_id or "").strip()
    extracts = []
    for row in values or ():
        template = row.get("template_id")
        params = {"process": target}
        if template != "count_rows":
            params["column"] = row.get("column")
        extracts.append({"item_id": row.get("item_id"), "spec": {"template_id": template, "parameters": params}})
    if reuse_id:
        return {"reuse_id": reuse_id, "values": extracts}
    filters = [item["expression"] for item in context["periods"].get(data_id, ()) if item["value"] == period]
    if before and before.strip():
        filters.append(before.strip())
    order_by = [row.get("column") for row in sort or ()]
    if len(set(order_by)) != len(order_by):
        raise ValueError("Sort each output column once.")
    spec = {
        "data_id": data_id, "process_columns_list": [*(groups or []), *(metrics or [])],
        "use_global_filters": "include" in (global_filters or ()),
    }
    if filters:
        spec["preagg_filter_condition"] = " and ".join(f"({value})" for value in filters)
    if after and after.strip():
        spec["postagg_filter_condition"] = after.strip()
    if outputs:
        spec["output_columns_list"] = outputs
    if order_by:
        spec["sort_columns_dict"] = {row["column"]: row["direction"] for row in sort}
    if limit is not None:
        if type(limit) is not int or limit < 1:
            raise ValueError("Enter a whole-number row limit above zero.")
        spec["limit_rows"] = limit
    return {"item_id": target, "spec": spec, "values": extracts}


def func_studio_ui_logic_chart_defaults(draft, context):
    items = draft["items"]
    item_id = items.get("last_chart")
    saved = items.get("charts", {}).get(item_id, {}).get("spec", {})
    mapping = saved.get("column_mapping", {})
    processes = context["processes"]
    process = mapping.get("process") if mapping.get("process") in processes else items.get("last_process")
    return {"item_id": item_id, "process": process, "template": saved.get("template_id", "ranked_bars"),
            "title": saved.get("title"), "mapping": mapping}


def func_studio_ui_logic_chart_mapping(context, process, template):
    columns = context["processes"].get(process, {}).get("columns", {})
    roles = chart_templates.get(template, ("", {}))[1]
    return [(roles.get(role, ""), func_studio_ui_logic_column_options(columns, kind="Measure" if role in chart_measures else None),
             {} if role in roles else {"display": "none"}) for role in chart_roles]


def func_studio_ui_logic_chart_payload(item_id, process, template, title, fields):
    if template not in chart_templates:
        raise ValueError("Choose a chart or table template.")
    mapped = {role: value for role, value in fields.items() if role in chart_templates[template][1] and value}
    return {"item_id": (item_id or "").strip(), "spec": {
        "template_id": template, "title": (title or "").strip(), "column_mapping": {"process": process, **mapped},
    }}


def func_studio_ui_logic_format(value, column):
    if value is None:
        return "—"
    if type(value) not in (int, float):
        return value
    style = column.get("format") or ""
    token = re.search(r"\{:[,]?(\.\d+[f%])\}", style)
    if token:
        pattern = token[1]
        if "[>0]+" in style and value > 0:
            pattern = "+" + pattern
        return format(value, "," + pattern) if not pattern.startswith("+") else format(value, "+," + pattern[1:])
    return format(value, ",.4g")
