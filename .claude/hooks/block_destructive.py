#!/usr/bin/env python3
"""Hook PreToolUse: exit 2 bloqueia. Lista de bloqueio; não substitui permissões no Unity Catalog."""

import json
import re
import sys

RULES = [
    (r"\bbundle\b.*\bdestroy\b", "bundle destroy"),
    (r"\bbundle\b.*\bdeploy\b.*(--target[=\s]+|-t[=\s]*)['\"]?prod\b", "deploy em prod é só pela esteira"),
    (r"(--target[=\s]+|-t[=\s]*)['\"]?prod\b.*\bbundle\b.*\bdeploy\b", "deploy em prod é só pela esteira"),
    (r"\bDROP\s+(MATERIALIZED\s+VIEW|STREAMING\s+TABLE|TABLE|SCHEMA|CATALOG|VIEW|DATABASE|VOLUME|FUNCTION)\b", "DROP"),
    (r"\bTRUNCATE\b\s+(TABLE\s+)?\w", "TRUNCATE"),
    (r"\bDELETE\s+FROM\b", "DELETE"),
    (r"\bCREATE\s+OR\s+REPLACE\s+TABLE\b", "sobrescreve tabela"),
    (r"\bINSERT\s+OVERWRITE\b", "sobrescreve dados"),
    (r"\bdatabricks\b[^;&|]*\s(delete|permanent-delete)\b", "exclusão pela CLI"),
    (r"\brm\s+(-\S*[fr]|--force|--recursive)", "rm forçado ou recursivo"),
    (r"\bgit\s+push\b.*(--force|\s-f\b)", "push forçado"),
]
DESTRUCTIVE_ACTION = re.compile(r"^(delete|drop|destroy|remove|truncate)", re.IGNORECASE)


def block(reason: str) -> None:
    print(f"Bloqueado ({reason}). Peça a um humano.", file=sys.stderr)
    sys.exit(2)


def main() -> None:
    try:
        data = json.load(sys.stdin)
        tool = data["tool_name"]
        tool_input = data.get("tool_input") or {}
    except Exception:
        block("entrada ilegível")

    if tool == "Bash":
        text = tool_input.get("command", "")
    elif "databricks" in tool.lower():
        action = str(tool_input.get("action") or tool_input.get("operation") or "")
        if DESTRUCTIVE_ACTION.search(action) or DESTRUCTIVE_ACTION.search(tool.split("__")[-1]):
            block("ação destrutiva via MCP")
        text = " ".join(str(v) for v in tool_input.values())
    else:
        sys.exit(0)

    text = re.sub(r"\\\n|\s+", " ", text)
    for pattern, reason in RULES:
        if re.search(pattern, text, re.IGNORECASE):
            block(reason)
    sys.exit(0)


if __name__ == "__main__":
    main()
