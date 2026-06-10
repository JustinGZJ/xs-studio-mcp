from __future__ import annotations

from pathlib import Path


SCRIPT_HELPERS: dict[str, tuple[str, ...]] = {
    "open_project": ("ensure_project_open",),
    "create_project": (),
    "save_project": ("ensure_project_open",),
    "close_project": ("ensure_project_open",),
    "create_pou": ("ensure_project_open", "find_object_by_path"),
    "set_pou_code": ("ensure_project_open", "find_object_by_path"),
    "create_property": ("ensure_project_open", "find_object_by_path"),
    "create_method": ("ensure_project_open", "find_object_by_path"),
    "compile_project": ("ensure_project_open",),
    "get_project_structure": ("ensure_project_open",),
    "get_pou_code": ("ensure_project_open", "find_object_by_path"),
    "create_dut": ("ensure_project_open", "find_object_by_path"),
    "delete_object": ("ensure_project_open", "find_object_by_path"),
    "rename_object": ("ensure_project_open", "find_object_by_path"),
    "create_folder": ("ensure_project_open", "find_object_by_path"),
    "create_gvl": ("ensure_project_open", "find_object_by_path"),
    "add_library": ("ensure_project_open",),
    "remove_library": ("ensure_project_open",),
    "list_project_libraries": ("ensure_project_open",),
    "get_all_pou_code": ("ensure_project_open",),
    "search_code": ("ensure_project_open",),
    # P2: Online debugging tools
    "connect_to_device": ("ensure_project_open",),
    "read_variable": ("ensure_project_open",),
    "write_variable": ("ensure_project_open",),
    "download_to_device": ("ensure_project_open",),
    "start_stop_application": ("ensure_project_open",),
}

CODING_HEADER = "# -*- coding: utf-8 -*-"


def _scripts_dir() -> Path:
    return Path(__file__).with_name("scripts")


def load_script_template(script_name: str) -> str:
    filename = script_name if script_name.endswith(".py") else f"{script_name}.py"
    return (_scripts_dir() / filename).read_text(encoding="utf-8")


def render_script(script_name: str, params: dict[str, str]) -> str:
    parts = [CODING_HEADER]
    for helper_name in SCRIPT_HELPERS.get(script_name, ()):
        parts.append(load_script_template(helper_name))
    parts.append(load_script_template(script_name))

    rendered = "\n\n".join(parts)
    for key, value in params.items():
        rendered = rendered.replace(f"{{{key}}}", value)
    return rendered
