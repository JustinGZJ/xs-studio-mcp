import os
import sys
import traceback
import scriptengine as script_engine

PROJECT_FILE_PATH = """{PROJECT_FILE_PATH}"""
POU_NAME = """{POU_NAME}"""
POU_TYPE_STR = """{POU_TYPE_STR}"""
IMPL_LANGUAGE_STR = """{IMPL_LANGUAGE_STR}"""
PARENT_PATH_REL = """{PARENT_PATH}"""

pou_type_map = {
    "Program": script_engine.PouType.Program,
    "FunctionBlock": script_engine.PouType.FunctionBlock,
    "Function": script_engine.PouType.Function,
}

try:
    print(
        "DEBUG: create_pou script: Name='%s', Type='%s', Lang='%s', Parent='%s', Project='%s'"
        % (POU_NAME, POU_TYPE_STR, IMPL_LANGUAGE_STR, PARENT_PATH_REL, PROJECT_FILE_PATH)
    )
    primary_project = ensure_project_open(PROJECT_FILE_PATH)
    if not POU_NAME:
        raise ValueError("POU name empty.")
    if not PARENT_PATH_REL:
        raise ValueError("Parent path empty.")

    pou_type_enum = pou_type_map.get(POU_TYPE_STR)
    if not pou_type_enum:
        raise ValueError("Invalid POU type string: %s" % POU_TYPE_STR)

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
                print("DEBUG: Found parent object using path '%s'" % path)
                break
    else:
        parent_object = find_object_by_path_robust(primary_project, PARENT_PATH_REL, "parent container")

    if not parent_object:
        raise ValueError(
            "Parent object not found for path: %s. Run get_project_structure first."
            % PARENT_PATH_REL
        )
    if not hasattr(parent_object, 'create_pou'):
        raise TypeError(
            "Parent object '%s' does not support create_pou."
            % getattr(parent_object, 'get_name', lambda: PARENT_PATH_REL)()
        )

    new_pou = parent_object.create_pou(
        name=POU_NAME,
        type=pou_type_enum,
        language=None,
    )
    if not new_pou:
        raise RuntimeError("create_pou returned None.")

    created_name = getattr(new_pou, 'get_name', lambda: POU_NAME)()
    primary_project.save()
    try:
        primary_project.close()
    except Exception as close_err:
        print("WARN: Project close after save failed: %s" % close_err)
    print("POU Created: %s" % created_name)
    print("Type: %s" % POU_TYPE_STR)
    print("Language: %s (defaulted by XS Studio)" % IMPL_LANGUAGE_STR)
    print("Parent Path: %s" % PARENT_PATH_REL)
    print("SCRIPT_SUCCESS: POU created successfully.")
    sys.exit(0)
except Exception as exc:
    print(
        "Error creating POU '%s' in project '%s': %s"
        % (POU_NAME, PROJECT_FILE_PATH, exc)
    )
    traceback.print_exc()
    print("SCRIPT_ERROR: Error creating POU '%s': %s" % (POU_NAME, exc))
    sys.exit(1)
