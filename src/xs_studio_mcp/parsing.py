from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Final
from urllib.parse import unquote

from xs_studio_mcp.constants import (
    BUILD_MESSAGES_END_MARKER,
    BUILD_MESSAGES_START_MARKER,
    POU_CODE_TEMPLATE,
    POU_DECLARATION_END_MARKER,
    POU_DECLARATION_START_MARKER,
    POU_IMPLEMENTATION_END_MARKER,
    POU_IMPLEMENTATION_START_MARKER,
    PROJECT_STRUCTURE_END_MARKER,
    PROJECT_STRUCTURE_START_MARKER,
    PROJECT_STRUCTURE_TEMPLATE,
)

PROJECT_STRUCTURE_URI_RE: Final = re.compile(
    r"^codesys://project/(?P<project_path>.+?\.project)/structure$"
)
POU_CODE_URI_RE: Final = re.compile(
    r"^codesys://project/(?P<project_path>.+?\.project)/pou/(?P<pou_path>.+)/code$"
)


@dataclass(slots=True)
class CompileReport:
    error_count: int
    warning_count: int
    info_count: int
    messages: str


@dataclass(slots=True)
class PouCode:
    declaration: str
    implementation: str


def escape_python_string(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"""', '\\"\\"\\"')


def extract_between_markers(output: str, start: str, end: str) -> str:
    if start not in output or end not in output:
        return ""
    start_index = output.index(start) + len(start)
    end_index = output.index(end, start_index)
    return output[start_index:end_index].strip()


def parse_status_output(output: str) -> dict[str, str]:
    parsed: dict[str, str] = {}
    for line in output.splitlines():
        match = re.match(r"^([^:]+):\s*(.*)$", line.strip())
        if match:
            parsed[match.group(1).strip()] = match.group(2).strip()
    return parsed


def parse_project_structure_output(output: str) -> str:
    structure = extract_between_markers(
        output,
        PROJECT_STRUCTURE_START_MARKER,
        PROJECT_STRUCTURE_END_MARKER,
    )
    if not structure:
        raise ValueError("Project structure markers were not found in script output.")
    return structure


def parse_pou_code_output(output: str) -> PouCode:
    declaration = extract_between_markers(
        output,
        POU_DECLARATION_START_MARKER,
        POU_DECLARATION_END_MARKER,
    )
    implementation = extract_between_markers(
        output,
        POU_IMPLEMENTATION_START_MARKER,
        POU_IMPLEMENTATION_END_MARKER,
    )
    return PouCode(declaration=declaration, implementation=implementation)


def parse_compile_report(output: str) -> CompileReport:
    error_count = _extract_count(output, "COMPILE_ERRORS")
    warning_count = _extract_count(output, "COMPILE_WARNINGS")
    info_count = _extract_count(output, "COMPILE_INFOS")
    messages = extract_between_markers(
        output,
        BUILD_MESSAGES_START_MARKER,
        BUILD_MESSAGES_END_MARKER,
    )
    return CompileReport(
        error_count=error_count,
        warning_count=warning_count,
        info_count=info_count,
        messages=messages,
    )


def parse_project_structure_uri(uri: str) -> str | None:
    match = PROJECT_STRUCTURE_URI_RE.match(uri)
    if not match:
        return None
    return unquote(match.group("project_path"))


def parse_pou_code_uri(uri: str) -> tuple[str, str] | None:
    match = POU_CODE_URI_RE.match(uri)
    if not match:
        return None
    return unquote(match.group("project_path")), unquote(match.group("pou_path"))


def _extract_count(output: str, label: str) -> int:
    match = re.search(rf"^{label}:\s*(\d+)$", output, re.MULTILINE)
    if not match:
        return 0
    return int(match.group(1))


def resource_templates() -> list[str]:
    return [PROJECT_STRUCTURE_TEMPLATE, POU_CODE_TEMPLATE]

