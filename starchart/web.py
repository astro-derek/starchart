"""Local browser interface for the Starchart renderer."""

from __future__ import annotations

import argparse
import errno
import hashlib
import json
import logging
import math
import re
import shutil
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from itertools import count
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock
from urllib.parse import quote, unquote, urlsplit

from starchart.app import render_chart
from starchart.catalog import DATA_DIR, TYCHO2_MAIN_FILENAME, runtime_catalog_path
from starchart.cli import build_parser, parse_chart_args
from starchart.models import ChartSettings
from starchart.query import run_query
from starchart.resources import OUTPUT_DIR
from starchart.terminal import configure_logging

ASSETS = Path(__file__).with_name("assets") / "web"
STATIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/studio.css": ("studio.css", "text/css; charset=utf-8"),
    "/studio.js": ("studio.js", "text/javascript; charset=utf-8"),
    "/viewport.js": ("viewport.js", "text/javascript; charset=utf-8"),
}
CHART_PREFIX = "/charts/"
WEB_OUTPUT = "web"
MAX_REQUEST_BYTES = 16_384
# Accommodates all named print presets, including A0 at 300 DPI.
MAX_PIXELS = 150_000_000

# argparse does not expose a public action iterator. Use its parser metadata
# so the browser uses the renderer's current choices, types and option names.
OPTIONS = {action.dest: action for action in build_parser()._actions if action.dest != "help"}


def option_kind(action: argparse.Action) -> str:
    if isinstance(action, argparse.BooleanOptionalAction):
        return "toggle"
    if action.nargs == 0 and action.const is True:
        return "flag"
    if action.type is int:
        return "integer"
    if action.type is float:
        return "number"
    return "text"


def form_options() -> dict:
    return {
        name: {
            "kind": option_kind(action),
            "choices": list(action.choices) if action.choices else None,
            "default": action.default,
            "help": action.help,
        }
        for name, action in OPTIONS.items()
        if name != "out"
    }


def render_settings(values: dict):
    if not isinstance(values, dict):
        raise ValueError("Chart settings must be a JSON object.")

    params = []
    for name, value in values.items():
        if name not in OPTIONS:
            raise ValueError(f"Unknown chart option: {name}")
        action = OPTIONS[name]
        kind = option_kind(action)
        flag = next(option for option in action.option_strings if option.startswith("--"))

        if kind in {"toggle", "flag"}:
            if not isinstance(value, bool):
                raise ValueError(f"{flag} must be true or false.")
            if value:
                params.append(flag)
            elif kind == "toggle":
                params.append(f"--no-{flag[2:]}")
            continue

        if kind in {"integer", "number"}:
            if type(value) not in {int, float} or not math.isfinite(value):
                raise ValueError(f"{flag} must be a finite number.")
            if kind == "integer" and type(value) is not int:
                raise ValueError(f"{flag} must be a whole number.")
        elif not isinstance(value, str) or "\0" in value:
            raise ValueError(f"{flag} must be text.")

        if action.choices and value not in action.choices:
            raise ValueError(f"{flag} must be one of: {', '.join(action.choices)}.")
        if name != "out":
            params.append(f"{flag}={value}")

    args = parse_chart_args(params)
    if "catalogue" not in values:
        catalogue = Path(args.catalogue)
        needs_text = args.catalog_format == "text" or (args.query is not None and not args.ngc)
        has_cache = not needs_text and runtime_catalog_path(catalogue).is_file()
        if not catalogue.is_file() and not has_cache:
            full_catalogue = DATA_DIR / TYCHO2_MAIN_FILENAME
            if full_catalogue.is_file() or (
                not needs_text and runtime_catalog_path(full_catalogue).is_file()
            ):
                args.catalogue = str(full_catalogue)
    return args


def validate_render(args) -> None:
    width = args.width * args.dpi * args.factor
    height = args.height * args.dpi * args.factor
    if min(args.width, args.height, args.dpi, args.factor) <= 0 or min(width, height) < 1:
        raise ValueError("Width, height, DPI and size multiplier must produce a positive image.")
    if max(width, height) > 32_767 or width * height > MAX_PIXELS:
        raise ValueError("The chart is too large. Reduce the dimensions, DPI or size multiplier.")
    if not -90 <= args.dec <= 90:
        raise ValueError("Declination must be between −90° and +90°.")
    if args.type == "gnomonic" and not 0 < args.fov < 180:
        raise ValueError("Gnomonic field of view must be between 0° and 180°.")


def chart_filename(args: ChartSettings, target: str) -> str:
    settings = {
        name: value
        for name, value in vars(args).items()
        if name not in {"out", "query", "queryonly", "process", "ngc", "log_level"}
    }
    payload = json.dumps(settings, sort_keys=True).encode("utf-8")
    signature = hashlib.blake2s(payload, digest_size=5).hexdigest()
    page = f"{args.page_size}-{args.orientation}" if args.page_size else "custom"
    parts = [
        "starchart",
        args.type,
        args.theme.replace("_", "-"),
        page,
        target,
        f"ra{args.ra:g}h",
        f"dec{args.dec:g}deg",
        f"mag{args.mag:g}",
        f"{args.dpi:g}dpi",
    ]
    if args.type == "gnomonic":
        parts.append(f"fov{args.fov:g}deg")
    return "-".join([*parts, signature]) + ".png"


def chart_info(path: Path, output_directory: Path) -> dict:
    relative = path.relative_to(output_directory).as_posix()
    return {
        "url": CHART_PREFIX + quote(relative),
        "path": relative,
        "filename": path.name,
        "modified": path.stat().st_mtime,
    }


def chart_file(output_directory: Path, relative: str) -> Path | None:
    requested = Path(relative)
    if requested.is_absolute() or ".." in requested.parts:
        return None
    path = output_directory / requested
    try:
        if (
            path.suffix.casefold() == ".png"
            and path.resolve().is_relative_to(output_directory.resolve())
            and path.is_file()
        ):
            return path
    except (OSError, RuntimeError, ValueError):
        pass
    return None


def list_charts(output_directory: Path) -> list[dict]:
    charts = []
    for path in output_directory.rglob("*"):
        if chart_file(output_directory, path.relative_to(output_directory).as_posix()):
            try:
                charts.append(chart_info(path, output_directory))
            except FileNotFoundError:
                continue
    return sorted(charts, key=lambda chart: (chart["modified"], chart["path"]), reverse=True)


def save_chart(image, directory: Path, filename: str) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=directory, suffix=".tmp", delete=False) as stream:
        staged = Path(stream.name)
    try:
        image.save(staged, "PNG")
        # Publish only complete PNGs and retain earlier renders with the same settings.
        for index in count(1):
            output = directory / (filename if index == 1 else f"{filename[:-4]}-{index}.png")
            try:
                output.hardlink_to(staged)
                return output
            except FileExistsError:
                continue
    finally:
        staged.unlink()


def render_request(values: dict, output_directory: Path) -> dict:
    args = render_settings(values)
    configure_logging(args.log_level)
    matches = []
    if args.query is not None:
        found = run_query(args, write_result=matches.append)
        if args.queryonly or not found:
            return {"matches": matches, "chart": None}

    validate_render(args)
    filename = chart_filename(args, values.get("target", "print"))
    with render_chart(args) as image:
        output = save_chart(image, output_directory / WEB_OUTPUT, filename)
        width, height = image.size
    return {
        "matches": matches,
        "chart": {
            **chart_info(output, output_directory),
            "projection": args.type,
            "theme": args.theme,
            "ra": args.ra,
            "dec": args.dec,
            "width": width,
            "height": height,
        },
    }


class ChartServer(ThreadingHTTPServer):
    def __init__(self, port: int, output_directory: Path, public_origin: str | None = None):
        super().__init__(("127.0.0.1", port), ChartHandler)
        self.output_directory = output_directory
        self.render_lock = Lock()
        self.allowed_origins = {
            host: f"http://{host}"
            for host in (f"127.0.0.1:{self.server_port}", f"localhost:{self.server_port}")
        }
        if public_origin:
            host = urlsplit(public_origin).netloc
            self.allowed_origins[host] = public_origin
            if ":" not in host:
                self.allowed_origins[f"{host}:443"] = public_origin

    # Allow in-flight renders to finish on shutdown.
    daemon_threads = False


class ChartHandler(BaseHTTPRequestHandler):
    server: ChartServer

    def expected_origin(self) -> str | None:
        return self.server.allowed_origins.get(self.headers.get("Host", "").lower())

    def send_content(self, status: int, content_type: str, length: int) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(length))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' blob:; object-src 'none'; frame-ancestors 'none'",
        )
        self.end_headers()

    def send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_content(status, "application/json", len(body))
        self.wfile.write(body)

    def send_file(self, path: Path, content_type: str) -> None:
        try:
            stream = path.open("rb")
        except FileNotFoundError:
            self.send_json(HTTPStatus.NOT_FOUND, {"error": "File not found."})
            return
        with stream:
            self.send_content(HTTPStatus.OK, content_type, path.stat().st_size)
            shutil.copyfileobj(stream, self.wfile)

    def do_GET(self) -> None:
        if self.expected_origin() is None:
            self.send_json(
                HTTPStatus.FORBIDDEN, {"error": "This Starchart host is not configured."}
            )
        elif self.path in STATIC_FILES:
            filename, content_type = STATIC_FILES[self.path]
            self.send_file(ASSETS / filename, content_type)
        elif self.path == "/api/options":
            self.send_json(HTTPStatus.OK, form_options())
        elif self.path == "/api/charts":
            self.send_json(HTTPStatus.OK, {"charts": list_charts(self.server.output_directory)})
        elif self.path.startswith(CHART_PREFIX) and (
            path := chart_file(
                self.server.output_directory, unquote(self.path.removeprefix(CHART_PREFIX))
            )
        ):
            self.send_file(path, "image/png")
        else:
            self.send_json(HTTPStatus.NOT_FOUND, {"error": "Page not found."})

    def do_POST(self) -> None:
        origin = self.headers.get("Origin")
        expected = self.expected_origin()
        if expected is None or origin not in {None, expected}:
            self.send_json(HTTPStatus.FORBIDDEN, {"error": "This Starchart origin is not allowed."})
            return
        if self.path != "/api/render":
            self.send_json(HTTPStatus.NOT_FOUND, {"error": "Page not found."})
            return
        if self.headers.get_content_type() != "application/json":
            self.send_json(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {"error": "Send JSON settings."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= MAX_REQUEST_BYTES:
                raise ValueError("Chart settings are missing or exceed the request size limit.")
            values = json.loads(self.rfile.read(length))
        except (ValueError, RecursionError) as error:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": str(error)})
            return

        if not self.server.render_lock.acquire(blocking=False):
            self.send_json(HTTPStatus.CONFLICT, {"error": "A chart is already being generated."})
            return
        try:
            result = render_request(values, self.server.output_directory)
        except (ValueError, FileNotFoundError, OverflowError) as error:
            status, result = HTTPStatus.BAD_REQUEST, {"error": str(error)}
        except Exception:
            logging.getLogger(__name__).exception("Chart generation failed")
            status = HTTPStatus.INTERNAL_SERVER_ERROR
            result = {"error": "Chart generation failed. See the Starchart terminal for details."}
        else:
            status = HTTPStatus.OK
        finally:
            self.server.render_lock.release()
        self.send_json(status, result)


def parse_public_origin(value: str) -> str:
    match = re.fullmatch(r"https://([a-z0-9.-]+)(?::([0-9]{1,5}))?/?", value, re.IGNORECASE)
    if not match or (match[2] is not None and not 1 <= int(match[2]) <= 65535):
        raise argparse.ArgumentTypeError("use an HTTPS hostname, with an optional port")
    host = match[1].lower().rstrip(".")
    if not host or any(
        not part or part.startswith("-") or part.endswith("-") for part in host.split(".")
    ):
        raise argparse.ArgumentTypeError("use a valid HTTPS hostname")
    port = int(match[2]) if match[2] else 443
    return f"https://{host}" if port == 443 else f"https://{host}:{port}"


def bind_server(port: int | None, public_origin: str | None = None) -> ChartServer:
    if port is not None:
        return ChartServer(port, OUTPUT_DIR, public_origin)
    try:
        return ChartServer(8000, OUTPUT_DIR, public_origin)
    except OSError as error:
        if error.errno != errno.EADDRINUSE:
            raise
    return ChartServer(0, OUTPUT_DIR, public_origin)


def main() -> None:
    parser = argparse.ArgumentParser(description="Open Starchart in a local browser.")
    parser.add_argument(
        "--port",
        type=int,
        help="local port (8000 if free, otherwise a free port; 0 always picks a free port)",
    )
    parser.add_argument(
        "--public-origin",
        type=parse_public_origin,
        help="HTTPS origin to allow through a local reverse proxy",
    )
    args = parser.parse_args()
    with bind_server(args.port, args.public_origin) as server:
        print(f"Starchart is available at http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
