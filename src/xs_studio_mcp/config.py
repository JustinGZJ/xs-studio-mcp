from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

from xs_studio_mcp.constants import (
    DEFAULT_CODESYS_PATH,
    DEFAULT_PROFILE_FILE,
    DEFAULT_TEMPLATE_PATH,
    PROFILE_FILE_GLOB,
)


@dataclass(slots=True)
class ServerConfig:
    codesys_path: Path
    profile_name: str
    workspace_dir: Path
    template_path: Path | None = None


def derive_profile_name_from_file(profile_path: Path) -> str:
    name = profile_path.name
    for suffix in (".profile.xml", ".profile"):
        if name.endswith(suffix):
            return name[: -len(suffix)]
    return profile_path.stem


def _version_sort_key(profile_name: str) -> tuple[int, ...]:
    match = re.findall(r"\d+", profile_name)
    if not match:
        return (0,)
    return tuple(int(part) for part in match)


def detect_default_codesys_path() -> Path:
    if DEFAULT_CODESYS_PATH.exists():
        return DEFAULT_CODESYS_PATH
    raise FileNotFoundError(
        f"XS Studio executable not found at default path: {DEFAULT_CODESYS_PATH}"
    )


def find_default_profile_file() -> Path:
    if DEFAULT_PROFILE_FILE.exists():
        return DEFAULT_PROFILE_FILE

    profiles_dir = DEFAULT_PROFILE_FILE.parent
    candidates = sorted(
        profiles_dir.glob(PROFILE_FILE_GLOB),
        key=lambda path: _version_sort_key(derive_profile_name_from_file(path)),
        reverse=True,
    )
    if candidates:
        return candidates[0]

    raise FileNotFoundError(
        f"Unable to locate an XS Studio profile under: {profiles_dir}"
    )


def detect_default_profile_name() -> str:
    return derive_profile_name_from_file(find_default_profile_file())


def detect_default_template_path() -> Path | None:
    if DEFAULT_TEMPLATE_PATH.exists():
        return DEFAULT_TEMPLATE_PATH.resolve()
    return None


def build_server_config(
    codesys_path: str | None = None,
    profile_name: str | None = None,
    workspace_dir: str | None = None,
    template_path: str | None = None,
) -> ServerConfig:
    configured_workspace_dir = Path(workspace_dir or os.getcwd()).expanduser().resolve()
    configured_codesys_path = Path(
        codesys_path
        or os.getenv("XS_STUDIO_PATH")
        or os.getenv("CODESYS_PATH")
        or detect_default_codesys_path()
    ).expanduser()
    configured_profile_name = (
        profile_name
        or os.getenv("XS_STUDIO_PROFILE")
        or os.getenv("CODESYS_PROFILE")
        or detect_default_profile_name()
    )
    configured_template_path = (
        template_path
        or os.getenv("XS_STUDIO_TEMPLATE_PATH")
        or os.getenv("CODESYS_TEMPLATE_PATH")
    )
    resolved_template_path: Path | None = None
    if configured_template_path:
        resolved_template_path = Path(configured_template_path).expanduser()
        if not resolved_template_path.is_absolute():
            resolved_template_path = configured_workspace_dir / resolved_template_path
        if not resolved_template_path.exists():
            raise FileNotFoundError(
                f"Configured XS Studio template project does not exist: {resolved_template_path}"
            )
        resolved_template_path = resolved_template_path.resolve()
    else:
        resolved_template_path = detect_default_template_path()

    if not configured_codesys_path.exists():
        raise FileNotFoundError(
            f"Configured XS Studio executable does not exist: {configured_codesys_path}"
        )

    return ServerConfig(
        codesys_path=configured_codesys_path.resolve(),
        profile_name=configured_profile_name,
        workspace_dir=configured_workspace_dir,
        template_path=resolved_template_path,
    )
