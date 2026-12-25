"""The real app, on a real server and port, serving a small made-up frontend."""

import os
import socket
import threading
import time
from collections.abc import Iterator
from pathlib import Path

import pytest
import uvicorn

from app.main import create_app


@pytest.fixture(scope="session", autouse=True)
def _own_database(tmp_path_factory: pytest.TempPathFactory) -> Iterator[None]:
    """No test touches the real settings store: each run gets a database file of its own. A shell with the public
    demo's switch exported cannot turn the suite into the demo: the tests that want it set it themselves."""
    before = os.environ.get("EMBROIDERY_DB")
    demo_before = os.environ.pop("EMBROIDERY_DEMO", None)
    os.environ["EMBROIDERY_DB"] = str(tmp_path_factory.mktemp("db") / "test.sqlite")
    yield
    if before is None:
        os.environ.pop("EMBROIDERY_DB", None)
    else:
        os.environ["EMBROIDERY_DB"] = before
    if demo_before is not None:
        os.environ["EMBROIDERY_DEMO"] = demo_before


@pytest.fixture(scope="module")
def site(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A built frontend, with a file beside it that must never be served."""
    root = tmp_path_factory.mktemp("site")
    dist = root / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<!doctype html><title>the page</title>")
    (dist / "assets" / "app.js").write_text("console.log('the script')")
    (root / "secret.txt").write_text("outside the frontend")
    return dist


@pytest.fixture(scope="module")
def server(site: Path) -> Iterator[tuple[str, int]]:
    # The port is bound here and the socket handed to uvicorn, so no other process can take it in between.
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    port = listener.getsockname()[1]
    running = uvicorn.Server(uvicorn.Config(create_app(site), log_level="warning"))
    thread = threading.Thread(target=running.run, kwargs={"sockets": [listener]}, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not running.started:
        if not thread.is_alive():
            raise RuntimeError("The server stopped before it started: see its log above")
        if time.monotonic() > deadline:
            raise RuntimeError("The server did not start within 10 seconds")
        time.sleep(0.01)
    yield "127.0.0.1", port
    running.should_exit = True
    thread.join(timeout=10)
    listener.close()


@pytest.fixture
def app(tmp_path: Path):
    """The app on a database file of its own, for one test."""
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<!doctype html><title>page</title>")
    return create_app(dist, db_url=f"sqlite:///{tmp_path / 'test.sqlite'}")
