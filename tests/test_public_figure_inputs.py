import csv
import importlib.util
from pathlib import Path
import pytest

SPEC=importlib.util.spec_from_file_location('public_figures',Path(__file__).parents[1]/'scripts/render_public_figures.py')
MODULE=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(MODULE)


def test_published_aggregates_are_complete_and_match_ci():
    metrics,ci=MODULE.load_aggregates(MODULE.TABLES)
    assert len(metrics['results'])==4 and len(ci['results'])==24
    assert metrics['results']['gemma_A']['tasks']['tallyqa']['languages']['vi']['valid']==3


def test_duplicate_aggregate_row_cannot_inflate_plot(tmp_path):
    for source in MODULE.TABLES.glob('*.csv'):(tmp_path/source.name).write_bytes(source.read_bytes())
    path=tmp_path/'task_language_metrics.csv'
    with path.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows+[rows[0]])
    with pytest.raises(ValueError,match='Duplicate'):MODULE.load_aggregates(tmp_path)
