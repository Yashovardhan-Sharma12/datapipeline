# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from dash import dcc, html

from layouts.layouts_studio_data import layout_studio_data_page, layout_studio_data_panel
from layouts.layouts_studio_logic import layout_studio_logic_frame, layout_studio_logic_status

# ----------------------------------------------------------------------------------------------------------------------
#%% Layouts


def layout_studio_content(draft_id=None, **_kwargs):
    return layout_studio_data_page(draft_id, "content")


def func_studio_content_label(value):
    if value is None:
        return "General"
    return value.split(";")[1] if ";" in value else value


def layout_studio_content_body(draft, message, context):
    if not draft:
        return layout_studio_logic_status(message)
    if not context or not context["files"] or not context["insights"]:
        return layout_studio_logic_frame(draft, "content", "Place it in the pack",
                                         "Review the content definition, placement and impact.",
                                         layout_studio_logic_status(message or "Save an insight and choose a content definition."))
    items = draft["items"]
    last = next(iter(reversed(items.get("placements", []))), {})
    file = last.get("definition_file") or context["files"][0]
    insight = last.get("insight_id") or items.get("last_insight")
    if insight not in context["insights"]:
        insight = next(iter(context["insights"]), None)
    fields = [
        html.Label("Content definition", htmlFor="studio-content-definition"),
        dcc.Dropdown(id="studio-content-definition", options=context["files"], value=file, clearable=False),
        html.Label("Insight", htmlFor="studio-content-insight"),
        dcc.Dropdown(id="studio-content-insight", options=[
            {"label": key + (" · draft" if item["draft"] else ""), "value": key}
            for key, item in sorted(context["insights"].items())
        ], value=insight, clearable=False),
        html.Label("Placement brief", htmlFor="studio-content-brief"),
        dcc.Textarea(id="studio-content-brief", value=draft["request"], maxLength=2000),
        html.Button("Suggest placement", id="studio-content-ai", className="studio-action"),
        html.P(id="studio-content-suggestion", role="status"),
        html.Label("Section and subsection", htmlFor="studio-content-location"),
        dcc.Dropdown(id="studio-content-location", clearable=False),
        html.Label("Show rule", htmlFor="studio-content-trigger"),
        dcc.Dropdown(id="studio-content-trigger", options=["Always", "Condition"],
                     value=last.get("trigger_type", "Always"), clearable=False),
        dcc.Input(id="studio-content-condition", value=last.get("trigger_condition"),
                  placeholder="@{value_id} > 0", **{"name": "Show condition"}),
        html.Label("Ranking value", htmlFor="studio-content-ranking"),
        dcc.Input(id="studio-content-ranking", value=str(last.get("ranking_value", 10)), maxLength=2000),
        html.Label("Ranking scaling", htmlFor="studio-content-scaling"),
        dcc.Input(id="studio-content-scaling", type="number", value=last.get("ranking_scaling", 1)),
        dcc.Checklist(id="studio-content-use", options=[{"label": "Use Flag", "value": "on"}],
                      value=["on"] if last.get("use_flag", True) else [], className="studio-choice"),
        html.Label("Description", htmlFor="studio-content-description"),
        dcc.Textarea(id="studio-content-description", value=last.get("description"), maxLength=2000),
        html.Div([
            html.Button("Review placement", id="studio-content-review", className="studio-outline-button"),
            html.Button("Save placement", id="studio-content-save", className="studio-action"),
        ], className="studio-logic-actions"),
        html.Div(id="studio-content-status"),
    ]
    outline = [
        html.Div([
            html.Div([
                html.Span("⠿", className="studio-drag-handle", title="Drag to a subsection", **{"aria-hidden": "true"}),
                html.Button("Place it where suggested", id="studio-content-accept", className="studio-placement-accept",
                            title="Drag this card to a subsection or press Enter to use the suggested location"),
            ], className="studio-placement-card", **{"data-key": "insight"}),
        ], className="studio-placement-tray", **{"data-sortable": "insight"}),
        html.Div(id="studio-content-outline", className="studio-stack"),
        html.Div(id="studio-content-result"),
    ]
    children = [
        dcc.Store(id="studio-content-context"),
        dcc.Store(id="studio-content-drop"),
        dcc.Store(id="studio-content-revision", data=draft["updated_at"]),
        dcc.Store(id="studio-content-position", data=last),
        dcc.Store(id="studio-content-suggested-position"),
        html.Div([layout_studio_data_panel("Ask", fields), layout_studio_data_panel("See", outline)],
                 className="studio-data-work studio-story-work"),
    ]
    return layout_studio_logic_frame(draft, "content", "Place it in the pack",
                                     "Choose a subsection, set the rank and review the affected content processes.", children)


def layout_studio_content_impact(impact):
    return [
        html.H4("Affected content processes"),
        html.Ul([
            html.Li([html.Code(entry["id"]), *[html.Div(warning, className="studio-placement-warning")
                                               for warning in entry["warnings"]]])
            for entry in impact
        ]) if impact else html.P("No content process uses this definition."),
    ]


def layout_studio_content_outline(context, selected=None):
    if not context or not context.get("outline"):
        return html.P("This content definition has no sections.")
    return [
        html.H4("Pack outline"),
        *[
            html.Section([
                html.Button(
                    [func_studio_content_label(entry["section"]), " / ", func_studio_content_label(entry["subsection"])],
                    id={"type": "studio-content-section", "index": index}, n_clicks=0, className="studio-placement-target",
                    **{"aria-pressed": str(selected == index).lower()},
                ),
                html.Ul([
                    html.Li([
                        html.Code(row["Insight Process ID"]),
                        html.Span(f" Rank value {row['Insight Ranking Value']}") if row["Insight Ranking Value"] is not None else None,
                        html.Span(" · Use Flag is off", className="studio-placement-warning") if not row["Use Flag"] else None,
                    ])
                    for row in entry["rows"]
                ]),
            ], className="studio-placement-section", **{"data-sortable": "placement", "data-position": str(index),
                                                         "data-definition": context["definition_file"]})
            for index, entry in enumerate(context["outline"])
        ],
        *layout_studio_content_impact(context["impact"]),
    ]


def layout_studio_content_review(placement):
    row = placement["after"]
    return html.Div([
        html.H4("Placement"),
        html.P(["Update " if placement["before"] else "Add ", html.Code(row["Insight Process ID"]), " in ",
                func_studio_content_label(row["Section"]), " / ", func_studio_content_label(row["Subsection"]), "."]),
        html.P(f"Ranking value {row['Insight Ranking Value']} · scale {row['Insight Ranking Scaling']}"),
        *[html.P(warning, className="studio-placement-warning") for warning in placement["warnings"]],
        html.Code(placement["path"]),
    ], className="studio-stack")
