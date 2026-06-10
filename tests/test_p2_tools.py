"""Tests for P2 online debugging tools: schema validation, service dispatch, and script rendering."""
import json

from xs_studio_mcp.config import ServerConfig
from xs_studio_mcp.schemas import (
    AppAction,
    ConnectToDeviceArgs,
    DownloadMode,
    DownloadToDeviceArgs,
    ReadVariableArgs,
    StartStopApplicationArgs,
    WriteVariableArgs,
)
from xs_studio_mcp.script_loader import render_script
from xs_studio_mcp.server import TOOL_REGISTRY, _TOOL_MAP
from xs_studio_mcp.service import XsStudioMcpService


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _build_service(tmp_path):
    config = ServerConfig(
        codesys_path=tmp_path / "XS Studio.exe",
        profile_name="XS Studio V2.3.2",
        workspace_dir=tmp_path,
    )
    config.codesys_path.write_text("", encoding="utf-8")
    return XsStudioMcpService(config)


# ---------------------------------------------------------------------------
# Schema validation tests
# ---------------------------------------------------------------------------

class TestConnectToDeviceSchema:
    def test_minimal(self):
        args = ConnectToDeviceArgs(projectFilePath="C:/test.project")
        assert args.gatewayAddress is None
        assert args.deviceName is None

    def test_with_gateway(self):
        args = ConnectToDeviceArgs(
            projectFilePath="C:/test.project",
            gatewayAddress="192.168.1.100",
            deviceName="PLC1",
        )
        assert args.gatewayAddress == "192.168.1.100"
        assert args.deviceName == "PLC1"


class TestReadVariableSchema:
    def test_required_fields(self):
        args = ReadVariableArgs(
            projectFilePath="C:/test.project",
            variablePath="GVL.counter",
        )
        assert args.variablePath == "GVL.counter"


class TestWriteVariableSchema:
    def test_with_type_hint(self):
        args = WriteVariableArgs(
            projectFilePath="C:/test.project",
            variablePath="GVL.counter",
            variableValue="42",
            valueType="INT",
        )
        assert args.valueType == "INT"

    def test_without_type_hint(self):
        args = WriteVariableArgs(
            projectFilePath="C:/test.project",
            variablePath="GVL.flag",
            variableValue="TRUE",
        )
        assert args.valueType is None


class TestDownloadToDeviceSchema:
    def test_default_mode(self):
        args = DownloadToDeviceArgs(projectFilePath="C:/test.project")
        assert args.downloadMode == DownloadMode.AUTO

    def test_full_mode(self):
        args = DownloadToDeviceArgs(
            projectFilePath="C:/test.project",
            downloadMode=DownloadMode.FULL,
        )
        assert args.downloadMode == DownloadMode.FULL


class TestStartStopApplicationSchema:
    def test_start(self):
        args = StartStopApplicationArgs(
            projectFilePath="C:/test.project",
            action=AppAction.START,
        )
        assert args.action == AppAction.START

    def test_stop(self):
        args = StartStopApplicationArgs(
            projectFilePath="C:/test.project",
            action=AppAction.STOP,
        )
        assert args.action == AppAction.STOP

    def test_reset(self):
        args = StartStopApplicationArgs(
            projectFilePath="C:/test.project",
            action=AppAction.RESET,
        )
        assert args.action == AppAction.RESET


# ---------------------------------------------------------------------------
# Tool registry tests
# ---------------------------------------------------------------------------

class TestP2ToolRegistry:
    P2_TOOL_NAMES = {
        "connect_to_device",
        "read_variable",
        "write_variable",
        "download_to_device",
        "start_stop_application",
    }

    def test_p2_tools_registered(self):
        registered_names = {td.name for td in TOOL_REGISTRY}
        for name in self.P2_TOOL_NAMES:
            assert name in registered_names, f"Tool '{name}' not found in TOOL_REGISTRY"

    def test_p2_tools_in_dispatch_map(self):
        for name in self.P2_TOOL_NAMES:
            assert name in _TOOL_MAP, f"Tool '{name}' not found in _TOOL_MAP"

    def test_total_tool_count(self):
        assert len(TOOL_REGISTRY) == 24


# ---------------------------------------------------------------------------
# Script rendering tests
# ---------------------------------------------------------------------------

class TestP2ScriptRendering:
    def test_connect_to_device_renders(self):
        rendered = render_script("connect_to_device", {
            "PROJECT_FILE_PATH": "C:/test.project",
            "GATEWAY_ADDRESS": "192.168.1.1",
            "DEVICE_NAME": "PLC1",
        })
        assert "C:/test.project" in rendered
        assert "192.168.1.1" in rendered
        assert "PLC1" in rendered
        assert "ensure_project_open" in rendered

    def test_read_variable_renders(self):
        rendered = render_script("read_variable", {
            "PROJECT_FILE_PATH": "C:/test.project",
            "VARIABLE_PATH": "GVL.counter",
        })
        assert "GVL.counter" in rendered
        assert "read_value" in rendered

    def test_write_variable_renders(self):
        rendered = render_script("write_variable", {
            "PROJECT_FILE_PATH": "C:/test.project",
            "VARIABLE_PATH": "GVL.counter",
            "VARIABLE_VALUE": "42",
            "VALUE_TYPE": "INT",
        })
        assert "set_prepared_value" in rendered
        assert "force_prepared_values" in rendered
        assert "42" in rendered

    def test_download_to_device_renders(self):
        rendered = render_script("download_to_device", {
            "PROJECT_FILE_PATH": "C:/test.project",
            "DOWNLOAD_MODE": "auto",
        })
        assert "target_app.build" in rendered
        assert "online.create_online_application" in rendered

    def test_start_stop_application_renders(self):
        rendered = render_script("start_stop_application", {
            "PROJECT_FILE_PATH": "C:/test.project",
            "ACTION": "start",
        })
        assert "online_app.start()" in rendered
        assert "online_app.stop()" in rendered


# ---------------------------------------------------------------------------
# Service method dispatch tests (mocked)
# ---------------------------------------------------------------------------

class TestP2ServiceMethods:
    def test_connect_to_device_calls_script(self, tmp_path, monkeypatch):
        service = _build_service(tmp_path)
        captured = {}
        def mock_execute(script_name, params):
            captured["script_name"] = script_name
            captured["params"] = params
            from xs_studio_mcp.interop import ScriptExecutionResult
            return ScriptExecutionResult(
                success=True, return_code=0,
                stdout="SCRIPT_SUCCESS: Connected",
                output="SCRIPT_SUCCESS: Connected",
            )
        monkeypatch.setattr(service, "_execute_script", mock_execute)

        result = service.connect_to_device("test.project", "192.168.1.1", "PLC1")
        assert result.success is True
        assert captured["script_name"] == "connect_to_device"
        assert "192.168.1.1" in captured["params"]["GATEWAY_ADDRESS"]

    def test_read_variable_calls_script(self, tmp_path, monkeypatch):
        service = _build_service(tmp_path)
        captured = {}
        def mock_execute(script_name, params):
            captured["script_name"] = script_name
            captured["params"] = params
            from xs_studio_mcp.interop import ScriptExecutionResult
            return ScriptExecutionResult(
                success=True, return_code=0,
                stdout="SCRIPT_SUCCESS: Read",
                output="SCRIPT_SUCCESS: Read",
            )
        monkeypatch.setattr(service, "_execute_script", mock_execute)

        result = service.read_variable("test.project", "GVL.counter")
        assert result.success is True
        assert captured["script_name"] == "read_variable"

    def test_write_variable_calls_script(self, tmp_path, monkeypatch):
        service = _build_service(tmp_path)
        captured = {}
        def mock_execute(script_name, params):
            captured["script_name"] = script_name
            captured["params"] = params
            from xs_studio_mcp.interop import ScriptExecutionResult
            return ScriptExecutionResult(
                success=True, return_code=0,
                stdout="SCRIPT_SUCCESS: Written",
                output="SCRIPT_SUCCESS: Written",
            )
        monkeypatch.setattr(service, "_execute_script", mock_execute)

        result = service.write_variable("test.project", "GVL.counter", "42", "INT")
        assert result.success is True
        assert captured["params"]["VALUE_TYPE"] == "INT"

    def test_download_to_device_calls_script(self, tmp_path, monkeypatch):
        service = _build_service(tmp_path)
        captured = {}
        def mock_execute(script_name, params):
            captured["script_name"] = script_name
            captured["params"] = params
            from xs_studio_mcp.interop import ScriptExecutionResult
            return ScriptExecutionResult(
                success=True, return_code=0,
                stdout="SCRIPT_SUCCESS: Downloaded",
                output="SCRIPT_SUCCESS: Downloaded",
            )
        monkeypatch.setattr(service, "_execute_script", mock_execute)

        result = service.download_to_device("test.project", "full")
        assert result.success is True
        assert captured["params"]["DOWNLOAD_MODE"] == "full"

    def test_start_stop_application_calls_script(self, tmp_path, monkeypatch):
        service = _build_service(tmp_path)
        captured = {}
        def mock_execute(script_name, params):
            captured["script_name"] = script_name
            captured["params"] = params
            from xs_studio_mcp.interop import ScriptExecutionResult
            return ScriptExecutionResult(
                success=True, return_code=0,
                stdout="SCRIPT_SUCCESS: Started",
                output="SCRIPT_SUCCESS: Started",
            )
        monkeypatch.setattr(service, "_execute_script", mock_execute)

        result = service.start_stop_application("test.project", "start")
        assert result.success is True
        assert captured["params"]["ACTION"] == "start"
