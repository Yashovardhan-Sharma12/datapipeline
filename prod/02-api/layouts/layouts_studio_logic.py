# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
from dash import dcc, html

from functions.functions_studio_ui_logic import func_studio_ui_logic_format
from layouts.layouts_studio_data import layout_studio_data_panel
from layouts.layouts_studio_map import layout_studio_map

# ----------------------------------------------------------------------------------------------------------------------
#%% Layouts


def layout_studio_logic_frame(draft, stage, heading, description, children):
    base = f"/studio/{draft['draft_id']}"
    previous, next_stage = {"process": ("index", "chart"), "chart": ("process", "insight"),
                            "insight": ("chart", "content"), "content": ("insight", "test"),
                            "test": ("content", "dev"), "dev": ("test", "prod"), "prod": ("dev", None)}[stage]
    if draft["draft_id"] == "repeat-contacts":
        children = layout_studio_data_panel("Repeat contacts example", [
            html.P("Create a draft to build and test this stage."),
            dcc.Link("Studio drafts", href="/studio#studio-home-new"),
        ])
    return [
        dcc.Link(draft["title"], href=base),
        html.Div(layout_studio_map(draft, current=stage, compact=True), id=f"studio-{stage}-map"),
        html.Header([html.H2(heading), html.P(description)], className="studio-stage-heading"),
        html.Div(children) if isinstance(children, list) else children,
        html.Nav([dcc.Link("Back", href=f"{base}/{previous}"),
                  dcc.Link(f"Next · {next_stage.title()}", href=f"{base}/{next_stage}", className="studio-action")
                  if next_stage else None],
                 className="studio-next", **{"aria-label": "Stage navigation"}),
    ]


def layout_studio_logic_table(columns, rows, metadata):
    def cell(value, name):
        column = metadata.get(name, {})
        color = column.get("color") or ""
        critical = type(value) in (int, float) and (("[>0]red" in color and value > 0) or ("[<0]red" in color and value < 0))
        return html.Td(func_studio_ui_logic_format(value, column), className="studio-negative" if critical else "")

    return html.Div(html.Table([
        html.Thead(html.Tr([html.Th(str(metadata.get(name, {}).get("display", name)).strip(), scope="col") for name in columns])),
        html.Tbody([html.Tr([cell(value, name) for name, value in zip(columns, row)]) for row in rows[:25]]),
    ]), className="studio-table", tabIndex=0, **{"aria-label": "ContentGen preview table"})


def layout_studio_logic_figure(item, metadata, template, mapping):
    if "data" in item and "layout" in item:
        layout = dict(item["layout"])
        for dimension in ("width", "height"):
            layout.pop(dimension, None)
        layout.update(autosize=True, margin={**layout.get("margin", {}), "l": 48, "r": 24, "t": 52, "b": 42})
        for axis in ("xaxis", "yaxis", "yaxis2"):
            if axis in layout or axis != "yaxis2":
                layout[axis] = {**layout.get(axis, {}), "automargin": True}
        return dcc.Graph(figure={**item, "layout": layout}, config={"displayModeBar": False}, responsive=True,
                         className="studio-chart-preview", style={"width": "100%", "height": "300px", "minWidth": 0})
    columns = list(item)
    if template == "table_with_changes":
        columns = [mapping[role] for role in ("label", "value", "change")]
    return layout_studio_logic_table(columns, list(zip(*(item[column] for column in columns))), metadata)


def layout_studio_logic_result(preview, *, chart=None):
    if not preview:
        return None
    item_id = preview["item_id"]
    values, metadata = preview["values"], preview["columns"]
    item = values[item_id]
    similar = preview.get("similar", [])
    filters = []
    if similar:
        filters.append(html.Details([
            html.Summary("Similar Library items"),
            html.Ul([html.Li([html.Code(entry["item_id"]), " · ", entry["data_id"], " · ",
                              "Equivalent process" if entry["equivalent"] else f"{entry['shared_columns']} shared columns"])
                     for entry in similar]),
            html.P("Choose a Library process in Ask to reuse it."),
        ]))
    if chart:
        spec = chart["spec"]
        result = [layout_studio_logic_figure(item, metadata, spec["template_id"], spec["column_mapping"])]
        if spec["template_id"] == "table_with_changes":
            result.insert(0, html.H4(spec["title"]))
    else:
        count = item.get("row_count", len(item["rows"]))
        count_text = f"{count:,} rows" if count <= len(item["rows"]) else f"Showing {len(item['rows'])} of {count:,} rows"
        result = [html.P(count_text), layout_studio_logic_table(item["columns"], item["rows"], metadata)]
        if len(values) > 1:
            result.extend([html.H4("Values for sentences"), html.Dl([
                child for key, value in values.items() if key != item_id for child in (html.Dt(key), html.Dd(str(value)))
            ], className="studio-index-preview")])
    return html.Div([
        html.H4(item_id),
        layout_studio_logic_audience_result(preview),
        html.P("Included calculation inputs: " + ", ".join(preview["added_inputs"])) if preview.get("added_inputs") else None,
        *filters, *result,
        html.P(f"ContentGen completed in {preview['seconds']:g} seconds."),
        html.Details([
            html.Summary("File"),
            html.Code(preview["path"]),
            html.Pre(preview["file"], className="studio-output"),
        ]),
    ], className="studio-stack")


def layout_studio_logic_status(message, details=()):
    details = details or ()
    excerpt = [str(line)[:380] for line in details[:20]]
    return [html.P(message, role="status"), html.Details([
        html.Summary("Engine diagnostics"), html.Pre("\n".join(excerpt), className="studio-output studio-engine-error"),
        html.P("More diagnostics are in the engine log.") if len(details) > len(excerpt) else None,
    ], open=True) if excerpt else None]


def layout_studio_logic_audience(stage, context, draft):
    return [html.Label("Preview content process", htmlFor=f"studio-{stage}-audience"), dcc.Dropdown(
        id=f"studio-{stage}-audience", options=[{"label": "Unfiltered source preview", "value": ""},
                                               *[{"label": value, "value": value} for value in context.get("audience_processes", [])]],
        value=draft["items"].get("preview_audience") or "", clearable=False,
    )]


def layout_studio_logic_audience_result(preview):
    scope = preview.get("audience")
    return html.P(f"Audience preview · {scope['process']} / {scope['key']}" if scope else
                  "Unfiltered source preview. Choose a content process to check its audience filters.")
