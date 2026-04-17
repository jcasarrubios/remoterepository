from __future__ import annotations

import argparse
import threading
import time
import urllib.request

import uvicorn

from . import config


def _run_server() -> None:
    uvicorn.run(
        "app.server:app",
        host=config.SERVER_HOST,
        port=config.SERVER_PORT,
        log_level="info",
        reload=False,
    )


def _wait_ready(url: str, timeout: float = 15.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(0.25)
    return False


def main() -> None:
    parser = argparse.ArgumentParser(description="Gmail Conversation Assistant")
    parser.add_argument("--no-window", action="store_true", help="Run only the FastAPI server (no desktop window).")
    args = parser.parse_args()

    url = f"http://{config.SERVER_HOST}:{config.SERVER_PORT}/"

    if args.no_window:
        _run_server()
        return

    server_thread = threading.Thread(target=_run_server, daemon=True)
    server_thread.start()

    if not _wait_ready(url + "health"):
        print(f"Server did not become ready on {url}")
        return

    try:
        import webview  # pywebview
    except ImportError:
        print(f"pywebview not installed; open {url} in your browser instead.")
        server_thread.join()
        return

    webview.create_window("Gmail Assistant", url, width=1280, height=820)
    webview.start()


if __name__ == "__main__":
    main()
