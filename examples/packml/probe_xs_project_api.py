import ctypes
import os
from pathlib import Path

from xs_studio_mcp.config import build_server_config
from xs_studio_mcp.interop import execute_xs_script


WORKSPACE = Path(__file__).resolve().parents[2]
LOG_PATH = WORKSPACE / "examples" / "packml" / "probe_xs_project_api.log"
CREATE_TARGET = WORKSPACE / "examples" / "packml" / "ProbeCreate.project"
PATHS_TO_OPEN = [
    ("packml_copy", WORKSPACE / "examples" / "packml" / "PackML.project"),
    ("standard_template", Path(r"D:\Program Files\XS Studio\CODESYS\Templates\Standard.project")),
    ("custom_template", Path(r"C:\Users\zhouweihai\Desktop\未命名2\未命名2.project")),
]


def main() -> int:
    if not is_admin():
        print("Run this probe as Administrator.")
        return 1

    LOG_PATH.unlink(missing_ok=True)
    CREATE_TARGET.unlink(missing_ok=True)

    config = build_server_config(workspace_dir=str(WORKSPACE))
    result = execute_xs_script(build_probe_script(), config, timeout_seconds=180)
    LOG_PATH.write_text(result.output, encoding="utf-8")
    print(result.output)
    return 0 if result.success else 1


def build_probe_script() -> str:
    open_entries = ",\n".join(
        "(%s, %s)" % (python2_unicode_literal(label), python2_unicode_literal(str(path)))
        for label, path in PATHS_TO_OPEN
    )
    script = """
import os
import sys
import traceback
import scriptengine as script_engine

CREATE_TARGET = __CREATE_TARGET__
OPEN_ENTRIES = [
__OPEN_ENTRIES__
]


def show_environment():
    print("PROBE: environment")
    print("cwd=%s" %% os.getcwd())
    try:
        print("has_projects_global=%s" %% bool(projects))
    except Exception as exc:
        print("has_projects_global_error=%s" %% exc)
    try:
        primary = projects.primary
        print("primary=%s" %% primary)
    except Exception as exc:
        print("primary_error=%s" %% exc)


def describe_project(project, label):
    print("%s: project=%s" %% (label, project))
    try:
        print("%s: name=%s" %% (label, project.get_name()))
    except Exception as exc:
        print("%s: name_error=%s" %% (label, exc))
    try:
        print("%s: path=%s" %% (label, project.path))
    except Exception as exc:
        print("%s: path_error=%s" %% (label, exc))
    try:
        children = project.get_children(False)
        print("%s: child_count=%d" %% (label, len(children)))
    except Exception as exc:
        print("%s: children_error=%s" %% (label, exc))


def close_project(project, label):
    try:
        project.close()
        print("%s: close_ok" %% label)
    except Exception as exc:
        print("%s: close_error=%s" %% (label, exc))


def probe_create():
    print("PROBE: create_save_as")
    try:
        if os.path.exists(CREATE_TARGET):
            os.remove(CREATE_TARGET)
        project = projects.create("ProbeCreate", True)
        describe_project(project, "create")
        project.save_as(CREATE_TARGET, "")
        print("create: exists_after_save=%s size=%s" %% (
            os.path.exists(CREATE_TARGET),
            os.path.getsize(CREATE_TARGET) if os.path.exists(CREATE_TARGET) else 0,
        ))
        close_project(project, "create")
    except Exception:
        print("create: exception")
        traceback.print_exc()


def try_open(label, path):
    print("PROBE: open %s -> %s" %% (label, path))
    print("open: exists=%s size=%s" %% (
        os.path.exists(path),
        os.path.getsize(path) if os.path.exists(path) else 0,
    ))
    attempts = [
        ("projects.open(path)", lambda: projects.open(path)),
        ("projects.open(path, '', True)", lambda: projects.open(path, "", True)),
        (
            "script_engine.projects.open(path, update_flags=...)",
            lambda: script_engine.projects.open(
                path,
                update_flags=(
                    script_engine.VersionUpdateFlags.NoUpdates
                    | script_engine.VersionUpdateFlags.SilentMode
                ),
            ),
        ),
    ]
    for attempt_label, opener in attempts:
        try:
            print("open_attempt=%s" %% attempt_label)
            project = opener()
            if project:
                describe_project(project, "open_%s" %% label)
                close_project(project, "open_%s" %% label)
                return
            print("open_result=None")
        except Exception:
            print("open_exception=%s" %% attempt_label)
            traceback.print_exc()


try:
    show_environment()
    probe_create()
    for label, path in OPEN_ENTRIES:
        try_open(label, path)
    print("SCRIPT_SUCCESS: probe complete")
    sys.exit(0)
except Exception:
    traceback.print_exc()
    print("SCRIPT_ERROR: probe failed")
    sys.exit(1)
"""
    return (
        script.replace("__CREATE_TARGET__", python2_unicode_literal(str(CREATE_TARGET)))
        .replace("__OPEN_ENTRIES__", open_entries)
        .replace("%%", "%")
    )


def python2_unicode_literal(value: str) -> str:
    return "u" + ascii(value)


def is_admin() -> bool:
    if os.name != "nt":
        return True
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


if __name__ == "__main__":
    raise SystemExit(main())
