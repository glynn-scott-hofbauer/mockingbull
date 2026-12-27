"""Command line entry point."""

import argparse


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="mockingbull", description="Paper trading with agents. No real money, ever."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("demo", help="run offline with made-up data and no API key")
    commands.add_parser("run", help="run once with real Claude calls (needs an API key)")

    # Imported here so the demo doesn't wait for the Claude SDK to load.
    if parser.parse_args().command == "demo":
        from mockingbull.demo import run_demo

        run_demo()
    else:
        from mockingbull.live import run_live

        run_live()
