import argparse
import logging
import os

from werkzeug.serving import WSGIRequestHandler

from demo_app import create_app


def main() -> None:
    """Start the demo application (``python -m demo_app``)."""
    parser = argparse.ArgumentParser(description="Run the demo application")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()
    # The development server announces its name and version in every response: say nothing.
    WSGIRequestHandler.version_string = lambda _self: "demo"  # type: ignore[assignment]
    logging.getLogger("werkzeug").setLevel(logging.WARNING)  # keep test output readable
    defects = frozenset(filter(None, os.environ.get("DEMO_APP_DEFECTS", "").split(",")))
    app = create_app(secret_key=os.environ.get("DEMO_SECRET_KEY"), defects=defects)
    app.run(host=args.host, port=args.port, debug=False, threaded=True)


if __name__ == "__main__":
    main()
