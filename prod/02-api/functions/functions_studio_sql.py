# ----------------------------------------------------------------------------------------------------------------------
#%% Log
import os
from utils.logger.logger import log_message
log_message(f"File: {os.path.relpath(__file__)}", 'INFO')

# ----------------------------------------------------------------------------------------------------------------------
#%% Import Packages
import re
import threading
import time
from pathlib import PureWindowsPath
from uuid import UUID

from functions.functions_git import func_git_open_query_pr, func_git_query_hash
from functions.functions_queries import func_queries_validate_text
from functions.functions_sql_execution import QUERY_SOURCES
from functions.functions_sql_test import func_sql_test_execute, func_sql_test_safety_error, func_sql_test_tokens

# ----------------------------------------------------------------------------------------------------------------------
#%% Configure

identifier = re.compile(r"[A-Z_][A-Z0-9_]*")
filename_pattern = re.compile(r"[a-z][a-z0-9_]{0,79}\.sql")
clause_end = {"WHERE", "GROUP", "HAVING", "ORDER", "UNION", "INTERSECT", "EXCEPT", "OFFSET"}
blocked = {"ALTER", "APPLY", "BEGIN", "CREATE", "DECLARE", "DELETE", "DROP", "IF", "INSERT", "INTO", "NEXT",
           "PRINT", "FOR", "OPTION", "SELECTINTO", "SET", "TRUNCATE", "UPDATE", "WAITFOR", "XLOCK", "UPDLOCK", "TABLOCKX"}
row_limit = 2000
test_receipts = {}
test_receipts_lock = threading.Lock()

# ----------------------------------------------------------------------------------------------------------------------
#%% Functions


def func_studio_sql_name(word):
    return word[1:-1] if word.startswith("[") and word.endswith("]") else word


def func_studio_sql_ctes(words):
    names = set()
    index = 1
    while index < len(words) and identifier.fullmatch(func_studio_sql_name(words[index])):
        name = func_studio_sql_name(words[index])
        index += 1
        if words[index:index + 1] == ["("]:
            while index < len(words) and words[index] != ")":
                index += 1
            index += 1
        if words[index:index + 2] != ["AS", "("]:
            break
        names.add(name)
        index += 2
        depth = 1
        while index < len(words) and depth:
            depth += (words[index] == "(") - (words[index] == ")")
            index += 1
        if words[index:index + 1] != [","]:
            break
        index += 1
    return names


def func_studio_sql_validate(sql, tables):
    if error := func_sql_test_safety_error(sql):
        raise ValueError(error["message"])
    words = [word for word, _ in func_sql_test_tokens(sql)]
    while words and words[0] == ";":
        words.pop(0)
    while words and words[-1] == ";":
        words.pop()
    if not words or words[0] not in {"SELECT", "WITH"} or ";" in words or blocked.intersection(words):
        raise ValueError("Use one read-only SELECT, optionally with common table expressions.")
    allowed = {table.upper() for table in tables} | (func_studio_sql_ctes(words) if words[0] == "WITH" else set())
    scopes = [{"from": False, "select": False}]
    for index, word in enumerate(words):
        scope = scopes[-1]
        if word == "(":
            if words[index - 2:index - 1] == ["."]:
                raise ValueError("Use built-in SQL functions only.")
            scopes.append({"from": False, "select": False})
        elif word == ")" and len(scopes) > 1:
            scopes.pop()
        elif word == "SELECT":
            if scope["select"] and not set(words[max(0, index - 2):index]).intersection({"UNION", "EXCEPT", "INTERSECT"}):
                raise ValueError("Use one read-only result set.")
            scope["select"] = True
        elif word in clause_end:
            scope["from"] = False
        elif word == "," and scope["from"]:
            raise ValueError("Use explicit JOIN clauses for table references.")
        elif word in {"FROM", "JOIN"} and scope["select"]:
            scope["from"] = True
            following = words[index + 1:]
            if following[:2] in (["(", "SELECT"], ["(", "WITH"]):
                continue
            parts = []
            offset = 0
            while offset < len(following) and identifier.fullmatch(func_studio_sql_name(following[offset])):
                parts.append(func_studio_sql_name(following[offset]))
                offset += 1
                if following[offset:offset + 1] != ["."]:
                    break
                offset += 1
            if ".".join(parts) not in allowed or following[offset:offset + 1] in (["("], ["."]):
                raise ValueError("Reference only selected catalogue tables or common table expressions.")


def func_studio_sql_payload(data):
    if not isinstance(data, dict) or set(data) != {"source", "filename", "sql", "tables"}:
        raise ValueError("Choose a source and SQL filename, and enter a query.")
    source, filename, tables = data["source"], data["filename"], data["tables"]
    if not isinstance(source, str) or source not in QUERY_SOURCES:
        raise ValueError("Choose Customer or Colleague.")
    if not isinstance(filename, str) or not filename_pattern.fullmatch(filename) or PureWindowsPath(filename).is_reserved():
        raise ValueError("Enter a filename like weekly_contacts.sql.")
    if not isinstance(tables, list) or len(tables) > 6 or any(not isinstance(name, str) or not re.fullmatch(
        r"[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*){2}", name, re.I | re.ASCII,
    ) for name in tables):
        raise ValueError("Choose up to six catalogue tables.")
    sql = func_queries_validate_text(data["sql"])
    func_studio_sql_validate(sql, tables)
    return source, filename, sql


def func_studio_sql_test(data):
    source, filename, sql = func_studio_sql_payload(data)
    result = func_sql_test_execute(source, filename, sql, row_limit=row_limit)
    if result["status"] in {"success", "empty"}:
        with test_receipts_lock:
            now = time.monotonic()
            for key, (expiry, _) in list(test_receipts.items()):
                if expiry < now:
                    del test_receipts[key]
            if len(test_receipts) >= 512:
                del test_receipts[next(iter(test_receipts))]
            test_receipts[result["test_id"]] = (now + 24 * 3600, (source, filename, tuple(data["tables"]), func_git_query_hash(sql)))
    return result


def func_studio_sql_pr(data):
    if not isinstance(data, dict):
        raise ValueError("Choose a tested query.")
    draft_id = data.get("draft_id")
    run_by = data.get("run_by")
    test_id = data.get("test_id")
    if not isinstance(draft_id, str) or str(UUID(draft_id)) != draft_id:
        raise ValueError("Invalid Studio draft ID.")
    if not isinstance(run_by, str) or not run_by.strip().isprintable() or len(run_by) > 100:
        raise ValueError("Enter the operator's name.")
    payload = {key: value for key, value in data.items() if key not in {"run_by", "draft_id", "test_id"}}
    source, filename, sql = func_studio_sql_payload(payload)
    with test_receipts_lock:
        expiry, tested = test_receipts.get(test_id, (0, None)) if isinstance(test_id, str) else (0, None)
    if expiry < time.monotonic() or tested != (source, filename, tuple(data["tables"]), func_git_query_hash(sql)):
        raise ValueError("Run the rollback test again before opening the pull request.")
    path = QUERY_SOURCES[source]["folder"] / filename
    conflicts = [other["folder"] / filename for key, other in QUERY_SOURCES.items() if key != source]
    return func_git_open_query_pr(path, sql, f"Add {filename} for Studio", run_by.strip(),
                                 studio_branch=f"studio/{draft_id}-dev-query", studio_conflicts=conflicts)
