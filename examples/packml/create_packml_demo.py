import argparse
import ctypes
import os
import sys
from pathlib import Path

from xs_studio_mcp.config import build_server_config
from xs_studio_mcp.interop import execute_xs_script
from xs_studio_mcp.parsing import escape_python_string
from xs_studio_mcp.script_loader import load_script_template
from xs_studio_mcp.service import OperationResult, XsStudioMcpService


WORKSPACE = Path(__file__).resolve().parents[2]
PROJECT_PATH = r"examples\packml\PackML.project"

PACKML_STATE_DECLARATION = """TYPE E_PackMLState :
(
    Stopped := 0,
    Resetting := 1,
    Idle := 2,
    Starting := 3,
    Execute := 4,
    Completing := 5,
    Complete := 6,
    Holding := 7,
    Held := 8,
    Unholding := 9,
    Suspending := 10,
    Suspended := 11,
    Unsuspending := 12,
    Aborting := 13,
    Aborted := 14,
    Clearing := 15,
    Stopping := 16
);
END_TYPE"""

PACKML_FB_DECLARATION = """FUNCTION_BLOCK FB_PackMLStateMachine
VAR_INPUT
    Start : BOOL;
    Stop : BOOL;
    Abort : BOOL;
    Clear : BOOL;
    Reset : BOOL;
    Hold : BOOL;
    Unhold : BOOL;
    Suspend : BOOL;
    Unsuspend : BOOL;
    Complete : BOOL;
END_VAR
VAR_OUTPUT
    State : E_PackMLState := E_PackMLState.Stopped;
    StateName : STRING[32];
    Busy : BOOL;
    Done : BOOL;
    Faulted : BOOL;
END_VAR
VAR
    LastState : E_PackMLState := E_PackMLState.Stopped;
END_VAR"""

PACKML_FB_IMPLEMENTATION = """IF Abort THEN
    State := E_PackMLState.Aborting;
ELSIF Stop THEN
    State := E_PackMLState.Stopping;
ELSE
    CASE State OF
        E_PackMLState.Stopped:
            Done := FALSE;
            IF Reset THEN
                State := E_PackMLState.Resetting;
            END_IF;

        E_PackMLState.Resetting:
            State := E_PackMLState.Idle;

        E_PackMLState.Idle:
            IF Start THEN
                State := E_PackMLState.Starting;
            END_IF;

        E_PackMLState.Starting:
            State := E_PackMLState.Execute;

        E_PackMLState.Execute:
            IF Hold THEN
                State := E_PackMLState.Holding;
            ELSIF Suspend THEN
                State := E_PackMLState.Suspending;
            ELSIF Complete THEN
                State := E_PackMLState.Completing;
            END_IF;

        E_PackMLState.Holding:
            State := E_PackMLState.Held;

        E_PackMLState.Held:
            IF Unhold THEN
                State := E_PackMLState.Unholding;
            END_IF;

        E_PackMLState.Unholding:
            State := E_PackMLState.Execute;

        E_PackMLState.Suspending:
            State := E_PackMLState.Suspended;

        E_PackMLState.Suspended:
            IF Unsuspend THEN
                State := E_PackMLState.Unsuspending;
            END_IF;

        E_PackMLState.Unsuspending:
            State := E_PackMLState.Execute;

        E_PackMLState.Completing:
            State := E_PackMLState.Complete;

        E_PackMLState.Complete:
            Done := TRUE;
            IF Reset THEN
                State := E_PackMLState.Resetting;
            END_IF;

        E_PackMLState.Stopping:
            State := E_PackMLState.Stopped;

        E_PackMLState.Aborting:
            State := E_PackMLState.Aborted;

        E_PackMLState.Aborted:
            IF Clear THEN
                State := E_PackMLState.Clearing;
            END_IF;

        E_PackMLState.Clearing:
            State := E_PackMLState.Stopped;
    END_CASE;
END_IF;

Busy :=
    (State = E_PackMLState.Resetting)
    OR (State = E_PackMLState.Starting)
    OR (State = E_PackMLState.Execute)
    OR (State = E_PackMLState.Completing)
    OR (State = E_PackMLState.Holding)
    OR (State = E_PackMLState.Unholding)
    OR (State = E_PackMLState.Suspending)
    OR (State = E_PackMLState.Unsuspending)
    OR (State = E_PackMLState.Aborting)
    OR (State = E_PackMLState.Clearing)
    OR (State = E_PackMLState.Stopping);
Faulted := State = E_PackMLState.Aborted;
LastState := State;

CASE State OF
    E_PackMLState.Stopped: StateName := 'Stopped';
    E_PackMLState.Resetting: StateName := 'Resetting';
    E_PackMLState.Idle: StateName := 'Idle';
    E_PackMLState.Starting: StateName := 'Starting';
    E_PackMLState.Execute: StateName := 'Execute';
    E_PackMLState.Completing: StateName := 'Completing';
    E_PackMLState.Complete: StateName := 'Complete';
    E_PackMLState.Holding: StateName := 'Holding';
    E_PackMLState.Held: StateName := 'Held';
    E_PackMLState.Unholding: StateName := 'Unholding';
    E_PackMLState.Suspending: StateName := 'Suspending';
    E_PackMLState.Suspended: StateName := 'Suspended';
    E_PackMLState.Unsuspending: StateName := 'Unsuspending';
    E_PackMLState.Aborting: StateName := 'Aborting';
    E_PackMLState.Aborted: StateName := 'Aborted';
    E_PackMLState.Clearing: StateName := 'Clearing';
    E_PackMLState.Stopping: StateName := 'Stopping';
END_CASE;"""


def main() -> int:
    configure_console_output()
    parser = argparse.ArgumentParser(description="Create a PackML demo project through XS Studio MCP service.")
    parser.add_argument(
        "--fresh",
        action="store_true",
        help="Delete the generated demo project before creating PackML objects.",
    )
    parser.add_argument(
        "--project-path",
        default=PROJECT_PATH,
        help="Workspace-relative or absolute project path to generate.",
    )
    parser.add_argument(
        "--separate-steps",
        action="store_true",
        help="Run create_dut, create_pou, and set_pou_code as separate XS Studio script calls.",
    )
    parser.add_argument(
        "--reuse-window",
        action="store_true",
        help="Use one reusable XS Studio window for scripting calls.",
    )
    args = parser.parse_args()

    if args.reuse_window:
        os.environ["XS_STUDIO_REUSE_WINDOW"] = "1"
        os.environ["XS_STUDIO_RUN_WITH_UI"] = "1"

    service = XsStudioMcpService(build_server_config(workspace_dir=str(WORKSPACE)))
    project_path = args.project_path
    project_file = service.resolve_path(project_path)

    if not is_admin():
        print(
            "This demo needs Administrator privileges because XS Studio.exe "
            "requires elevation for --runscript on this machine."
        )
        print("Use examples\\packml\\run_packml_demo_admin.cmd or start the terminal as Administrator.")
        return 1

    if args.fresh and project_file.exists():
        project_file.unlink()
        for opt_file in project_file.parent.glob("%s*.opt" % project_file.stem):
            opt_file.unlink(missing_ok=True)

    if not project_file.exists():
        if not report("create_project", service.create_project(project_path)):
            return 1
    else:
        print("=== create_project ===")
        print("success=True")
        print("Project already exists: %s" % project_file)

    if not args.separate_steps:
        return 0 if report("create_packml_objects", create_packml_objects(service, project_path)) else 1

    steps = [
        (
            "create_dut",
            service.create_dut(
                project_path,
                "E_PackMLState",
                "Enumeration",
                "Application",
                None,
                PACKML_STATE_DECLARATION,
            ),
        ),
        (
            "create_pou",
            service.create_pou(
                project_path,
                "FB_PackMLStateMachine",
                "FunctionBlock",
                "ST",
                "Application",
            ),
        ),
        (
            "set_pou_code",
            service.set_pou_code(
                project_path,
                "Application/FB_PackMLStateMachine",
                PACKML_FB_DECLARATION,
                PACKML_FB_IMPLEMENTATION,
            ),
        ),
    ]

    for name, result in steps:
        if not report(name, result):
            return 1
    return 0


def configure_console_output() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")


def create_packml_objects(service: XsStudioMcpService, project_path: str) -> OperationResult:
    resolved_path = service.resolve_path(project_path)
    script = render_packml_script(resolved_path)
    result = execute_xs_script(script, service.config, timeout_seconds=180)
    if not result.success:
        return OperationResult(
            success=False,
            message="Failed to create PackML DUT/FB/code in %s.\n\n%s" % (resolved_path, result.output),
            raw_output=result.output,
        )
    return OperationResult(
        success=True,
        message="PackML objects created in %s. Project saved." % resolved_path,
        raw_output=result.output,
    )


def render_packml_script(project_file: Path) -> str:
    template = r'''
import sys
import traceback
import scriptengine as script_engine

PROJECT_FILE_PATH = """{PROJECT_FILE_PATH}"""
PACKML_STATE_DECLARATION = """{PACKML_STATE_DECLARATION}"""
PACKML_FB_DECLARATION = """{PACKML_FB_DECLARATION}"""
PACKML_FB_IMPLEMENTATION = """{PACKML_FB_IMPLEMENTATION}"""

try:
    primary_project = ensure_project_open(PROJECT_FILE_PATH)
    parent_object = find_object_by_path_robust(primary_project, "Application", "parent container")
    if not parent_object:
        raise ValueError("Application parent container not found.")

    new_dut = parent_object.create_dut(
        name="E_PackMLState",
        type=script_engine.DutType.Enumeration,
        baseType=None,
    )
    if not new_dut:
        raise RuntimeError("create_dut returned None.")
    if hasattr(new_dut, 'textual_declaration') and new_dut.textual_declaration:
        new_dut.textual_declaration.replace(PACKML_STATE_DECLARATION)

    new_pou = parent_object.create_pou(
        name="FB_PackMLStateMachine",
        type=script_engine.PouType.FunctionBlock,
        language=None,
    )
    if not new_pou:
        raise RuntimeError("create_pou returned None.")
    if hasattr(new_pou, 'textual_declaration') and new_pou.textual_declaration:
        new_pou.textual_declaration.replace(PACKML_FB_DECLARATION)
    if hasattr(new_pou, 'textual_implementation') and new_pou.textual_implementation:
        new_pou.textual_implementation.replace(PACKML_FB_IMPLEMENTATION)

    primary_project.save()
    try:
        primary_project.close()
    except Exception as close_err:
        print("WARN: Project close after save failed: %s" % close_err)

    print("DUT Created: E_PackMLState")
    print("POU Created: FB_PackMLStateMachine")
    print("Code Set For: Application/FB_PackMLStateMachine")
    print("SCRIPT_SUCCESS: PackML objects created successfully.")
    sys.exit(0)
except Exception as exc:
    print("Error creating PackML objects in project '%s': %s" % (PROJECT_FILE_PATH, exc))
    traceback.print_exc()
    print("SCRIPT_ERROR: %s" % exc)
    sys.exit(1)
'''
    rendered = "\n\n".join(
        [
            "# -*- coding: utf-8 -*-",
            load_script_template("ensure_project_open"),
            load_script_template("find_object_by_path"),
            template,
        ]
    )
    replacements = {
        "PROJECT_FILE_PATH": escape_python_string(str(project_file)),
        "PACKML_STATE_DECLARATION": escape_python_string(PACKML_STATE_DECLARATION),
        "PACKML_FB_DECLARATION": escape_python_string(PACKML_FB_DECLARATION),
        "PACKML_FB_IMPLEMENTATION": escape_python_string(PACKML_FB_IMPLEMENTATION),
    }
    for key, value in replacements.items():
        rendered = rendered.replace("{%s}" % key, value)
    return rendered


def is_admin() -> bool:
    if os.name != "nt":
        return True
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def report(name: str, result: OperationResult) -> bool:
    print("=== %s ===" % name)
    print("success=%s" % result.success)
    print(result.message)
    if result.raw_output:
        print("--- raw ---")
        print(result.raw_output)
    return result.success


if __name__ == "__main__":
    raise SystemExit(main())
