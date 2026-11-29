# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
import base64
import io
import unittest
from unittest.mock import patch

from dash._pages import _path_to_page

from functions.functions_api_client import ApiClientError
from functions.functions_studio_client import func_studio_client_pipeline_input
from functions.functions_studio_ui_data import (
    func_studio_ui_data_ai, func_studio_ui_data_files, func_studio_ui_data_input, func_studio_ui_data_join,
    func_studio_ui_data_save_index, func_studio_ui_data_undo,
)
from index import app

# ----------------------------------------------------------------------------------------------------------------------
#%% Tests

draft = {"draft_id": "11111111-1111-4111-8111-111111111111", "updated_at": "fixture-time"}
csv_text = b"area,contacts\nClubcard,12\n"


class StudioDataUiTests(unittest.TestCase):
    def test_input_route_and_pipeline_file_picker(self):
        page, variables = _path_to_page("studio/11111111-1111-4111-8111-111111111111/input")
        self.assertEqual(page["module"], "pages.studio_input")
        self.assertEqual(variables["draft_id"], draft["draft_id"])
        with patch("functions.functions_studio_ui_data.func_studio_client_pipeline_files", return_value=[
            {"name": "ordinary.csv", "size": 5}, {"name": "huge.csv", "size": 10**9},
        ]) as files:
            self.assertEqual(func_studio_ui_data_files("dev", "pipeline")[0],
                             [{"label": "ordinary.csv", "value": "ordinary.csv"}])
            self.assertEqual(func_studio_ui_data_files("dev", "upload")[0], [])
            files.assert_called_once_with("dev")

    def test_pipeline_download_is_bounded_and_uses_the_exact_csv_route(self):
        with patch("functions.functions_studio_client.func_api_client_open", return_value=io.BytesIO(csv_text)) as download:
            self.assertEqual(base64.b64decode(func_studio_client_pipeline_input("prod", "counts file.csv")), csv_text)
            download.assert_called_once_with("prod", "/download-output/counts%20file.csv", download=True)
        with self.assertRaises(ValueError):
            func_studio_client_pipeline_input("dev", "../counts.csv")

    def test_upload_forwards_csv_contents_and_revision(self):
        encoded = base64.b64encode(csv_text).decode()
        with patch("functions.functions_studio_ui_data.func_studio_client_action", return_value={"draft": draft}) as save:
            href, message = func_studio_ui_data_input("Name", draft, "upload", "dev", None,
                                                      "data:text/csv;base64," + encoded, "counts.csv")
        self.assertEqual(href, "/studio/" + draft["draft_id"] + "/definition")
        self.assertEqual(message, "")
        save.assert_called_once_with(draft["draft_id"], "input", "Name", draft["updated_at"], filename="counts.csv",
                                     provenance="upload", encoded=encoded)

    def test_ai_preserves_manual_values_and_undo_restores_selected_edits(self):
        raw = {"column_name": "contacts", "display_name": "Contacts", "style_format": "{:,.0f}", "style_color": None,
               "calculation_expression": "existing", "use_flag": True}
        drafted = {**raw, "display_name": "Contacts handled", "calculation_expression": "model change"}
        with patch("functions.functions_studio_ui_data.func_studio_client_columns", return_value={
            "rows": [drafted], "suggested": ["contacts"], "outcome": "accepted",
        }):
            rows, info, _ = func_studio_ui_data_ai("Name", draft, [raw])
        self.assertEqual(rows[0]["display_name"], "Contacts handled")
        self.assertEqual(rows[0]["calculation_expression"], "existing")
        self.assertEqual(func_studio_ui_data_undo(rows, info, [0])[0], [raw])

    def test_merge_choices_and_worker_diagnostics(self):
        result = func_studio_ui_data_join({"own": ["week", "area"], "targets": {"calendar": ["week", "date"]}},
                                         "calendar", ["week", "bad"], ["date", "week"])
        self.assertEqual(result, (["week"], ["week"], ["date"], ["date"], False))
        with patch("functions.functions_studio_ui_data.func_studio_ui_data_action",
                   side_effect=ApiClientError("Check failed", 422, ["Worker warning"])):
            self.assertEqual(func_studio_ui_data_save_index("Name", draft, None, [], [], "left", None),
                             (None, "Check failed", ["Worker warning"]))

    def test_public_proxy_forwards_column_recipe_and_keeps_diagnostics(self):
        with patch("routes.routes_contentgen.func_studio_client_proxy",
                   side_effect=ApiClientError("Check failed", 422, ["Worker warning"])) as proxy:
            result = app.test_client().post("/contentgen/studio/recipes/columns", json={})
        self.assertEqual(result.status_code, 422)
        self.assertEqual(result.json["details"], ["Worker warning"])
        self.assertEqual(proxy.call_args.args[0], "studio/recipes/columns")
