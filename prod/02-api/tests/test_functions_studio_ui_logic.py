# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
import unittest
from unittest.mock import patch

from functions.functions_api_client import ApiClientError
from functions.functions_studio_ui_logic import (
    func_studio_ui_logic_build, func_studio_ui_logic_chart_mapping, func_studio_ui_logic_chart_payload,
    func_studio_ui_logic_format, func_studio_ui_logic_process_payload, func_studio_ui_logic_recipe,
)
from layouts.layouts_studio_logic import layout_studio_logic_figure
from layouts.layouts_studio_process import layout_studio_process_table

# ----------------------------------------------------------------------------------------------------------------------
#%% Tests


class StudioLogicUiTests(unittest.TestCase):
    def test_editor_uses_spec_keys_and_reads_table_values(self):
        table = layout_studio_process_table("values", [("Value ID", "item_id", False)], [{"item_id": "first"}])
        self.assertEqual(table.columns, [{"id": "item_id", "name": "Value ID"}])
        self.assertEqual(table.data, [{"item_id": "first"}])

    def test_process_payload_keeps_group_metrics_filters_sort_and_extracts(self):
        payload = func_studio_ui_logic_process_payload(
            {"periods": {"counts": [{"value": "latest", "expression": "week == @{latest}"}]}},
            item_id=" weekly ", reuse_id=None, data_id="counts", groups=["area"], metrics=["contacts"],
            outputs=["contacts", "area"], period="latest", before="area != 'X'", after="contacts > 10",
            sort=[{"column": "contacts", "direction": "desc"}], limit=3, global_filters=["include"],
            values=[{"item_id": "head", "template_id": "first_row", "column": "contacts"},
                    {"item_id": "tail", "template_id": "count_rows", "column": "ignored"}],
        )
        self.assertEqual(payload["item_id"], "weekly")
        self.assertEqual(payload["spec"]["preagg_filter_condition"], "(week == @{latest}) and (area != 'X')")
        self.assertEqual(payload["spec"]["output_columns_list"], ["contacts", "area"])
        self.assertEqual(payload["spec"]["sort_columns_dict"], {"contacts": "desc"})
        self.assertEqual(payload["values"][1]["spec"]["parameters"], {"process": "weekly"})

    def test_reuse_payload_ignores_new_form_fields(self):
        self.assertEqual(func_studio_ui_logic_process_payload(
            {}, item_id=None, reuse_id="old", data_id=None, groups=None, metrics=None, outputs=None, period=None,
            before=None, after=None, sort=None, limit=None, global_filters=None, values=[],
        ), {"reuse_id": "old", "values": []})

    def test_chart_roles_only_offer_measures_and_hidden_fields_are_ignored(self):
        context = {"processes": {"sample": {"columns": {
            "area": {"kind": "Dimension", "display": "Area"},
            "counts": {"kind": "Measure", "display": "Contacts"},
        }}}}
        fields = func_studio_ui_logic_chart_mapping(context, "sample", "ranked_bars")
        self.assertEqual(fields[1][1], [{"label": "Contacts (counts)", "value": "counts"}])
        self.assertEqual(fields[3][2], {"display": "none"})
        payload = func_studio_ui_logic_chart_payload("figure", "sample", "ranked_bars", "Ranked contacts",
                                                    {"label": "area", "value": "counts", "x": "hidden"})
        self.assertEqual(payload["spec"]["column_mapping"], {"process": "sample", "label": "area", "value": "counts"})

    def test_worker_errors_and_ai_fallback_reach_the_form(self):
        with patch("functions.functions_studio_ui_logic.func_studio_client_action",
                   side_effect=ApiClientError("Check failed", 422, ["Worker warning"])):
            self.assertEqual(func_studio_ui_logic_build("chart", "Name", "draft", "revision", {}, True),
                             (None, "revision", "Check failed", ["Worker warning"]))
        with patch("functions.functions_studio_ui_logic.func_studio_client_recipe",
                   return_value={"outcome": "fallback", "spec": None}):
            self.assertIn("manually", func_studio_ui_logic_recipe("chart", "Name", "draft", "revision")[1])

    def test_preview_uses_the_pack_axis_and_trace_values(self):
        metadata = {"rate": {"format": "{:,.1%}"}, "change": {"format": "[>0]+{:,.1%};[<0]-{:,.1%};-"}}
        item = {"data": [{"type": "bar", "x": [0.1], "y": ["GHS"], "customdata": [0.002]}],
                "layout": {"width": 1200, "title": {"text": "Rate"}}}
        graph = layout_studio_logic_figure(item, metadata, "ranked_bars", {"value": "rate", "change": "change"})
        self.assertNotIn("width", graph.figure["layout"])
        self.assertNotIn("tickformat", graph.figure["layout"]["xaxis"])
        self.assertEqual(graph.figure["data"], item["data"])
        self.assertTrue(graph.figure["layout"]["yaxis"]["automargin"])
        self.assertEqual(graph.style["height"], "300px")
        self.assertEqual(func_studio_ui_logic_format(None, {}), "—")
