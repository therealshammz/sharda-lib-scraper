#!/usr/bin/env python3
"""Unified command entry point for fetching, organizing, and indexing papers."""

import argparse

import catalog
import organizer
import scraper


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="sharda-papers",
        description="Fetch, organize, and catalog Sharda question papers.",
        epilog="Use 'sharda-papers COMMAND --help' for command options.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("fetch", "organize", "catalog"):
        commands.add_parser(command, add_help=False)

    args, command_args = parser.parse_known_args(argv)
    handlers = {
        "fetch": scraper.main,
        "organize": organizer.main,
        "catalog": catalog.main,
    }
    handlers[args.command](command_args)


if __name__ == "__main__":
    main()
