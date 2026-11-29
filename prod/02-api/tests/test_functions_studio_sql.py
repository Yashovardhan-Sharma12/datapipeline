# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from uuid import uuid4

from functions import functions_git as git, functions_sql_test as preview, functions_studio_sql as sql
from functions.functions_studio_ui_query import func_studio_ui_query_actions
from index import app

# ----------------------------------------------------------------------------------------------------------------------
#%% Tests


class StudioSqlTests(unittest.TestCase):
    def test_query_pull_request_stages_the_new_file_in_a_temporary_worktree(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            repo = root / "checkout"
            repo.mkdir()
            origin = root / "origin.git"

            def vcs(*args, cwd=repo):
                return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout

            vcs("init", "-b", "main")
            vcs("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "--allow-empty", "-m", "Fixture")
            vcs("init", "--bare", "-b", "main", str(origin), cwd=root)
            vcs("remote", "add", "origin", str(origin))
            vcs("push", "origin", "main")
            branch = "studio/fixture-dev-query"
            reply = {"number": 12, "title": "Add Studio query", "head": {"ref": branch}}
            relative = "src/dev/01-queries/01-customer/02-queries/01-active/weekly_fixture.sql"
            with (patch.object(git, "git_repo_path", repo), patch.object(git, "func_git_origin_repo", return_value=("fixture/pipeline", False)),
                  patch.object(git, "func_config_github_token", return_value="fixture"),
                  patch.object(git, "func_git_github_request", return_value=reply)):
                result = git.func_git_open_query_pr(repo / relative, "SELECT 1 AS contacts\n", "Add Studio query", "Tester", studio_branch=branch)
            self.assertEqual(result["pull_request"]["number"], 12)
            self.assertEqual(result["commit"], vcs("rev-parse", branch, cwd=origin).strip())
            self.assertEqual(vcs("show", f"{branch}:{relative}", cwd=origin), "SELECT 1 AS contacts\n")
            self.assertFalse((repo / relative).exists())

    def test_selected_tables_ctes_and_read_only_scope(self):
        tables = ["Fixture.Reporting.Contacts", "Fixture.Reporting.Calendar"]
        sql.func_studio_sql_validate(
            "WITH weekly AS (SELECT c.week, COUNT(*) AS contacts FROM [Fixture].[Reporting].[Contacts] c "
            "JOIN Fixture.Reporting.Calendar cal ON c.week = cal.week GROUP BY c.week), "
            "final AS (SELECT week, contacts FROM weekly WHERE contacts > 0) SELECT * FROM final;", tables,
        )
        for text in (
            "SELECT * FROM Private.Reporting.Users", "SELECT * FROM Fixture.Reporting.Contacts, Private.Reporting.Users",
            "SELECT * FROM (SELECT * FROM Private.Reporting.Users) q", "SELECT * FROM linked.Fixture.Reporting.Contacts",
            "SELECT 1; SELECT 2", "SELECT 1 SELECT 2", "SELECT 1 INTO #local", "SELECT 1; COMMIT", "SELECT dbo.other()",
            "SELECT * FROM Fixture.Reporting.Contacts FOR SYSTEM_TIME ALL, Private.Reporting.Users",
        ):
            with self.subTest(text=text), self.assertRaises(ValueError):
                sql.func_studio_sql_validate(text, tables)

    def test_dev_local_route_rolls_back_and_requires_current_receipt(self):
        payload = {"source": "customer", "filename": "weekly_fixture.sql", "sql": "SELECT 1 AS contacts", "tables": []}
        connector = SimpleNamespace(engine=SimpleNamespace(url=SimpleNamespace(query={"odbc_connect": "fixture"})))
        connection = Mock()
        connection.cursor.return_value.description = [("contacts",)]
        connection.cursor.return_value.fetchmany.return_value = [(1,), (2,)]
        client = app.test_client()
        endpoint = "/git/studio-query/"
        self.assertEqual(client.post(endpoint + "test", json=payload).status_code, 403)
        with (patch("routes.routes_contentgen.ENV_NAME", "dev"),
              patch.dict(sql.QUERY_SOURCES, {"customer": {**sql.QUERY_SOURCES["customer"], "conn": connector}}, clear=True),
              patch.object(preview.mssql.pyodbc, "connect", return_value=connection),
              patch.object(sql, "test_receipts", {}),
              patch.object(sql, "func_git_open_query_pr", return_value={"status": "opened"}) as publish):
            extra = {"run_by": "Tester", "draft_id": str(uuid4())}
            self.assertEqual(client.post(endpoint + "pr", json={**payload, **extra}).status_code, 400)
            self.assertEqual(client.post(endpoint + "test", json=payload, headers={"Forwarded": "for=192.0.2.1"}).status_code, 403)
            result = client.post(endpoint + "test", json=payload).json
            connection.rollback.assert_called_once()
            connection.commit.assert_not_called()
            self.assertEqual(result["rows"], [[1], [2]])
            tested = {**payload, **extra, "test_id": result["test_id"]}
            self.assertEqual(client.post(endpoint + "pr", json={**tested, "sql": "SELECT 3 AS contacts"}).status_code, 400)
            publish.assert_not_called()
            self.assertEqual(client.post(endpoint + "pr", json=tested).status_code, 200)
            self.assertEqual(publish.call_args.kwargs["studio_branch"], f"studio/{extra['draft_id']}-dev-query")

    def test_ui_disables_release_and_snapshot_for_stale_sql(self):
        payload = {"source": "customer", "filename": "weekly_fixture.sql", "sql": "SELECT 1", "tables": []}
        context = {"tested": payload, "result": {"status": "success"}, "publication": None, "merge_state": None}
        self.assertEqual(func_studio_ui_query_actions(context, "customer", "weekly_fixture.sql", [], "SELECT 1"), (False, False, True))
        self.assertEqual(func_studio_ui_query_actions(context, "customer", "weekly_fixture.sql", [], "SELECT 2"), (True, True, True))
        context["result"]["truncated"] = True
        self.assertEqual(func_studio_ui_query_actions(context, "customer", "weekly_fixture.sql", [], "SELECT 1"), (True, False, True))
