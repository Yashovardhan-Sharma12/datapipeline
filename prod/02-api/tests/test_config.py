# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

# ----------------------------------------------------------------------------------------------------------------------
#%% Tests

service = Path(__file__).resolve().parents[1]
is_runner = service.name == "runner"
port_key = "RUNNER_PORT" if is_runner else "DATAPIPELINE_PORT"
token_key = "STUDIO_LLM_SVC_API_KEY" if is_runner else "GITHUB_TOKEN"
off_label = "Studio AI credentials off" if is_runner else "Query pull requests off"
token_value = "dotenv-test-key-61a42d090"


class DotenvConfigTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name) / ("runner" if is_runner else "prod/02-api")
        self.folder.mkdir(parents=True)
        shutil.copyfile(service / "config.py", self.folder / "config.py")
        shutil.copytree(service / "utils/logger", self.folder / "utils/logger")
        for filename, port in (("config.ini", 9231), ("config.local.ini", 9232)):
            section = "runner" if is_runner else "common"
            (self.folder / filename).write_text(f"[{section}]\n{port_key}={port}\n", encoding="utf-8")
        self.env = {key: value for key, value in os.environ.items() if key in {
            "PATH", "SystemRoot", "WINDIR", "TEMP", "TMP", "TZDATA", "LANG",
        }}

    def run_config(self, script="", **extra_env):
        return subprocess.run(
            [sys.executable, "-c", f"import config; print('PORT', config.{port_key}); {script}"],
            cwd=self.folder, env={**self.env, **extra_env}, text=True, capture_output=True, check=False,
        )

    def run_git(self, *args):
        return subprocess.run(["git", *args], cwd=self.folder, env=self.env, capture_output=True, check=True)

    def test_missing_and_empty_dotenv_start_with_feature_off(self):
        for content in (None, f"{token_key}=\n"):
            with self.subTest(content=content):
                if content is not None:
                    (self.folder / ".env").write_text(content, encoding="utf-8")
                result = self.run_config()
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("PORT 9232", result.stdout)
                self.assertIn(off_label, result.stdout)

    def test_precedence_and_log_scrubbing(self):
        identity = "STUDIO_LLM_SVC_ID=studio-test-identity\n" if is_runner else ""
        (self.folder / ".env").write_text(f"{port_key}=9233\n{token_key}={token_value}\n{identity}", encoding="utf-8")
        for env, expected in (({}, 9233), ({port_key: "9234"}, 9234)):
            with self.subTest(expected=expected):
                result = self.run_config(f"assert config.os.environ[{token_key!r}] == {token_value!r}", **env)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(f"PORT {expected}", result.stdout)
                self.assertIn(".env loaded | file=", result.stdout)
                logs = (self.folder / "application.log").read_text(encoding="utf-8")
                self.assertNotIn(token_value, logs + result.stdout + result.stderr)
                self.assertNotIn("studio-test-identity", logs + result.stdout + result.stderr)
        overridden = self.run_config(f"assert config.os.environ[{token_key!r}] == 'existing-value'", **{token_key: "existing-value"})
        self.assertEqual(overridden.returncode, 0, overridden.stderr)

    def test_tracked_dotenv_refuses_to_start_and_scrubs_value(self):
        (self.folder / ".env").write_text(f"{token_key}={token_value}\n", encoding="utf-8")
        self.run_git("init", "-q")
        self.run_git("add", "-f", ".env")
        result = self.run_config()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Tracked .env file", result.stdout)
        self.assertNotIn(token_value, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
