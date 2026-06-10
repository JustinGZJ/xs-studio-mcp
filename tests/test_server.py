import anyio
import mcp.types as types

from xs_studio_mcp.config import ServerConfig
from xs_studio_mcp.server import TOOL_REGISTRY, create_server


def test_server_lists_expected_tool_count(tmp_path):
    codesys_exe = tmp_path / "XS Studio.exe"
    codesys_exe.write_text("", encoding="utf-8")
    server, _ = create_server(
        ServerConfig(
            codesys_path=codesys_exe,
            profile_name="XS Studio V2.3.2",
            workspace_dir=tmp_path,
        )
    )
    handler = server.request_handlers[types.ListToolsRequest]
    result = anyio.run(handler, None)

    expected = len(TOOL_REGISTRY)
    actual = len(result.root.tools)
    assert actual == expected, f"Expected {expected} tools, got {actual}"
