from __future__ import annotations

from types import SimpleNamespace

from starchart.catalog import CATALOG_EPOCH_J1991_25
import starchart.render as render


def test_get_epoch_coords_uses_raw_coords_for_catalog_epoch(monkeypatch) -> None:
    called = {"precess": False, "coords": None}

    def fake_precess(*_args):
        called["precess"] = True
        return (0.0, 0.0)

    def fake_get_coords(ra, dec, _context):
        called["coords"] = (ra, dec)
        return {"x": 1, "y": 2}

    monkeypatch.setattr(render, "precess_equatorial", fake_precess)
    monkeypatch.setattr(render, "get_coords", fake_get_coords)

    args = SimpleNamespace(epoch=CATALOG_EPOCH_J1991_25, projection_context=object())
    point = render.get_epoch_coords(5.0, 10.0, args)

    assert point == {"x": 1, "y": 2}
    assert called["precess"] is False
    assert called["coords"] == (5.0, 10.0)


def test_get_epoch_coords_precesses_for_target_epoch(monkeypatch) -> None:
    called = {"precess": None, "coords": None}

    def fake_precess(ra, dec, from_epoch, to_epoch):
        called["precess"] = (ra, dec, from_epoch, to_epoch)
        return (ra + 1.0, dec + 2.0)

    def fake_get_coords(ra, dec, _context):
        called["coords"] = (ra, dec)
        return {"x": 3, "y": 4}

    monkeypatch.setattr(render, "precess_equatorial", fake_precess)
    monkeypatch.setattr(render, "get_coords", fake_get_coords)

    args = SimpleNamespace(epoch=2026.0, projection_context=object())
    point = render.get_epoch_coords(5.0, 10.0, args)

    assert point == {"x": 3, "y": 4}
    assert called["precess"] == (5.0, 10.0, CATALOG_EPOCH_J1991_25, 2026.0)
    assert called["coords"] == (6.0, 12.0)
