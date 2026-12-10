from PIL import Image

from starchart.web import chart_file, chart_filename, list_charts, render_settings, save_chart


def test_web_settings_preserve_automatic_presets_and_apply_explicit_overrides() -> None:
    args = render_settings(
        {
            "page_size": "A4",
            "type": "mollweide",
            "target": "screen",
            "width": 10,
            "grid": False,
            "out": "local-chart.png",
        }
    )

    assert args.orientation == "landscape"
    assert args.width == 10
    assert args.height == 8.27
    assert args.dpi == 144
    assert args.factor == 1
    assert args.grid is False
    assert args.out is None


def test_chart_filename_uses_effective_settings_and_distinguishes_render_options() -> None:
    values = {"type": "gnomonic", "page_size": "A4", "target": "screen", "ra": 5.5, "dec": -5}
    filename = chart_filename(render_settings(values), "screen")

    assert filename.startswith("starchart-gnomonic-paper-A4-portrait-screen-ra5.5h-dec-5deg-")
    assert "-144dpi-fov5deg-" in filename
    assert filename.endswith(".png")
    assert filename != chart_filename(render_settings({**values, "grid": False}), "screen")


def test_library_finds_existing_pngs_and_published_renders(tmp_path) -> None:
    output = tmp_path / "generated"
    previous = output / "review" / "Orion #1.PNG"
    previous.parent.mkdir(parents=True)
    outside = tmp_path / "outside.png"
    with Image.new("RGB", (4, 4)) as image:
        image.save(previous)
        image.save(outside)
        first = save_chart(image, output / "web", "starchart-test.png")
        second = save_chart(image, output / "web", "starchart-test.png")
    (output / "outside.png").symlink_to(outside)
    (output / "catalog.bin").write_bytes(b"other data")

    assert second.name == "starchart-test-2.png"
    charts = {chart["filename"]: chart for chart in list_charts(output)}
    assert charts.keys() == {previous.name, first.name, second.name}
    assert charts[previous.name]["url"] == "/charts/review/Orion%20%231.PNG"
    assert chart_file(output, "review/Orion #1.PNG") == previous
    assert chart_file(output, "../outside.png") is None
    assert chart_file(output, "outside.png") is None
