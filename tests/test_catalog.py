from __future__ import annotations

from pathlib import Path

from starchart.catalog import (
    RUNTIME_CATALOG_RECORD_PM_BV,
    TYC2_HIP,
    TYC2_TYC,
    decode_binary_text,
    encode_runtime_record,
    iter_source_catalog_paths,
    load_hip_name_lookup,
    runtime_catalog_path,
    tycho2_hip,
)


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


def test_encode_runtime_record_tycho2_persists_hip_and_lookup_name() -> None:
    row = [""] * 24
    row[TYC2_TYC] = "0001 00058 1"
    row[TYC2_HIP] = "416"
    row[2] = "1.26466582"
    row[3] = "1.03770719"
    row[4] = "0.0"
    row[5] = "0.0"
    row[17] = "9.500"
    row[19] = "8.907"
    row[21] = "999"

    record = encode_runtime_record(row, tycho_name_lookup={"416": "44 Psc"})
    _, hip, name, *_ = RUNTIME_CATALOG_RECORD_PM_BV.unpack(record)

    assert decode_binary_text(hip) == "416"
    assert decode_binary_text(name) == "44 Psc"


def test_load_hip_name_lookup_reads_named_entries(tmp_path: Path) -> None:
    source = tmp_path / "tycho2_abbr_new2.dat"
    source.write_text(
        "0001 00058 1|416|225294|44 Psc|1|1|0|0|0|+|0|0|0|8.907|999\n"
        "0001 00062 1||| |1|1|0|0|0|+|0|0|0|12.523|999\n",
        encoding="utf-8",
    )

    lookup = load_hip_name_lookup(source)

    assert lookup == {"416": "44 Psc"}


def test_tycho2_hip_prefers_main_layout_column_when_present() -> None:
    row = [""] * 24
    row[TYC2_HIP] = "32349"
    assert tycho2_hip(row) == "32349"


def test_tycho2_hip_falls_back_to_abbr_layout_column() -> None:
    row = [""] * 4
    row[1] = "27989"
    assert tycho2_hip(row) == "27989"


def test_encode_runtime_record_tycho2_uses_tyc_name_lookup_when_hip_missing() -> None:
    row = [""] * 26
    row[TYC2_TYC] = "0129 01873 1"
    row[24] = "88.792938"
    row[25] = "7.407064"
    row[17] = "1.234"
    row[19] = "0.500"
    row[21] = "999"

    record = encode_runtime_record(
        row,
        tycho_name_lookup={"27989": "58Alp Ori"},
        tycho_name_lookup_by_tyc={"0129-01873-1": "58Alp Ori"},
    )
    _, hip, name, *_ = RUNTIME_CATALOG_RECORD_PM_BV.unpack(record)

    assert decode_binary_text(hip) == ""
    assert decode_binary_text(name) == "58Alp Ori"
