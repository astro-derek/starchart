from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import starchart.query as query_module
from starchart.terminal import configure_logging


def write_catalog(path: Path) -> None:
    row = [
        "0001-0001",
        "123",
        "456",
        "Alp Ori",
        "",
        "",
        "3",
        "48",
        "0",
        "+",
        "24",
        "0",
        "0",
        "2.5",
        "999",
    ]
    path.write_text("|".join(row) + "\n", encoding="utf-8")


def write_ngc_catalog(path: Path) -> None:
    row = [
        "N",
        "1",
        "",
        "",
        "",
        "",
        "",
        "ORI",
        "5",
        "30",
        "0",
        "+",
        "10",
        "0",
        "0",
        "",
        "6.0",
        "",
        "",
        "",
        "",
        "",
        "Galaxy",
        "",
        '"M 1"',
    ]
    path.write_text(",".join(row) + "\n", encoding="utf-8")


def make_args(catalogue_path: Path, query: str, **overrides):
    values = {
        "catalogue": str(catalogue_path),
        "query": query,
        "mag": 6.0,
        "ngc_max": 9.0,
        "ngc": False,
        "process": False,
        "queryonly": True,
        "ra": 0.0,
        "dec": 0.0,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def test_query_matches_tycho_identifier(tmp_path: Path, monkeypatch) -> None:
    catalogue_path = tmp_path / "mini_catalog.dat"
    ngc_path = tmp_path / "ngc.csv"
    write_catalog(catalogue_path)
    write_ngc_catalog(ngc_path)
    monkeypatch.setattr(query_module, "open_data_file", lambda _: ngc_path.open(encoding="utf-8"))

    results = query_module.query(make_args(catalogue_path, "123"))

    assert len(results) == 1
    assert results[0][1] == "123"


def test_run_query_recenters_on_first_tycho_result(tmp_path: Path, monkeypatch) -> None:
    catalogue_path = tmp_path / "mini_catalog.dat"
    ngc_path = tmp_path / "ngc.csv"
    write_catalog(catalogue_path)
    write_ngc_catalog(ngc_path)
    monkeypatch.setattr(query_module, "open_data_file", lambda _: ngc_path.open(encoding="utf-8"))

    args = make_args(catalogue_path, "Alp", queryonly=False)

    found = query_module.run_query(args)

    assert found is True
    assert args.ra == 3.8
    assert args.dec == 24.0


def test_run_query_writes_results_to_stdout_and_logs_to_stderr(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    catalogue_path = tmp_path / "mini_catalog.dat"
    ngc_path = tmp_path / "ngc.csv"
    write_catalog(catalogue_path)
    write_ngc_catalog(ngc_path)
    monkeypatch.setattr(query_module, "open_data_file", lambda _: ngc_path.open(encoding="utf-8"))

    configure_logging()
    query_module.run_query(make_args(catalogue_path, "Alp"))

    captured = capsys.readouterr()
    assert "Alp Ori" in captured.out
    assert "query found 1 result(s):" in captured.err


def test_query_matches_ngc_when_tycho_disabled(tmp_path: Path, monkeypatch) -> None:
    catalogue_path = tmp_path / "mini_catalog.dat"
    ngc_path = tmp_path / "ngc.csv"
    write_catalog(catalogue_path)
    write_ngc_catalog(ngc_path)
    monkeypatch.setattr(query_module, "open_data_file", lambda _: ngc_path.open(encoding="utf-8"))

    results = query_module.query(make_args(catalogue_path, "N1", ngc=True))

    assert len(results) == 1
    assert results[0][0] == "N"
    assert results[0][1] == "1"
