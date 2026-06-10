from __future__ import annotations

import argparse

import anyio
from mcp.server.stdio import stdio_server

from xs_studio_mcp import __version__
from xs_studio_mcp.config import build_server_config
from xs_studio_mcp.server import create_server


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="xs-studio-mcp-tool",
        description="Model Context Protocol server for XS Studio automation.",
    )
    parser.add_argument(
        "-p",
        "--codesys-path",
        help="Path to XS Studio executable.",
    )
    parser.add_argument(
        "-f",
        "--codesys-profile",
        help="XS Studio / CODESYS profile name.",
    )
    parser.add_argument(
        "-w",
        "--workspace",
        help="Workspace directory for resolving relative project paths.",
    )
    parser.add_argument(
        "--template-path",
        help="Project template used by create_project.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=__version__,
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    config = build_server_config(
        codesys_path=args.codesys_path,
        profile_name=args.codesys_profile,
        workspace_dir=args.workspace,
        template_path=args.template_path,
    )
    server, notification_options = create_server(config)
    anyio.run(_run_stdio_server, server, notification_options)
    return 0


async def _run_stdio_server(server, notification_options) -> None:
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(
                notification_options=notification_options,
                experimental_capabilities={},
            ),
        )
