from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from xs_studio_mcp.config import ServerConfig
from xs_studio_mcp.constants import (
    DEFAULT_STANDARD_TEMPLATE_PATH,
    DEFAULT_TEMPLATE_PATH,
    SCRIPT_SUCCESS_MARKER,
)
from xs_studio_mcp.interop import ScriptExecutionResult, execute_xs_script
from xs_studio_mcp.parsing import (
    CompileReport,
    escape_python_string,
    parse_compile_report,
    parse_pou_code_output,
    parse_project_structure_output,
    parse_status_output,
)
from xs_studio_mcp.script_loader import render_script


@dataclass(slots=True)
class OperationResult:
    success: bool
    message: str
    raw_output: str = ""


class XsStudioMcpService:
    def __init__(self, config: ServerConfig) -> None:
        self.config = config

    def resolve_path(self, user_path: str) -> Path:
        path = Path(user_path).expanduser()
        if not path.is_absolute():
            path = self.config.workspace_dir / path
        return path.resolve()

    def read_status(self) -> str:
        result = self._execute_script("check_status", {})
        if not result.success:
            raise RuntimeError(result.output)

        status = parse_status_output(result.output)
        return (
            "CODESYS Status:\n"
            f" - Scripting OK: {status.get('Scripting OK', 'Unknown')}\n"
            f" - Project Open: {status.get('Project Open', 'Unknown')}\n"
            f" - Project Name: {status.get('Project Name', 'Unknown')}\n"
            f" - Project Path: {status.get('Project Path', 'N/A')}"
        )

    def read_project_structure(self, project_path: str) -> str:
        resolved_path = self.resolve_path(project_path)
        result = self._execute_script(
            "get_project_structure",
            {"PROJECT_FILE_PATH": self._quoted(resolved_path)},
        )
        if not result.success:
            raise RuntimeError(result.output)
        return parse_project_structure_output(result.output)

    def read_pou_code(self, project_path: str, pou_path: str) -> str:
        resolved_path = self.resolve_path(project_path)
        result = self._execute_script(
            "get_pou_code",
            {
                "PROJECT_FILE_PATH": self._quoted(resolved_path),
                "POU_FULL_PATH": self._quoted(self._sanitize_object_path(pou_path)),
            },
        )
        if not result.success:
            raise RuntimeError(result.output)
        pou_code = parse_pou_code_output(result.output)
        return (
            "// ----- Declaration -----\n"
            f"{pou_code.declaration}\n\n"
            "// ----- Implementation -----\n"
            f"{pou_code.implementation}"
        )

    def open_project(self, file_path: str) -> OperationResult:
        resolved_path = self.resolve_path(file_path)
        result = self._execute_script(
            "open_project",
            {"PROJECT_FILE_PATH": self._quoted(resolved_path)},
        )
        return self._tool_result(
            result,
            success_message=f"Project opened: {resolved_path}",
            failure_message=f"Failed to open project {resolved_path}.",
        )

    def create_project(self, file_path: str) -> OperationResult:
        resolved_path = self.resolve_path(file_path)
        if resolved_path.suffix.lower() != ".project":
            return OperationResult(
                success=False,
                message="Error: filePath must end with .project.",
            )
        if resolved_path.exists():
            return OperationResult(
                success=False,
                message=f"Error: Project already exists: {resolved_path}",
            )
        template_path = self._find_template_path()
        resolved_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            shutil.copy2(template_path, resolved_path)
        except Exception as exc:
            return OperationResult(
                success=False,
                message=f"Failed to create project {resolved_path}.\n\n{exc}",
            )
        return OperationResult(
            success=True,
            message=f"Project created from template: {resolved_path}",
            raw_output=(
                f"{SCRIPT_SUCCESS_MARKER}: Project copied from template.\n"
                f"Template: {template_path}\n"
                f"Target: {resolved_path}"
            ),
        )

    def save_project(self, project_file_path: str) -> OperationResult:
        resolved_path = self.resolve_path(project_file_path)
        result = self._execute_script(
            "save_project",
            {"PROJECT_FILE_PATH": self._quoted(resolved_path)},
        )
        return self._tool_result(
            result,
            success_message=f"Project saved: {resolved_path}",
            failure_message=f"Failed to save project {resolved_path}.",
        )

    def create_pou(
        self,
        project_file_path: str,
        name: str,
        pou_type: str,
        language: str,
        parent_path: str,
    ) -> OperationResult:
        resolved_path = self.resolve_path(project_file_path)
        result = self._execute_script(
            "create_pou",
            {
                "PROJECT_FILE_PATH": self._quoted(resolved_path),
                "POU_NAME": self._quoted(name.strip()),
                "POU_TYPE_STR": self._quoted(pou_type),
                "IMPL_LANGUAGE_STR": self._quoted(language),
                "PARENT_PATH": self._quoted(self._sanitize_object_path(parent_path)),
            },
        )
        return self._tool_result(
            result,
            success_message=f"POU '{name.strip()}' created in '{parent_path}' of {resolved_path}. Project saved.",
            failure_message=f"Failed to create POU '{name.strip()}'.",
        )

    def set_pou_code(
        self,
        project_file_path: str,
        pou_path: str,
        declaration_code: str | None,
        implementation_code: str | None,
    ) -> OperationResult:
        if declaration_code is None and implementation_code is None:
            return OperationResult(
                success=False,
                message="Error: At least one of declarationCode or implementationCode must be provided.",
            )

        resolved_path = self.resolve_path(project_file_path)
        result = self._execute_script(
            "set_pou_code",
            {
                "PROJECT_FILE_PATH": self._quoted(resolved_path),
                "POU_FULL_PATH": self._quoted(self._sanitize_object_path(pou_path)),
                "HAS_DECLARATION_CONTENT": "True" if declaration_code is not None else "False",
                "HAS_IMPLEMENTATION_CONTENT": "True" if implementation_code is not None else "False",
                "DECLARATION_CONTENT": self._quoted(declaration_code or ""),
                "IMPLEMENTATION_CONTENT": self._quoted(implementation_code or ""),
            },
        )
        return self._tool_result(
            result,
            success_message=f"Code set for '{pou_path}' in {resolved_path}. Project saved.",
            failure_message=f"Failed to set code for '{pou_path}'.",
        )

    def create_property(
        self,
        project_file_path: str,
        parent_pou_path: str,
        property_name: str,
        property_type: str,
    ) -> OperationResult:
        resolved_path = self.resolve_path(project_file_path)
        result = self._execute_script(
            "create_property",
            {
                "PROJECT_FILE_PATH": self._quoted(resolved_path),
                "PARENT_POU_FULL_PATH": self._quoted(self._sanitize_object_path(parent_pou_path)),
                "PROPERTY_NAME": self._quoted(property_name.strip()),
                "PROPERTY_TYPE": self._quoted(property_type.strip()),
            },
        )
        return self._tool_result(
            result,
            success_message=f"Property '{property_name.strip()}' created under '{parent_pou_path}' in {resolved_path}. Project saved.",
            failure_message=f"Failed to create property '{property_name.strip()}'.",
        )

    def create_method(
        self,
        project_file_path: str,
        parent_pou_path: str,
        method_name: str,
        return_type: str | None,
    ) -> OperationResult:
        resolved_path = self.resolve_path(project_file_path)
        result = self._execute_script(
            "create_method",
            {
                "PROJECT_FILE_PATH": self._quoted(resolved_path),
                "PARENT_POU_FULL_PATH": self._quoted(self._sanitize_object_path(parent_pou_path)),
                "METHOD_NAME": self._quoted(method_name.strip()),
                "RETURN_TYPE": self._quoted((return_type or "").strip()),
            },
        )
        return self._tool_result(
            result,
            success_message=f"Method '{method_name.strip()}' created under '{parent_pou_path}' in {resolved_path}. Project saved.",
            failure_message=f"Failed to create method '{method_name.strip()}'.",
        )

    def compile_project(self, project_file_path: str) -> OperationResult:
        resolved_path = self.resolve_path(project_file_path)
        result = self._execute_script(
            "compile_project",
            {"PROJECT_FILE_PATH": self._quoted(resolved_path)},
        )
        if not result.success:
            return OperationResult(
                success=False,
                message=f"Failed to initiate compilation for {resolved_path}.\n\n{result.output}",
                raw_output=result.output,
            )

        report = parse_compile_report(result.output)
        message = (
            f"Compilation finished for {resolved_path}.\n"
            f"Errors: {report.error_count}\n"
            f"Warnings: {report.warning_count}\n"
            f"Infos: {report.info_count}"
        )
        if report.messages:
            message += f"\n\nBuild messages:\n{report.messages}"

        return OperationResult(
            success=report.error_count == 0,
            message=message,
            raw_output=result.output,
        )

    def create_dut(
        self,
        project_file_path: str,
        name: str,
        dut_type: str,
        parent_path: str,
        base_type: str | None,
        declaration_code: str | None,
    ) -> OperationResult:
        if dut_type == "Alias" and not (base_type or "").strip():
            return OperationResult(
                success=False,
                message="Error: baseType is required when type is Alias.",
            )

        resolved_path = self.resolve_path(project_file_path)
        result = self._execute_script(
            "create_dut",
            {
                "PROJECT_FILE_PATH": self._quoted(resolved_path),
                "DUT_NAME": self._quoted(name.strip()),
                "DUT_TYPE_STR": self._quoted(dut_type),
                "PARENT_PATH": self._quoted(self._sanitize_object_path(parent_path)),
                "HAS_BASE_TYPE": "True" if base_type is not None and base_type.strip() else "False",
                "BASE_TYPE": self._quoted((base_type or "").strip()),
                "HAS_DECLARATION_CONTENT": "True" if declaration_code is not None else "False",
                "DECLARATION_CONTENT": self._quoted(declaration_code or ""),
            },
        )
        return self._tool_result(
            result,
            success_message=f"DUT '{name.strip()}' created under '{parent_path}' in {resolved_path}. Project saved.",
            failure_message=f"Failed to create DUT '{name.strip()}'.",
        )


    def close_project(self, project_file_path: str) -> OperationResult:
        resolved_path = self.resolve_path(project_file_path)
        result = self._execute_script("close_project", {"PROJECT_FILE_PATH": self._quoted(resolved_path)})
        return self._tool_result(
            result,
            success_message=f"Project closed: {resolved_path}",
            failure_message=f"Failed to close project {resolved_path}.",
        )

    def delete_object(self, project_file_path: str, object_path: str) -> OperationResult:
        resolved_path = self.resolve_path(project_file_path)
        result = self._execute_script(
            "delete_object",
            {
                "PROJECT_FILE_PATH": self._quoted(resolved_path),
                "OBJECT_PATH": self._quoted(self._sanitize_object_path(object_path)),
            },
        )
        return self._tool_result(
            result,
            success_message=f"Object deleted: {object_path}",
            failure_message=f"Failed to delete object '{object_path}'.",
        )

    def rename_object(self, project_file_path: str, object_path: str, new_name: str, update_references: bool) -> OperationResult:
        resolved_path = self.resolve_path(project_file_path)
        result = self._execute_script(
            "rename_object",
            {
                "PROJECT_FILE_PATH": self._quoted(resolved_path),
                "OBJECT_PATH": self._quoted(self._sanitize_object_path(object_path)),
                "NEW_NAME": self._quoted(new_name.strip()),
                "UPDATE_REFERENCES": "1" if update_references else "0",
            },
        )
        return self._tool_result(
            result,
            success_message=f"Object renamed: '{object_path}' -> '{new_name.strip()}'",
            failure_message=f"Failed to rename object '{object_path}'.",
        )

    def create_folder(self, project_file_path: str, name: str, parent_path: str) -> OperationResult:
        resolved_path = self.resolve_path(project_file_path)
        result = self._execute_script(
            "create_folder",
            {
                "PROJECT_FILE_PATH": self._quoted(resolved_path),
                "FOLDER_NAME": self._quoted(name.strip()),
                "PARENT_PATH": self._quoted(self._sanitize_object_path(parent_path)),
            },
        )
        return self._tool_result(
            result,
            success_message=f"Folder '{name.strip()}' created under '{parent_path}' in {resolved_path}. Project saved.",
            failure_message=f"Failed to create folder '{name.strip()}'.",
        )

    def create_gvl(self, project_file_path: str, name: str, parent_path: str) -> OperationResult:
        resolved_path = self.resolve_path(project_file_path)
        result = self._execute_script(
            "create_gvl",
            {
                "PROJECT_FILE_PATH": self._quoted(resolved_path),
                "GVL_NAME": self._quoted(name.strip()),
                "PARENT_PATH": self._quoted(self._sanitize_object_path(parent_path)),
            },
        )
        return self._tool_result(
            result,
            success_message=f"GVL '{name.strip()}' created under '{parent_path}' in {resolved_path}. Project saved.",
            failure_message=f"Failed to create GVL '{name.strip()}'.",
        )

    def add_library(self, project_file_path: str, library_name: str) -> OperationResult:
        resolved_path = self.resolve_path(project_file_path)
        result = self._execute_script(
            "add_library",
            {
                "PROJECT_FILE_PATH": self._quoted(resolved_path),
                "LIB_NAME": self._quoted(library_name.strip()),
            },
        )
        return self._tool_result(
            result,
            success_message=f"Library '{library_name.strip()}' added to {resolved_path}. Project saved.",
            failure_message=f"Failed to add library '{library_name.strip()}'.",
        )

    def remove_library(self, project_file_path: str, library_name: str) -> OperationResult:
        resolved_path = self.resolve_path(project_file_path)
        result = self._execute_script(
            "remove_library",
            {
                "PROJECT_FILE_PATH": self._quoted(resolved_path),
                "LIB_NAME": self._quoted(library_name.strip()),
            },
        )
        return self._tool_result(
            result,
            success_message=f"Library '{library_name.strip()}' removed from {resolved_path}. Project saved.",
            failure_message=f"Failed to remove library '{library_name.strip()}'.",
        )

    def list_project_libraries(self, project_file_path: str) -> OperationResult:
        resolved_path = self.resolve_path(project_file_path)
        result = self._execute_script(
            "list_project_libraries",
            {"PROJECT_FILE_PATH": self._quoted(resolved_path)},
        )
        return self._tool_result(
            result,
            success_message=f"Libraries listed for {resolved_path}.",
            failure_message=f"Failed to list libraries for {resolved_path}.",
        )

    def get_all_pou_code(self, project_file_path: str) -> OperationResult:
        resolved_path = self.resolve_path(project_file_path)
        result = self._execute_script(
            "get_all_pou_code",
            {"PROJECT_FILE_PATH": self._quoted(resolved_path)},
        )
        return self._tool_result(
            result,
            success_message=f"All POU code retrieved for {resolved_path}.",
            failure_message=f"Failed to get all POU code for {resolved_path}.",
        )

    def search_code(self, project_file_path: str, pattern: str, case_sensitive: bool) -> OperationResult:
        resolved_path = self.resolve_path(project_file_path)
        result = self._execute_script(
            "search_code",
            {
                "PROJECT_FILE_PATH": self._quoted(resolved_path),
                "SEARCH_PATTERN": self._quoted(pattern),
                "CASE_SENSITIVE": "1" if case_sensitive else "0",
            },
        )
        return self._tool_result(
            result,
            success_message=f"Code search completed for pattern '{pattern}' in {resolved_path}.",
            failure_message=f"Failed to search code in {resolved_path}.",
        )

    # ---- P2: Online debugging tools ----

    def connect_to_device(
        self,
        project_file_path: str,
        gateway_address: str | None,
        device_name: str | None,
    ) -> OperationResult:
        resolved_path = self.resolve_path(project_file_path)
        result = self._execute_script(
            "connect_to_device",
            {
                "PROJECT_FILE_PATH": self._quoted(resolved_path),
                "GATEWAY_ADDRESS": self._quoted(gateway_address or ""),
                "DEVICE_NAME": self._quoted(device_name or ""),
            },
        )
        return self._tool_result(
            result,
            success_message=f"Connected to device (gateway={gateway_address or 'default'}, device={device_name or 'default'}) for {resolved_path}.",
            failure_message=f"Failed to connect to device for {resolved_path}.",
        )

    def read_variable(
        self,
        project_file_path: str,
        variable_path: str,
    ) -> OperationResult:
        resolved_path = self.resolve_path(project_file_path)
        result = self._execute_script(
            "read_variable",
            {
                "PROJECT_FILE_PATH": self._quoted(resolved_path),
                "VARIABLE_PATH": self._quoted(variable_path.strip()),
            },
        )
        return self._tool_result(
            result,
            success_message=f"Variable '{variable_path.strip()}' read from {resolved_path}.",
            failure_message=f"Failed to read variable '{variable_path.strip()}' from {resolved_path}.",
        )

    def write_variable(
        self,
        project_file_path: str,
        variable_path: str,
        variable_value: str,
        value_type: str | None,
    ) -> OperationResult:
        resolved_path = self.resolve_path(project_file_path)
        result = self._execute_script(
            "write_variable",
            {
                "PROJECT_FILE_PATH": self._quoted(resolved_path),
                "VARIABLE_PATH": self._quoted(variable_path.strip()),
                "VARIABLE_VALUE": self._quoted(variable_value),
                "VALUE_TYPE": self._quoted((value_type or "").strip()),
            },
        )
        return self._tool_result(
            result,
            success_message=f"Variable '{variable_path.strip()}' written to {resolved_path}.",
            failure_message=f"Failed to write variable '{variable_path.strip()}' to {resolved_path}.",
        )

    def download_to_device(
        self,
        project_file_path: str,
        download_mode: str,
    ) -> OperationResult:
        resolved_path = self.resolve_path(project_file_path)
        result = self._execute_script(
            "download_to_device",
            {
                "PROJECT_FILE_PATH": self._quoted(resolved_path),
                "DOWNLOAD_MODE": self._quoted(download_mode),
            },
        )
        return self._tool_result(
            result,
            success_message=f"Download (mode={download_mode}) completed for {resolved_path}.",
            failure_message=f"Failed to download to device for {resolved_path}.",
        )

    def start_stop_application(
        self,
        project_file_path: str,
        action: str,
    ) -> OperationResult:
        resolved_path = self.resolve_path(project_file_path)
        result = self._execute_script(
            "start_stop_application",
            {
                "PROJECT_FILE_PATH": self._quoted(resolved_path),
                "ACTION": self._quoted(action),
            },
        )
        return self._tool_result(
            result,
            success_message=f"Application '{action}' completed for {resolved_path}.",
            failure_message=f"Failed to '{action}' application for {resolved_path}.",
        )

    def _execute_script(self, script_name: str, params: dict[str, str]) -> ScriptExecutionResult:
        return execute_xs_script(render_script(script_name, params), self.config)

    def _tool_result(
        self,
        result: ScriptExecutionResult,
        success_message: str,
        failure_message: str,
    ) -> OperationResult:
        if result.success and SCRIPT_SUCCESS_MARKER in result.output:
            return OperationResult(success=True, message=success_message, raw_output=result.output)
        return OperationResult(
            success=False,
            message=f"{failure_message}\n\n{result.output}",
            raw_output=result.output,
        )

    def _quoted(self, value: str | Path) -> str:
        return escape_python_string(str(value))

    def _sanitize_object_path(self, object_path: str) -> str:
        return object_path.replace("\\", "/").strip("/")

    def _find_template_path(self) -> Path:
        candidates = []
        if self.config.template_path is not None:
            candidates.append(self.config.template_path)
        candidates.extend([
            DEFAULT_TEMPLATE_PATH,
            DEFAULT_STANDARD_TEMPLATE_PATH,
            self.config.codesys_path.parent.parent / "Templates" / "Standard.project",
        ])
        program_data = Path(os.getenv("ProgramData", r"C:\ProgramData"))
        candidates.extend(
            [
                program_data / "CODESYS" / "CODESYS" / self.config.profile_name / "Templates" / "Standard.project",
                program_data / "CODESYS" / "Templates" / "Standard.project",
            ]
        )
        for candidate in candidates:
            if candidate.exists():
                return candidate.resolve()
        raise FileNotFoundError(
            "No XS Studio project template was found in the configured/default locations."
        )
