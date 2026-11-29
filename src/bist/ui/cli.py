"""bist-ui: yerel arayüzü tek komutla açar (docs/ui_design.md §10).

    bist-ui                    # 127.0.0.1:8765, tarayıcıyı açar
    bist-ui --port 8800 --no-browser

Ollama kapalıysa arayüz yine açılır ve durumu gösterir. Sunucu yalnız 127.0.0.1'e bağlanır.
"""

from __future__ import annotations

import argparse
import threading
import webbrowser

HOST = "127.0.0.1"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="bist-ui", description="BIST harness yerel arayüzü")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args(argv)
    import uvicorn  # noqa: PLC0415

    from bist.ui.server import create_app  # noqa: PLC0415

    url = f"http://{HOST}:{args.port}/"
    if not args.no_browser:
        threading.Timer(1.5, webbrowser.open, (url,)).start()
    print(f"bist-ui: {url}  (durdurmak için Ctrl+C)")
    uvicorn.run(create_app(), host=HOST, port=args.port, log_level="warning")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
