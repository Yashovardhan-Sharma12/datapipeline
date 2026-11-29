# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from dash import dcc, html

from layouts.layouts_studio_data import layout_studio_data_page, layout_studio_data_panel
from layouts.layouts_studio_logic import (
    layout_studio_logic_audience, layout_studio_logic_audience_result, layout_studio_logic_figure,
    layout_studio_logic_frame, layout_studio_logic_status, layout_studio_logic_table,
)

# ----------------------------------------------------------------------------------------------------------------------
#%% Configure

block_titles = {"heading": "Heading", "sentence": "Sentence", "variants": "Changing wording",
                "value": "Value", "chart": "Chart", "table": "Table", "raw_rows": "Preserved Library fragments"}
wording_choices = {"now": "This week", "up": "If it rises", "down": "If it falls", "flat": "If no change"}

# ----------------------------------------------------------------------------------------------------------------------
#%% Layouts


def layout_studio_insight(draft_id=None, **_kwargs):
    return layout_studio_data_page(draft_id, "insight")


def layout_studio_insight_body(draft, message, context):
    if not draft:
        return layout_studio_logic_status(message)
    if not context:
        return layout_studio_logic_frame(draft, "insight", "Build the insight",
                                         "Write a brief and check how it reads in the pack.",
                                         layout_studio_logic_status(message))
    items = draft["items"]
    insight_id = items.get("last_insight")
    entry = items.get("insights", {}).get(insight_id, {})
    build = entry.get("build", {"item_id": "", "origin": None, "blocks": []})
    versions = ([{"build": build, "saved_at": entry["saved_at"]}, *entry.get("history", [])] if entry else [])
    refs = context["references"]
    uses = [name for name, ref in refs.items() if ref["draft"] and ref["role"] != "process"]
    fields = [
        html.Label("Insight ID", htmlFor="studio-insight-id"),
        dcc.Input(id="studio-insight-id", value=build["item_id"], maxLength=100, placeholder="weekly_contacts"),
        html.Label("What should it say?", htmlFor="studio-insight-brief"),
        dcc.Textarea(id="studio-insight-brief", value=draft["request"], maxLength=2000, rows=4),
        *layout_studio_logic_audience("insight", context, draft),
        html.Label("References available to the recipe", htmlFor="studio-insight-references"),
        dcc.Dropdown(id="studio-insight-references", options=[
            {"label": f"{name} · {ref['role']}" + (" · draft" if ref["draft"] else ""), "value": name}
            for name, ref in refs.items()
        ], value=uses[:30], multi=True, placeholder="Select values, charts or tables"),
        html.Button("Build with AI", id="studio-insight-ai", className="studio-action"),
        html.Details([
            html.Summary("Start from an existing insight"),
            html.Div([
                html.Label("Library insight", htmlFor="studio-insight-library"),
                dcc.Dropdown(id="studio-insight-library", options=context["insights"], value=build["origin"]),
                html.Button("Load Library blocks", id="studio-insight-load", className="studio-outline-button"),
            ], className="studio-stack"),
        ]),
        html.Details([
            html.Summary("Saved versions"),
            html.Div([
                html.Label("Version", htmlFor="studio-insight-version"),
                dcc.Dropdown(id="studio-insight-version", options=layout_studio_insight_versions(versions)),
                html.Button("Load version into editor", id="studio-insight-restore", className="studio-outline-button"),
            ], className="studio-stack"),
        ]),
    ]
    choices = [
        html.Div([
            html.Span(block_titles[kind], className="studio-drag-handle", **{"aria-hidden": "true"}),
            html.Button("+", id={"type": "studio-block-add", "kind": kind}, n_clicks=0, className="studio-outline-button",
                        **{"aria-label": f"Add {block_titles[kind].lower()}"}),
        ], className="studio-block-chip", **{"data-key": kind})
        for kind in ("heading", "sentence", "variants", "value", "chart", "table")
    ]
    right = [
        dcc.RadioItems(id="studio-insight-view", options=["Preview", "Blocks"],
                       value="Blocks" if build["blocks"] else "Preview", className="studio-segment"),
        html.Div([
            html.Label("Try the wording"),
            dcc.RadioItems(id="studio-insight-wording", options=[
                {"value": key, "label": title, "disabled": key != "now"} for key, title in wording_choices.items()
            ], value="now", className="studio-segment"),
            html.Div(id="studio-insight-render", className="studio-pack"),
        ], id="studio-insight-pack", className="studio-stack", hidden=bool(build["blocks"])),
        html.Div([
            html.Div(choices, className="studio-block-library", **{"data-sortable": "library"}),
            html.Label("Reference for new blocks", htmlFor="studio-insight-add-ref"),
            dcc.Dropdown(id="studio-insight-add-ref", options=list(refs), placeholder="Choose an item to add or drag"),
            html.Div(id="studio-insight-block-editor", className="studio-block-editor",
                     **{"data-sortable": "blocks", "aria-label": "Insight blocks"}),
        ], id="studio-insight-blocks", className="studio-stack", hidden=not build["blocks"]),
        html.Div([
            html.Button("Preview wording", id="studio-insight-preview", className="studio-outline-button"),
            html.Button("Save insight", id="studio-insight-save", className="studio-action"),
        ], className="studio-logic-actions"),
        html.Div(id="studio-insight-status"),
    ]
    children = [
        dcc.Store(id="studio-insight-revision", data=draft["updated_at"]),
        dcc.Store(id="studio-insight-model", data={"origin": build["origin"], "origin_hash": build.get("origin_hash"),
                                                  "blocks": build["blocks"]}),
        dcc.Store(id="studio-insight-renders"),
        dcc.Store(id="studio-insight-versions", data=versions),
        dcc.Store(id="studio-insight-drop"),
        html.Div([layout_studio_data_panel("Ask", fields), layout_studio_data_panel("See", right)],
                 className="studio-data-work studio-story-work"),
    ]
    return layout_studio_logic_frame(draft, "insight", "Build the insight",
                                     "Write a brief, assemble blocks and check how it reads in the pack.", children)


def layout_studio_insight_versions(versions):
    return [{"label": version["saved_at"].replace("T", " ").split(".")[0] + " UTC", "value": index}
            for index, version in enumerate(versions)]


def layout_studio_insight_blocks(model):
    blocks = model["blocks"]
    if not blocks:
        return html.P("Add a block or build from the brief.", className="studio-drop-empty")
    return [
        html.Article([
            html.Header([
                html.Strong(block_titles[kind], className="studio-drag-handle"),
                html.Div([
                    html.Button(label, id={"type": "studio-block-action", "index": index, "action": action},
                                n_clicks=0,
                                disabled=(action == "up" and index == 0 or action == "down" and index == len(blocks) - 1),
                                className="studio-outline-button", **{"aria-label": f"{title} block {index + 1}"})
                    for action, title, label in (("up", "Move up", "↑"), ("down", "Move down", "↓"),
                                                 ("remove", "Remove", "Remove"))
                ], className="studio-block-controls"),
            ]),
            *layout_studio_insight_fields(index, block),
        ], className="studio-insight-block studio-stack", **{"data-key": str(index)})
        for index, block in enumerate(blocks) for kind in [block["kind"]]
    ]


def layout_studio_insight_fields(index, block):
    def field(name, label, value, *, multiline=False):
        component = dcc.Textarea if multiline else dcc.Input
        return html.Label([label, component(id={"type": "studio-block-field", "index": index, "field": name},
                                            value=value, debounce=False) if not multiline else
                           component(id={"type": "studio-block-field", "index": index, "field": name},
                                     value=value, rows=2, maxLength=2500)])
    kind = block["kind"]
    if kind == "raw_rows":
        return [html.P("These rows keep the original workbook’s formatting and conditions.")]
    fields = []
    if kind == "heading":
        fields.append(field("text", "Heading", block["text"]))
    elif kind == "sentence":
        parts = "".join(part if isinstance(part, str) else "@{" + part["ref"] + "}" for part in block["parts"])
        fields.append(field("parts", "Sentence · insert a value with @{id}", parts, multiline=True))
    else:
        fields.append(field("ref", "Reference ID", block["ref"]))
        if kind == "variants":
            fields.extend(field(name, label, block[name], multiline=True)
                          for name, label in (("up", "If it rises · use {value}"), ("down", "If it falls · use {value}"),
                                              ("flat", "If no change")))
    flags = [key for key in ("bullet", "line_break") if block.get(key, key == "line_break")]
    return [*fields, field("show", "Show when (optional)", block.get("show") or ""),
            dcc.Checklist(id={"type": "studio-block-field", "index": index, "field": "flags"},
                          options=[{"label": "Bullet", "value": "bullet"}, {"label": "Line break", "value": "line_break"}],
                          value=flags, className="studio-choice studio-inline-flags")]


def layout_studio_insight_pack(preview, wording):
    if not preview:
        return html.P("Build an insight or preview blocks to see the engine output.")
    render = preview["renders"].get(wording or "now")
    if not render:
        return html.P("Add a changing wording block to try this scenario.")
    children, paragraph = [], []

    def flush():
        if paragraph:
            children.append(html.P(list(paragraph)))
            paragraph.clear()

    for element in render["elements"].values():
        kind, value = element.get("type"), element.get("data", 0)
        if kind in {"line-break", "graph", "table", "label"}:
            flush()
        if kind == "label":
            children.append(html.H4(element.get("display_text", str(value))))
        elif kind == "graph" and isinstance(value, dict):
            children.append(layout_studio_logic_figure(value, {}, "", {}))
        elif kind == "table" and isinstance(value, dict) and all(isinstance(col, list) for col in value.values()):
            columns = list(value)
            children.append(layout_studio_logic_table(columns, list(zip(*value.values())), {}))
        elif "display_text" in element:
            style = element.get("style", {})
            color = style.get("color")
            color = color if color in {"red", "green", "blue", "black"} else None
            cell = element["display_text"]
            part = html.Strong(str(cell)) if style.get("emphasis") == "Bold" else str(cell)
            paragraph.append(html.Span(part, style={"color": color} if color else {}))
    flush()
    return [
        layout_studio_logic_audience_result(preview),
        *children,
        html.Small(f"Rendered by ContentGen · {preview['rows']} fragment rows"),
        html.Details([html.Summary("Engine text"), html.Pre(render["text"], className="studio-output")]),
        *([html.Details([html.Summary("Existing engine warnings"), html.Pre("\n".join(preview["warnings"]),
                                                                          className="studio-output")])]
          if preview.get("warnings") else []),
    ]
