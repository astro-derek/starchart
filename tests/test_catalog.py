from __future__ import annotations

from pathlib import Path

from starchart.catalog import iter_source_catalog_paths, runtime_catalog_path


def test_runtime_catalog_path_uses_tycho2_full_cache_name() -> None:
    path = runtime_catalog_path("data/tyc_catalog.dat")
    assert path.name == "tyc_catalog_with_suppl.bin"


def test_iter_source_catalog_paths_includes_tycho2_supplements(tmp_path: Path) -> None:
    main = tmp_path / "tyc_catalog.dat"
    suppl_1 = tmp_path / "suppl_1.dat"
    suppl_2 = tmp_path / "suppl_2.dat"
    main.write_text("", encoding="utf-8")
    suppl_1.write_text("", encoding="utf-8")
    suppl_2.write_text("", encoding="utf-8")

    sources = list(iter_source_catalog_paths(main))
    assert sources == [main, suppl_1, suppl_2]


def test_iter_source_catalog_paths_skips_missing_supplements(tmp_path: Path) -> None:
    main = tmp_path / "tyc_catalog.dat"
    main.write_text("", encoding="utf-8")

    sources = list(iter_source_catalog_paths(main))
    assert sources == [main]
