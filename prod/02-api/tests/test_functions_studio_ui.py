# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
import unittest
from unittest.mock import patch

from dash._pages import _path_to_page

from functions.functions_api_client import ApiClientError
from functions.functions_studio_ui import (
    func_studio_ui_drafts, func_studio_ui_plan, func_studio_ui_plan_draft, func_studio_ui_plan_review, func_studio_ui_preview,
    func_studio_ui_search, studio_example, studio_stages,
)
from index import app
from layouts.layouts_studio_draft import layout_studio_draft_body
from layouts.layouts_studio_stage import layout_studio_stage_body

# ----------------------------------------------------------------------------------------------------------------------
#%% Tests


class StudioUiTests(unittest.TestCase):
    def test_home_draft_and_all_stage_routes_are_registered(self):
        for stage, *_ in studio_stages:
            with self.subTest(stage=stage):
                path = f"studio/repeat-contacts/{stage}"
                page, variables = _path_to_page(path)
                if stage in {"query", "definition", "index", "process", "chart", "insight", "content", "test", "dev", "prod"}:
                    self.assertEqual(page["module"], f"pages.studio_{stage}")
                    self.assertEqual(variables, {"draft_id": "repeat-contacts"})
                else:
                    self.assertEqual(page["module"], "pages.studio_stage")
                    self.assertEqual(variables, {"draft_id": "repeat-contacts", "stage": stage})
                self.assertTrue(layout_studio_stage_body(studio_example, stage, ""))
        draft, variables = _path_to_page("studio/repeat-contacts")
        self.assertEqual(draft["module"], "pages.studio_draft")
        self.assertEqual(variables, {"draft_id": "repeat-contacts"})
        self.assertTrue(layout_studio_draft_body(studio_example, ""))
        client = app.test_client()
        self.assertEqual(client.get("/studio").status_code, 200)
        self.assertEqual(client.get("/definitions").headers["Location"], "/studio")
        self.assertEqual(client.get("/_dash-dependencies").status_code, 200)

    def test_studio_search_and_unavailable_runner(self):
        with patch("functions.functions_studio_ui.func_studio_client_catalogue", return_value={
            "items": [{"item_id": "customer_count", "kind": "process", "key": "process/customer_count"}],
        }) as catalogue:
            options, selected, error = func_studio_ui_search("ccec", " count ", "process", "process/customer_count")
        catalogue.assert_called_once_with("ccec", q="count", kind="process")
        self.assertEqual(options[0]["label"], "customer_count · process")
        self.assertEqual(selected, "process/customer_count")
        self.assertFalse(error)
        with patch("functions.functions_studio_ui.func_studio_client_drafts", side_effect=ApiClientError("Offline")):
            drafts, status = func_studio_ui_drafts("Example")
        self.assertEqual(drafts, [studio_example])
        self.assertEqual(status, "Offline")

    def test_preview_passes_engine_errors_to_the_view(self):
        with patch("functions.functions_studio_ui.func_studio_client_preview", return_value={
            "status": "error", "messages": ["WARNING - engine"],
        }):
            self.assertEqual(func_studio_ui_preview("ccec", "process/test"), (None, ["WARNING - engine"]))

    def test_proxy_blocks_future_mutation_routes(self):
        client = app.test_client()
        with patch("routes.routes_contentgen.func_studio_client_proxy") as proxy:
            for path in ("studio/recipes/unknown", "studio/drafts/11111111-1111-4111-8111-111111111111/delete",
                         "studio/release/dev"):
                self.assertEqual(client.post("/contentgen/" + path, json={}).status_code, 404)
            proxy.assert_not_called()

    def test_local_git_pull_ignores_forwarded_address(self):
        client = app.test_client()
        with patch("routes.routes_contentgen.func_git_pull", return_value=True) as pull:
            denied = client.post("/git/pull", headers={"X-Forwarded-For": "127.0.0.1"},
                                 environ_overrides={"REMOTE_ADDR": "192.0.2.10"})
            self.assertEqual(denied.status_code, 403)
            pull.assert_not_called()
            allowed = client.post("/git/pull")
            self.assertEqual(allowed.json, {"status": "ok", "pulled": True})
            pull.assert_called_once_with()

    def test_prod_query_static_check_accepts_local_read_only_sql(self):
        client = app.test_client()
        self.assertEqual(client.post("/git/check-query", json={"sql": "SELECT 1 AS contacts"}).status_code, 200)
        self.assertEqual(client.post("/git/check-query", json={"sql": "DELETE FROM contact_counts"}).status_code, 400)
        response = client.post("/git/check-query", json={"sql": "SELECT 1"},
                               headers={"Forwarded": "for=192.0.2.10"})
        self.assertEqual(response.status_code, 403)

    def test_plan_review_applies_edits_for_the_same_project_and_brief(self):
        plan = {"steps": [{"stage": "process", "action": "new", "summary": "Build the weekly table."}]}
        with patch("functions.functions_studio_ui.func_studio_client_plan", return_value={
            "outcome": "fallback", "plan": plan,
        }):
            result, message = func_studio_ui_plan("Test runner", "ccec", " Repeat contacts ")
        self.assertEqual(result, plan)
        self.assertEqual(message, "A standard plan is ready to edit.")
        context = {"project": "ccec", "brief": "Repeat contacts"}
        edited = [{**plan["steps"][0], "action": "reuse", "item_id": "by_area"}]
        self.assertEqual(func_studio_ui_plan_draft(context, "ccec", "Repeat contacts", edited)["steps"], edited)
        with self.assertRaisesRegex(ValueError, "Update the plan"):
            func_studio_ui_plan_draft(context, "different-project", "Repeat contacts", edited)

    def test_plan_review_records_edits_and_explicit_dismissals(self):
        original = [{"stage": "process", "action": "new", "summary": "Build", "item_id": None}]
        context = {"run_by": "Operator", "version": 2, "steps": original}
        with patch("functions.functions_studio_ui.func_studio_client_plan_review") as record:
            func_studio_ui_plan_review("Operator", context, "edited", {"steps": original})
            record.assert_not_called()
            func_studio_ui_plan_review("Operator", context, "edited", {"steps": [{**original[0], "summary": "Edit"}]})
            func_studio_ui_plan_review("Operator", context, "discarded")
            self.assertEqual([call.args for call in record.call_args_list], [("Operator", "edited", 2), ("Operator", "discarded", 2)])

    def test_studio_schedule_checks_active_prod_handoffs(self):
        client = app.test_client()
        with patch("routes.routes_contentgen.ENV_NAME", "prod"):
            with patch("routes.routes_contentgen.CONTENTGEN_RUNNER_ENABLED", False):
                self.assertFalse(client.post("/git/studio-schedule", json={}).json["ready"])
            paused = {"days": "daily", "paused": True, "run_contentgen": True}
            with (patch("routes.routes_contentgen.CONTENTGEN_RUNNER_ENABLED", True),
                  patch("functions.functions_schedules.func_schedules_read_config", return_value={"schedules": [paused]})):
                self.assertFalse(client.post("/git/studio-schedule", json={}).json["ready"])
                paused["paused"] = False
                self.assertTrue(client.post("/git/studio-schedule", json={}).json["ready"])
                self.assertEqual(client.post("/git/studio-schedule", json={}, headers={"Forwarded": "for=192.0.2.8"}).status_code, 403)
