"""Command line entry point."""

import argparse


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="mockingbull", description="Paper trading with agents. No real money, ever."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    ui = commands.add_parser("ui", help="open the web interface, starting with the offline demo")
    ui.add_argument("--port", type=int, default=8321)
    ui.add_argument("--no-open", action="store_true", help="don't open a browser")
    commands.add_parser("demo", help="run offline with made-up data and no API key")
    commands.add_parser("run", help="run once with real Claude calls (needs an API key)")
    args = parser.parse_args()

    # Imported here so the demo doesn't wait for the Claude SDK to load.
    if args.command == "ui":
        from mockingbull.web.server import serve

        serve(args.port, not args.no_open)
    elif args.command == "demo":
        from mockingbull.demo import run_demo

        run_demo()
    else:
        from mockingbull.live import run_live

        run_live()
