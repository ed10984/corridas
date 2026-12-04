"""Testes offline: sem Spark, credencial ou workspace."""

import re
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parent.parent
LAYERS = ("bronze", "silver", "gold")
SQL = sorted((REPO / "src").rglob("*.sql"))
DASHBOARDS = sorted((REPO / "src").rglob("*.lvdash.json"))
BUNDLE = yaml.safe_load((REPO / "databricks.yml").read_text(encoding="utf-8"))
PIPELINE = yaml.safe_load((REPO / "resources/pipeline.yml").read_text(encoding="utf-8"))
CONFIG = PIPELINE["resources"]["pipelines"]["medallion"]["configuration"]
CATALOGS = {t["variables"]["catalog"] for t in BUNDLE["targets"].values()}
CREATE = re.compile(
    r"CREATE\s+OR\s+REFRESH\s+(?:STREAMING\s+TABLE|MATERIALIZED\s+VIEW)\s+([^\s(;]+)", re.IGNORECASE
)


def name(path):
    return str(path.relative_to(REPO))


def test_cada_camada_tem_sql():
    assert {p.parent.name for p in SQL} == set(LAYERS)


@pytest.mark.parametrize("path", SQL, ids=name)
def test_pasta_define_a_camada(path):
    targets = CREATE.findall(path.read_text(encoding="utf-8"))
    assert targets, "arquivo sem CREATE OR REFRESH"
    for target in targets:
        parts = target.split(".")
        assert len(parts) == 2 and parts[0] == path.parent.name, target


@pytest.mark.parametrize("path", SQL, ids=name)
def test_placeholders_declarados(path):
    used = set(re.findall(r"\$\{(\w+)\}", path.read_text(encoding="utf-8")))
    assert used <= set(CONFIG), used - set(CONFIG)


@pytest.mark.parametrize("path", SQL + DASHBOARDS, ids=name)
def test_sem_catalogo_fixo(path):
    text = path.read_text(encoding="utf-8")
    found = [c for c in CATALOGS if re.search(rf"(?<![\w.])`?{re.escape(c)}`?\s*\.", text)]
    assert not found, f"catálogo fixo: {found}"
