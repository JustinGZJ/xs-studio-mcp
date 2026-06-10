from pathlib import Path

from xs_studio_mcp.config import ServerConfig, build_server_config, derive_profile_name_from_file
from xs_studio_mcp.service import XsStudioMcpService


def test_derive_profile_name_from_profile_xml():
    assert (
        derive_profile_name_from_file(Path("XS Studio V2.3.2.profile.xml"))
        == "XS Studio V2.3.2"
    )


def test_derive_profile_name_from_profile():
    assert (
        derive_profile_name_from_file(Path("XS Studio V2.3.2.profile"))
        == "XS Studio V2.3.2"
    )


def test_service_resolve_path_uses_workspace_for_relative_paths(tmp_path):
    config = ServerConfig(
        codesys_path=tmp_path / "XS Studio.exe",
        profile_name="XS Studio V2.3.2",
        workspace_dir=tmp_path,
    )
    config.codesys_path.write_text("", encoding="utf-8")
    service = XsStudioMcpService(config)

    resolved = service.resolve_path("examples/demo.project")

    assert resolved == (tmp_path / "examples" / "demo.project").resolve()


def test_build_server_config_accepts_template_path(tmp_path):
    codesys_exe = tmp_path / "XS Studio.exe"
    template_project = tmp_path / "Template.project"
    codesys_exe.write_text("", encoding="utf-8")
    template_project.write_bytes(b"template")

    config = build_server_config(
        codesys_path=str(codesys_exe),
        profile_name="XS Studio V2.3.2",
        workspace_dir=str(tmp_path),
        template_path=str(template_project),
    )

    assert config.template_path == template_project.resolve()
