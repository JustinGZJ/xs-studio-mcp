from pathlib import Path

from xs_studio_mcp.config import ServerConfig
from xs_studio_mcp.service import XsStudioMcpService


def build_service(tmp_path: Path) -> XsStudioMcpService:
    config = ServerConfig(
        codesys_path=tmp_path / "XS Studio.exe",
        profile_name="XS Studio V2.3.2",
        workspace_dir=tmp_path,
    )
    config.codesys_path.write_text("", encoding="utf-8")
    return XsStudioMcpService(config)


def test_create_project_copies_template_without_scripting(tmp_path, monkeypatch):
    service = build_service(tmp_path)
    template_path = tmp_path / "Templates" / "Standard.project"
    template_path.parent.mkdir(parents=True, exist_ok=True)
    template_path.write_bytes(b"template-project")

    def fail_execute(*_args, **_kwargs):
        raise AssertionError("create_project should not call the script engine")

    monkeypatch.setattr(service, "_find_template_path", lambda: template_path)
    monkeypatch.setattr(service, "_execute_script", fail_execute)

    result = service.create_project("examples/hello_xs/HelloXs.project")
    created_path = tmp_path / "examples" / "hello_xs" / "HelloXs.project"

    assert result.success is True
    assert created_path.read_bytes() == b"template-project"
    assert "Project created from template" in result.message


def test_create_project_rejects_existing_target(tmp_path, monkeypatch):
    service = build_service(tmp_path)
    template_path = tmp_path / "Templates" / "Standard.project"
    template_path.parent.mkdir(parents=True, exist_ok=True)
    template_path.write_bytes(b"template-project")

    created_path = tmp_path / "examples" / "hello_xs" / "HelloXs.project"
    created_path.parent.mkdir(parents=True, exist_ok=True)
    created_path.write_bytes(b"existing-project")

    monkeypatch.setattr(service, "_find_template_path", lambda: template_path)

    result = service.create_project("examples/hello_xs/HelloXs.project")

    assert result.success is False
    assert "Project already exists" in result.message
    assert created_path.read_bytes() == b"existing-project"
