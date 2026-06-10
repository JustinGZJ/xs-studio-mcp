from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

import mcp.types as types
from mcp.server.lowlevel.helper_types import ReadResourceContents
from mcp.server.lowlevel.server import NotificationOptions, Server

from xs_studio_mcp import __version__
from xs_studio_mcp.config import ServerConfig
from xs_studio_mcp.constants import (
    POU_CODE_TEMPLATE,
    PROJECT_STATUS_URI,
    PROJECT_STRUCTURE_TEMPLATE,
    SERVER_NAME,
)
from xs_studio_mcp.parsing import parse_pou_code_uri, parse_project_structure_uri
from xs_studio_mcp.schemas import (
    AddLibraryArgs,
    CloseProjectArgs,
    CompileProjectArgs,
    ConnectToDeviceArgs,
    CreateDutArgs,
    CreateFolderArgs,
    CreateGvlArgs,
    CreateMethodArgs,
    CreatePouArgs,
    CreateProjectArgs,
    CreatePropertyArgs,
    DeleteObjectArgs,
    DownloadToDeviceArgs,
    GetAllPouCodeArgs,
    ListProjectLibrariesArgs,
    OpenProjectArgs,
    ReadVariableArgs,
    RemoveLibraryArgs,
    RenameObjectArgs,
    SaveProjectArgs,
    SearchCodeArgs,
    SetPouCodeArgs,
    StartStopApplicationArgs,
    WriteVariableArgs,
)
from xs_studio_mcp.service import OperationResult, XsStudioMcpService


# ---------------------------------------------------------------------------
# Tool registry: each entry binds a name, description, schema and handler.
# Adding a new tool = appending one `_td(...)` call.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ToolDef:
    name: str
    description: str
    schema: type  # pydantic model
    handler: Callable[[Any, XsStudioMcpService], OperationResult]


def _td(
    name: str,
    description: str,
    schema: type,
    handler: Callable[[Any, XsStudioMcpService], OperationResult],
) -> ToolDef:
    return ToolDef(name=name, description=description, schema=schema, handler=handler)


# -- handler helpers (extract fields from validated_args, call service) -------

def _h_open_project(a, svc):
    return svc.open_project(a.filePath)

def _h_create_project(a, svc):
    return svc.create_project(a.filePath)

def _h_save_project(a, svc):
    return svc.save_project(a.projectFilePath)

def _h_close_project(a, svc):
    return svc.close_project(a.projectFilePath)

def _h_create_pou(a, svc):
    return svc.create_pou(a.projectFilePath, a.name, a.type.value, a.language.value, a.parentPath)

def _h_set_pou_code(a, svc):
    return svc.set_pou_code(a.projectFilePath, a.pouPath, a.declarationCode, a.implementationCode)

def _h_create_property(a, svc):
    return svc.create_property(a.projectFilePath, a.parentPouPath, a.propertyName, a.propertyType)

def _h_create_method(a, svc):
    return svc.create_method(a.projectFilePath, a.parentPouPath, a.methodName, a.returnType)

def _h_compile_project(a, svc):
    return svc.compile_project(a.projectFilePath)

def _h_create_dut(a, svc):
    return svc.create_dut(a.projectFilePath, a.name, a.type.value, a.parentPath, a.baseType, a.declarationCode)

def _h_delete_object(a, svc):
    return svc.delete_object(a.projectFilePath, a.objectPath)

def _h_rename_object(a, svc):
    return svc.rename_object(a.projectFilePath, a.objectPath, a.newName, a.updateReferences)

def _h_create_folder(a, svc):
    return svc.create_folder(a.projectFilePath, a.name, a.parentPath)

def _h_create_gvl(a, svc):
    return svc.create_gvl(a.projectFilePath, a.name, a.parentPath)

def _h_add_library(a, svc):
    return svc.add_library(a.projectFilePath, a.libraryName)

def _h_remove_library(a, svc):
    return svc.remove_library(a.projectFilePath, a.libraryName)

def _h_list_project_libraries(a, svc):
    return svc.list_project_libraries(a.projectFilePath)

def _h_get_all_pou_code(a, svc):
    return svc.get_all_pou_code(a.projectFilePath)

def _h_search_code(a, svc):
    return svc.search_code(a.projectFilePath, a.pattern, a.caseSensitive)

# -- P2: Online debugging handlers -------------------------------------------

def _h_connect_to_device(a, svc):
    return svc.connect_to_device(a.projectFilePath, a.gatewayAddress, a.deviceName)

def _h_read_variable(a, svc):
    return svc.read_variable(a.projectFilePath, a.variablePath)

def _h_write_variable(a, svc):
    return svc.write_variable(a.projectFilePath, a.variablePath, a.variableValue, a.valueType)

def _h_download_to_device(a, svc):
    return svc.download_to_device(a.projectFilePath, a.downloadMode.value)

def _h_start_stop_application(a, svc):
    return svc.start_stop_application(a.projectFilePath, a.action.value)


# -- master registry ----------------------------------------------------------

TOOL_REGISTRY: list[ToolDef] = [
    _td("open_project", "Opens an existing CODESYS project file.", OpenProjectArgs, _h_open_project),
    _td("create_project", "Creates a new CODESYS project from the standard template.", CreateProjectArgs, _h_create_project),
    _td("save_project", "Saves the currently open CODESYS project.", SaveProjectArgs, _h_save_project),
    _td("close_project", "Closes the currently open XS Studio project.", CloseProjectArgs, _h_close_project),
    _td("create_pou", "Creates a new Program, Function Block, or Function POU within the specified CODESYS project.", CreatePouArgs, _h_create_pou),
    _td("set_pou_code", "Sets the declaration and/or implementation code for a specific POU, Method, or Property.", SetPouCodeArgs, _h_set_pou_code),
    _td("create_property", "Creates a new Property within a specific Function Block POU.", CreatePropertyArgs, _h_create_property),
    _td("create_method", "Creates a new Method within a specific Function Block POU.", CreateMethodArgs, _h_create_method),
    _td("compile_project", "Compiles the primary application within a CODESYS project.", CompileProjectArgs, _h_compile_project),
    _td("create_dut", "Creates a new DUT within the specified XS Studio project.", CreateDutArgs, _h_create_dut),
    _td("delete_object", "Deletes an object (POU, folder, etc.) from the project by its path.", DeleteObjectArgs, _h_delete_object),
    _td("rename_object", "Renames an object in the project. Optionally updates references in other POUs (best-effort).", RenameObjectArgs, _h_rename_object),
    _td("create_folder", "Creates a new folder in the project tree under the specified parent.", CreateFolderArgs, _h_create_folder),
    _td("create_gvl", "Creates a new Global Variable List (GVL) in the project.", CreateGvlArgs, _h_create_gvl),
    _td("add_library", "Adds a library reference to the project.", AddLibraryArgs, _h_add_library),
    _td("remove_library", "Removes a library reference from the project.", RemoveLibraryArgs, _h_remove_library),
    _td("list_project_libraries", "Lists all library references in the project.", ListProjectLibrariesArgs, _h_list_project_libraries),
    _td("get_all_pou_code", "Retrieves declaration and implementation code for all POUs in the project.", GetAllPouCodeArgs, _h_get_all_pou_code),
    _td("search_code", "Searches for a pattern in all POU code in the project.", SearchCodeArgs, _h_search_code),
    # P2: Online debugging tools
    _td("connect_to_device", "Connects to a PLC device via the configured gateway.", ConnectToDeviceArgs, _h_connect_to_device),
    _td("read_variable", "Reads the current value of a variable from the connected PLC.", ReadVariableArgs, _h_read_variable),
    _td("write_variable", "Writes a value to a variable on the connected PLC (forced write).", WriteVariableArgs, _h_write_variable),
    _td("download_to_device", "Compiles and downloads the project to the connected PLC device.", DownloadToDeviceArgs, _h_download_to_device),
    _td("start_stop_application", "Starts, stops, or resets the application on the connected PLC.", StartStopApplicationArgs, _h_start_stop_application),
]

# Build a name→ToolDef lookup for O(1) dispatch
_TOOL_MAP: dict[str, ToolDef] = {td.name: td for td in TOOL_REGISTRY}


# ---------------------------------------------------------------------------
# Server factory
# ---------------------------------------------------------------------------

def create_server(config: ServerConfig) -> tuple[Server[Any, Any], NotificationOptions]:
    service = XsStudioMcpService(config)
    server: Server[Any, Any] = Server(
        SERVER_NAME,
        version=__version__,
        instructions="Toolkit-compatible MCP server for XS Studio / CODESYS scripting.",
    )

    # -- Resources --------------------------------------------------------------

    @server.list_resources()
    async def handle_list_resources() -> list[types.Resource]:
        return [
            types.Resource(
                uri=PROJECT_STATUS_URI,
                name="project-status",
                description="Check scripting status and currently open XS Studio project state.",
                mimeType="text/plain",
            )
        ]

    @server.list_resource_templates()
    async def handle_list_resource_templates() -> list[types.ResourceTemplate]:
        return [
            types.ResourceTemplate(
                uriTemplate=PROJECT_STRUCTURE_TEMPLATE,
                name="project-structure",
                description="Retrieve the object structure of a specified project.",
                mimeType="text/plain",
            ),
            types.ResourceTemplate(
                uriTemplate=POU_CODE_TEMPLATE,
                name="pou-code",
                description="Read declaration and implementation code for a specified object.",
                mimeType="text/plain",
            ),
        ]

    @server.read_resource()
    async def handle_read_resource(uri: str) -> list[ReadResourceContents]:
        uri_str = str(uri)
        if uri_str == PROJECT_STATUS_URI:
            content = service.read_status()
            return [ReadResourceContents(content=content, mime_type="text/plain")]

        project_path = parse_project_structure_uri(uri_str)
        if project_path is not None:
            content = service.read_project_structure(project_path)
            return [ReadResourceContents(content=content, mime_type="text/plain")]

        pou_code_params = parse_pou_code_uri(uri_str)
        if pou_code_params is not None:
            project_file_path, pou_path = pou_code_params
            content = service.read_pou_code(project_file_path, pou_path)
            return [ReadResourceContents(content=content, mime_type="text/plain")]

        raise ValueError(f"Unsupported resource URI: {uri_str}")

    # -- Tools (auto-generated from TOOL_REGISTRY) ------------------------------

    @server.list_tools()
    async def handle_list_tools() -> list[types.Tool]:
        return [
            types.Tool(
                name=td.name,
                description=td.description,
                inputSchema=td.schema.model_json_schema(),
            )
            for td in TOOL_REGISTRY
        ]

    @server.call_tool(validate_input=True)
    async def handle_call_tool(
        name: str, arguments: dict[str, Any] | None
    ) -> types.CallToolResult:
        td = _TOOL_MAP.get(name)
        if td is None:
            return _to_call_tool_result(
                OperationResult(success=False, message=f"Unknown tool: {name}")
            )

        validated_args = td.schema.model_validate(arguments or {})
        result = td.handler(validated_args, service)
        return _to_call_tool_result(result)

    return server, NotificationOptions(resources_changed=True, tools_changed=True)


def _to_call_tool_result(result: OperationResult) -> types.CallToolResult:
    return types.CallToolResult(
        content=[types.TextContent(type="text", text=result.message)],
        isError=not result.success,
    )
