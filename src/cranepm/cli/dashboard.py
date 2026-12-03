"""`cranepm dashboard`: open the dashboard on this machine, from the views the package carries.

The views are built from frontend/ into the package's `dashboard` folder (`npm run build`;
frontend/vite.config.ts), the built files' one home: an installed cranepm carries them, so it serves
them with no frontend build and no Node, and a clone serves the same folder once built.

The server is a static file server bound to 127.0.0.1 alone. It serves two things: the built files
at /, and the data file `cranepm export` writes at /dashboard-data.json, the path the views load
(contract/dashboard-data.schema.json). It computes nothing; the schedule is in the data file.
"""

import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from cranepm.cli.inputs import InputError

DASHBOARD = Path(__file__).resolve().parents[1] / "dashboard"
DATA_PATH = "/dashboard-data.json"
DATA_FILE = "dashboard-data.json"  # the data file's name beside the store, where `cranepm dashboard` writes it
HOST = "127.0.0.1"


class Handler(SimpleHTTPRequestHandler):
    """The built files from their folder, and the data file at DATA_PATH; quiet, since each page load
    asks for dozens of files."""

    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript", ".woff2": "font/woff2"}

    def __init__(self, data_file: Path, *args: Any, **kwargs: Any) -> None:
        self.data_file = data_file  # set before the base class handles the request in its __init__
        super().__init__(*args, **kwargs)

    def translate_path(self, path: str) -> str:
        if path.split("?", 1)[0].split("#", 1)[0] == DATA_PATH:
            return str(self.data_file)
        return super().translate_path(path)

    def log_message(self, format: str, *args: Any) -> None:
        pass


def built(views: Path | None = None) -> Path:
    """The folder of built views, DASHBOARD unless another is given; refused when the views are not built in it."""
    views = views or DASHBOARD
    if not (views / "index.html").is_file():
        raise InputError(f"the dashboard is not built in {views}: in CranePM's clone, build it with "
                         "`cd frontend && conda run -n cranepm npm run build`")
    return views


def server(data_file: Path, port: int = 0, views: Path | None = None) -> ThreadingHTTPServer:
    """A server of the built views and `data_file` on 127.0.0.1 at `port`, 0 taking a free one."""
    return ThreadingHTTPServer((HOST, port), partial(Handler, data_file, directory=str(built(views))))


def url(running: ThreadingHTTPServer) -> str:
    return f"http://{HOST}:{running.server_address[1]}/"


def serve(data_file: Path, port: int, open_browser: bool, views: Path | None = None) -> None:
    """Serve the dashboard until Ctrl-C, opening it in the browser unless told not to: the opening said before
    it, since a browser can take a while to start, then the address on a line of its own, and the stop."""
    with server(data_file, port, views) as running:
        address = url(running)
        if open_browser:
            print("opening the dashboard in your browser...", flush=True)
            webbrowser.open(address)
        print(f"\nthe dashboard is running; open it at\n{address}\nCtrl-C stops it", flush=True)
        try:
            running.serve_forever()
        except KeyboardInterrupt:
            print("\nstopped the dashboard", flush=True)
