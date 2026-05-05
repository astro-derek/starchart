from __future__ import annotations

import math

from starchart.projections import ProjectionContext, calc_cmax, get_coords, gnomonic, polar, stereo


def make_context(projection_type: str, **overrides) -> ProjectionContext:
    values = {
        "projection_type": projection_type,
        "ra": 6.0,
        "dec": 0.0,
        "width": 1000.0,
        "height": 1000.0,
        "factor": 1.0,
        "fov": 10.0,
        "cmax": None,
    }
    values.update(overrides)
    return ProjectionContext(**values)


def test_stereo_center_maps_to_origin_before_transform() -> None:
    point = stereo(6.0, 0.0, 6.0, 0.0)
    assert point == {"x": 0.0, "y": -0.0}


def test_stereo_center_declination_maps_to_chart_center_after_transform() -> None:
    context = make_context("stereo", dec=25.0, height=1200.0)
    point = get_coords(6.0, 25.0, context)
    assert point == {"x": 500.0, "y": 600.0}


def test_polar_center_declination_maps_to_chart_center_after_transform() -> None:
    context = make_context("polar", dec=90.0)
    point = get_coords(0.0, 90.0, context)
    assert point == {"x": 500.0, "y": 500.0}


def test_polar_center_respects_factor_scaled_canvas_center() -> None:
    context = make_context("polar", dec=90.0, factor=2.0)
    point = get_coords(0.0, 90.0, context)
    assert point == {"x": 1000.0, "y": 1000.0}


def test_polar_rotation_uses_requested_base_ra() -> None:
    context = make_context("polar", ra=6.0, dec=90.0)
    point = get_coords(6.0, 80.0, context)
    assert point is not None
    assert math.isclose(point["x"], 651.5151515151515, rel_tol=1e-9, abs_tol=1e-9)
    assert math.isclose(point["y"], 500.0, rel_tol=1e-9, abs_tol=1e-9)


def test_gnomonic_center_maps_to_chart_center_after_transform() -> None:
    context = make_context("gnomonic", ra=3.8, dec=24.0, cmax=calc_cmax(3.8, 24.0, 5.0))
    point = get_coords(3.8, 24.0, context)
    assert point is not None
    assert point["x"] == 500.0
    assert point["y"] == 500.0


def test_gnomonic_center_uses_canvas_height_for_vertical_centering() -> None:
    context = make_context(
        "gnomonic",
        ra=3.8,
        dec=24.0,
        height=600.0,
        cmax=calc_cmax(3.8, 24.0, 5.0),
    )
    point = get_coords(3.8, 24.0, context)
    assert point is not None
    assert point["x"] == 500.0
    assert point["y"] == 300.0


def test_gnomonic_filters_points_outside_horizon() -> None:
    assert gnomonic(18.0, 0.0, 6.0, 0.0, cmax=None) is None


def test_gnomonic_respects_field_of_view_threshold() -> None:
    cmax = calc_cmax(3.8, 24.0, 5.0)
    inside = gnomonic(3.8, 24.0, 3.8, 24.0, cmax=cmax)
    outside = gnomonic(5.0, 24.0, 3.8, 24.0, cmax=cmax)
    assert inside is not None
    assert outside is None


def test_stereo_symmetry_about_center_ra() -> None:
    left = stereo(5.0, 10.0, 6.0, 0.0)
    right = stereo(7.0, 10.0, 6.0, 0.0)
    assert math.isclose(left["x"], -right["x"], rel_tol=1e-9, abs_tol=1e-9)
    assert math.isclose(left["y"], right["y"], rel_tol=1e-9, abs_tol=1e-9)


def test_polar_radius_increases_with_distance_from_pole() -> None:
    point_near = polar(0.0, 85.0, 0.0, 90.0)
    point_far = polar(0.0, 60.0, 0.0, 90.0)
    near_radius = math.hypot(point_near["x"], point_near["y"])
    far_radius = math.hypot(point_far["x"], point_far["y"])
    assert far_radius > near_radius
