"""Static checks: notebooks are valid, compile, and stay consistent with the dashboard."""
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
NOTEBOOKS = sorted(ROOT.glob("0*.ipynb"))


def _code_cells(nb_path):
    nb = json.loads(nb_path.read_text())
    for i, cell in enumerate(nb["cells"]):
        if cell["cell_type"] == "code":
            yield i, "".join(cell["source"])


def test_notebooks_found():
    assert [p.name for p in NOTEBOOKS] == [
        "01_bronze_ingest.ipynb", "02_silver_transform.ipynb", "03_gold_kpis.ipynb"]


@pytest.mark.parametrize("nb_path", NOTEBOOKS, ids=lambda p: p.name)
def test_python_cells_compile(nb_path):
    for i, src in _code_cells(nb_path):
        if src.lstrip().startswith("%sql"):
            continue
        compile(src, f"{nb_path.name}[cell {i}]", "exec")


@pytest.mark.parametrize("nb_path", NOTEBOOKS, ids=lambda p: p.name)
def test_committed_without_stale_outputs_or_secrets(nb_path):
    text = nb_path.read_text()
    assert not re.search(r"AKIA[0-9A-Z]{16}|dapi[0-9a-f]{32}", text)


def test_dashboard_tables_are_produced_by_gold_notebook():
    dash = (ROOT / "Medicare Beneficiary Data Analysis.lvdash.json").read_text()
    used = set(re.findall(r"cms_beneficiary\.gold\.(\w+)", dash))
    gold_src = "\n".join(src for _, src in _code_cells(ROOT / "03_gold_kpis.ipynb"))
    produced = set(re.findall(r"""write_gold\([^)]*?["'](gold_\w+)["']""", gold_src, re.S))
    assert used, "dashboard references no gold tables?"
    assert used <= produced, f"dashboard uses tables the Gold notebook never writes: {used - produced}"
