import os
import sys
import traceback
import scriptengine as script_engine

PROJECT_FILE_PATH = "D:/Projects/XS-MCP/test/MyPLC.project"
POU_NAME = "PLC_PRG"
POU_TYPE_STR = "Program"

pou_type_map = {
    "Program": script_engine.PouType.Program,
    "FunctionBlock": script_engine.PouType.FunctionBlock,
    "Function": script_engine.PouType.Function,
}

def find_object_by_path(project, path_str):
    try:
        return script_engine.projects.find_object_by_path(project, path_str)
    except Exception:
        parts = path_str.replace(".", "/").split("/")
        current = project
        for part in parts:
            found = None
            for child in current.get_children():
                if getattr(child, "get_name", lambda: "")() == part:
                    found = child
                    break
            if not found:
                return None
            current = found
        return current

try:
    print("DEBUG: create_pou: Name=%s, Type=%s" % (POU_NAME, POU_TYPE_STR))

    # Remove lock file before opening
    lock_file = PROJECT_FILE_PATH + ".~u"
    if os.path.exists(lock_file):
        try:
            os.remove(lock_file)
            print("DEBUG: Removed lock file: %s" % lock_file)
        except Exception as lerr:
            print("WARN: Could not remove lock file: %s" % lerr)

    _projs = script_engine.projects
    primary_project = None

    # Try to open the project
    try:
        # Try with update_flags if available
        try:
            flags = (script_engine.VersionUpdateFlags.NoUpdates
                     | script_engine.VersionUpdateFlags.SilentMode)
            primary_project = _projs.open(PROJECT_FILE_PATH, update_flags=flags)
        except Exception:
            primary_project = _projs.open(PROJECT_FILE_PATH)
    except Exception as open_err:
        raise RuntimeError("Cannot open project: %s (%s)" % (PROJECT_FILE_PATH, open_err))

    if not primary_project:
        raise RuntimeError("Cannot open project: %s (returned None)" % PROJECT_FILE_PATH)

    pou_type_enum = pou_type_map.get(POU_TYPE_STR)
    if not pou_type_enum:
        raise ValueError("Invalid POU type: %s" % POU_TYPE_STR)

    parent_object = None
    project_name = os.path.splitext(os.path.basename(PROJECT_FILE_PATH))[0]
    potential_paths = [
        "Application",
        project_name + ".Application",
        project_name + "/Application",
    ]
    for path in potential_paths:
        obj = find_object_by_path(primary_project, path)
        if obj:
            parent_object = obj
            print("DEBUG: Found parent at path %s" % path)
            break

    if not parent_object:
        raise ValueError("Parent Application not found in project.")

    new_pou = parent_object.create_pou(
        name=POU_NAME,
        type=pou_type_enum,
        language=None,
    )
    if not new_pou:
        raise RuntimeError("create_pou returned None.")

    created_name = new_pou.get_name()
    primary_project.save()
    print("POU Created: %s" % created_name)
    print("Type: %s" % POU_TYPE_STR)
    print("SCRIPT_SUCCESS: POU created successfully.")
    sys.exit(0)
except Exception as exc:
    print("Error creating POU: %s" % exc)
    traceback.print_exc()
    print("SCRIPT_ERROR: Error creating POU: %s" % exc)
    sys.exit(1)
