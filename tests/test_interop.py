from pathlib import Path

from xs_studio_mcp.config import ServerConfig
from xs_studio_mcp.interop import _agent_dir, _build_xs_command, _should_reuse_window


def test_build_xs_command_quotes_profile_name_with_spaces(tmp_path):
    config = ServerConfig(
        codesys_path=tmp_path / "XS Studio.exe",
        profile_name="XS Studio V2.3.2",
        workspace_dir=tmp_path,
    )
    script_path = Path(r"C:\Temp\xs script.py")

    command = _build_xs_command(config, script_path)

    assert command == (
        f'"{config.codesys_path}" '
        '--profile="XS Studio V2.3.2" '
        '--noUI '
        r'--runscript="C:\Temp\xs script.py"'
    )


def test_build_xs_command_can_run_with_visible_ui(tmp_path):
    config = ServerConfig(
        codesys_path=tmp_path / "XS Studio.exe",
        profile_name="XS Studio V2.3.2",
        workspace_dir=tmp_path,
    )
    script_path = Path(r"C:\Temp\agent.py")

    command = _build_xs_command(config, script_path, no_ui=False)

    assert "--noUI" not in command
    assert command.endswith(r'--runscript="C:\Temp\agent.py"')


def test_should_reuse_window_reads_env(monkeypatch):
    monkeypatch.delenv("XS_STUDIO_REUSE_WINDOW", raising=False)
    assert _should_reuse_window() is False

    monkeypatch.setenv("XS_STUDIO_REUSE_WINDOW", "true")
    assert _should_reuse_window() is True


def test_agent_dir_can_be_overridden(tmp_path, monkeypatch):
    config = ServerConfig(
        codesys_path=tmp_path / "XS Studio.exe",
        profile_name="XS Studio V2.3.2",
        workspace_dir=tmp_path,
    )
    override = tmp_path / "agent-dir"

    monkeypatch.setenv("XS_STUDIO_AGENT_DIR", str(override))

    assert _agent_dir(config) == override.resolve()
