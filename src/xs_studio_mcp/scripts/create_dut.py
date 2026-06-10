import os
import sys
import traceback
import scriptengine as script_engine

PROJECT_FILE_PATH = """{PROJECT_FILE_PATH}"""
DUT_NAME = """{DUT_NAME}"""
DUT_TYPE_STR = """{DUT_TYPE_STR}"""
PARENT_PATH_REL = """{PARENT_PATH}"""
HAS_BASE_TYPE = {HAS_BASE_TYPE}
BASE_TYPE = """{BASE_TYPE}"""
HAS_DECLARATION_CONTENT = {HAS_DECLARATION_CONTENT}
DECLARATION_CONTENT = """{DECLARATION_CONTENT}"""

dut_type_map = {
    "Structure": script_engine.DutType.Structure,
    "Enumeration": script_engine.DutType.Enumeration,
    "Alias": script_engine.DutType.Alias,
    "Union": script_engine.DutType.Union,
    "EnumerationWithTextList": script_engine.DutType.EnumerationWithTextList,
}

try:
    primary_project = ensure_project_open(PROJECT_FILE_PATH)
    if not DUT_NAME:
        raise ValueError("DUT name empty.")
    if not PARENT_PATH_REL:
        raise ValueError("Parent path empty.")

    dut_type_enum = dut_type_map.get(DUT_TYPE_STR)
    if not dut_type_enum:
        raise ValueError("Invalid DUT type string: %s" % DUT_TYPE_STR)

    parent_object = None
    if PARENT_PATH_REL == "Application":
        project_name = os.path.splitext(os.path.basename(PROJECT_FILE_PATH))[0]
        potential_paths = [
            PARENT_PATH_REL,
            "%s.%s" % (project_name, PARENT_PATH_REL),
            "%s/%s" % (project_name, PARENT_PATH_REL),
            "PLCWinNT/Plc Logic/Application",
            "PLCWinNT.Plc Logic.Application",
            project_name,
        ]
        for path in potential_paths:
            parent_candidate = find_object_by_path_robust(primary_project, path, "parent container")
            if parent_candidate:
                parent_object = parent_candidate
                break
    else:
        parent_object = find_object_by_path_robust(primary_project, PARENT_PATH_REL, "parent container")

    if not parent_object:
        raise ValueError("Parent object not found for path: %s" % PARENT_PATH_REL)
    if not hasattr(parent_object, 'create_dut'):
        raise TypeError("Parent object does not support create_dut().")

    actual_base_type = BASE_TYPE if HAS_BASE_TYPE else None
    new_dut = parent_object.create_dut(
        name=DUT_NAME,
        type=dut_type_enum,
        baseType=actual_base_type,
    )
    if not new_dut:
        raise RuntimeError("create_dut returned None.")

    if HAS_DECLARATION_CONTENT and hasattr(new_dut, 'textual_declaration') and new_dut.textual_declaration:
        new_dut.textual_declaration.replace(DECLARATION_CONTENT)

    created_name = getattr(new_dut, 'get_name', lambda: DUT_NAME)()
    primary_project.save()
    try:
        primary_project.close()
    except Exception as close_err:
        print("WARN: Project close after save failed: %s" % close_err)
    print("DUT Created: %s" % created_name)
    print("Type: %s" % DUT_TYPE_STR)
    print("Parent Path: %s" % PARENT_PATH_REL)
    print("SCRIPT_SUCCESS: DUT created successfully.")
    sys.exit(0)
except Exception as exc:
    print(
        "Error creating DUT '%s' in project '%s': %s"
        % (DUT_NAME, PROJECT_FILE_PATH, exc)
    )
    traceback.print_exc()
    print("SCRIPT_ERROR: %s" % exc)
    sys.exit(1)
