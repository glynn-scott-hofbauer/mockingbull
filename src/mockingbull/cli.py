"""Command line entry point."""

import argparse

from mockingbull.demo import run_demo


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="mockingbull", description="Paper trading with agents. No real money, ever."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("demo", help="run offline with made-up data and no API key")
    parser.parse_args()
    run_demo()
