from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class SchemaModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PouType(str, Enum):
    PROGRAM = "Program"
    FUNCTION_BLOCK = "FunctionBlock"
    FUNCTION = "Function"


class ImplementationLanguage(str, Enum):
    ST = "ST"
    LD = "LD"
    FBD = "FBD"
    SFC = "SFC"
    IL = "IL"
    CFC = "CFC"
    STRUCTURED_TEXT = "StructuredText"
    LADDER_DIAGRAM = "LadderDiagram"
    FUNCTION_BLOCK_DIAGRAM = "FunctionBlockDiagram"
    SEQUENTIAL_FUNCTION_CHART = "SequentialFunctionChart"
    INSTRUCTION_LIST = "InstructionList"
    CONTINUOUS_FUNCTION_CHART = "ContinuousFunctionChart"


class DutType(str, Enum):
    STRUCTURE = "Structure"
    ENUMERATION = "Enumeration"
    ALIAS = "Alias"
    UNION = "Union"
    ENUMERATION_WITH_TEXT_LIST = "EnumerationWithTextList"


class OpenProjectArgs(SchemaModel):
    filePath: str = Field(
        ...,
        description="Path to the project file (e.g., 'C:/Projects/MyPLC.project').",
    )


class CreateProjectArgs(SchemaModel):
    filePath: str = Field(
        ...,
        description="Path where the new project file should be created.",
    )


class SaveProjectArgs(SchemaModel):
    projectFilePath: str = Field(
        ...,
        description="Path to the project file to ensure is open before saving.",
    )


class CreatePouArgs(SchemaModel):
    projectFilePath: str = Field(..., description="Path to the project file.")
    name: str = Field(..., description="Name for the new POU.")
    type: PouType = Field(..., description="Type of POU.")
    language: ImplementationLanguage = Field(
        ...,
        description="Implementation language.",
    )
    parentPath: str = Field(
        ...,
        description="Relative path under project root or application where the POU should be created.",
    )


class SetPouCodeArgs(SchemaModel):
    projectFilePath: str = Field(..., description="Path to the project file.")
    pouPath: str = Field(
        ...,
        description="Full relative path to the target object.",
    )
    declarationCode: str | None = Field(
        default=None,
        description="Code for the declaration part. If omitted, declaration is unchanged.",
    )
    implementationCode: str | None = Field(
        default=None,
        description="Code for the implementation part. If omitted, implementation is unchanged.",
    )


class CreatePropertyArgs(SchemaModel):
    projectFilePath: str = Field(..., description="Path to the project file.")
    parentPouPath: str = Field(..., description="Relative path to the parent Function Block POU.")
    propertyName: str = Field(..., description="Name for the new property.")
    propertyType: str = Field(..., description="Data type of the property.")


class CreateMethodArgs(SchemaModel):
    projectFilePath: str = Field(..., description="Path to the project file.")
    parentPouPath: str = Field(..., description="Relative path to the parent Function Block POU.")
    methodName: str = Field(..., description="Name for the new method.")
    returnType: str | None = Field(
        default=None,
        description="Return type. Omit or leave empty for no return value.",
    )


class CompileProjectArgs(SchemaModel):
    projectFilePath: str = Field(..., description="Path to the project file.")


class CreateDutArgs(SchemaModel):
    projectFilePath: str = Field(..., description="Path to the project file.")
    name: str = Field(..., description="Name for the new DUT.")
    type: DutType = Field(..., description="Type of DUT.")
    parentPath: str = Field(..., description="Parent container path where the DUT should be created.")
    baseType: str | None = Field(
        default=None,
        description="Base type. Required for Alias, optional for Structure and Enumeration.",
    )
    declarationCode: str | None = Field(
        default=None,
        description="Declaration text to write into the DUT after creation.",
    )


class CloseProjectArgs(SchemaModel):
    projectFilePath: str = Field(..., description="Path to the project file to close.")


class DeleteObjectArgs(SchemaModel):
    projectFilePath: str = Field(..., description="Path to the project file.")
    objectPath: str = Field(
        ...,
        description="Full relative path to the object to delete.",
    )


class RenameObjectArgs(SchemaModel):
    projectFilePath: str = Field(..., description="Path to the project file.")
    objectPath: str = Field(
        ...,
        description="Full relative path to the object to rename.",
    )
    newName: str = Field(..., description="New name for the object.")
    updateReferences: bool = Field(
        default=False,
        description="If true, attempt to update references in other POUs (best-effort).",
    )


class CreateFolderArgs(SchemaModel):
    projectFilePath: str = Field(..., description="Path to the project file.")
    name: str = Field(..., description="Name for the new folder.")
    parentPath: str = Field(
        ...,
        description="Parent container path where the folder should be created.",
    )


class CreateGvlArgs(SchemaModel):
    projectFilePath: str = Field(..., description="Path to the project file.")
    name: str = Field(..., description="Name for the new GVL.")
    parentPath: str = Field(
        ...,
        description="Parent container path where the GVL should be created.",
    )


class AddLibraryArgs(SchemaModel):
    projectFilePath: str = Field(..., description="Path to the project file.")
    libraryName: str = Field(
        ...,
        description="Name of the library to add (e.g. 'Standard', 'Util').",
    )


class RemoveLibraryArgs(SchemaModel):
    projectFilePath: str = Field(..., description="Path to the project file.")
    libraryName: str = Field(
        ...,
        description="Name of the library to remove.",
    )


class ListProjectLibrariesArgs(SchemaModel):
    projectFilePath: str = Field(..., description="Path to the project file.")


class GetAllPouCodeArgs(SchemaModel):
    projectFilePath: str = Field(..., description="Path to the project file.")


class SearchCodeArgs(SchemaModel):
    projectFilePath: str = Field(..., description="Path to the project file.")
    pattern: str = Field(
        ...,
        description="Search pattern (plain text or regex).",
    )
    caseSensitive: bool = Field(
        default=False,
        description="If true, match case-sensitively.",
    )


# ---- P2: Online debugging tools ----

class DownloadMode(str, Enum):
    AUTO = "auto"
    ONLINE_CHANGE = "online_change"
    FULL = "full"


class AppAction(str, Enum):
    START = "start"
    STOP = "stop"
    RESET = "reset"


class ConnectToDeviceArgs(SchemaModel):
    projectFilePath: str = Field(..., description="Path to the project file.")
    gatewayAddress: str | None = Field(
        default=None,
        description="Gateway address (IP or hostname). Leave empty for the default gateway.",
    )
    deviceName: str | None = Field(
        default=None,
        description="Device name in the project tree. Leave empty for the default device.",
    )


class ReadVariableArgs(SchemaModel):
    projectFilePath: str = Field(..., description="Path to the project file.")
    variablePath: str = Field(
        ...,
        description="Full path of the variable to read (e.g. 'GVL.counter', 'PLC_PRG.xSwitch').",
    )


class WriteVariableArgs(SchemaModel):
    projectFilePath: str = Field(..., description="Path to the project file.")
    variablePath: str = Field(
        ...,
        description="Full path of the variable to write (e.g. 'GVL.counter').",
    )
    variableValue: str = Field(
        ...,
        description="Value to write as a string. Will be coerced based on valueType.",
    )
    valueType: str | None = Field(
        default=None,
        description="Type hint for coercion: 'BOOL', 'INT', 'REAL', 'STRING', etc. Defaults to raw string.",
    )


class DownloadToDeviceArgs(SchemaModel):
    projectFilePath: str = Field(..., description="Path to the project file.")
    downloadMode: DownloadMode = Field(
        default=DownloadMode.AUTO,
        description="Download mode: 'auto' (try online change), 'online_change', or 'full'.",
    )


class StartStopApplicationArgs(SchemaModel):
    projectFilePath: str = Field(..., description="Path to the project file.")
    action: AppAction = Field(
        ...,
        description="Action to perform: 'start', 'stop', or 'reset'.",
    )

