import sys
import traceback

PROJECT_FILE_PATH = """{PROJECT_FILE_PATH}"""
PARENT_POU_FULL_PATH = """{PARENT_POU_FULL_PATH}"""
METHOD_NAME = """{METHOD_NAME}"""
RETURN_TYPE = """{RETURN_TYPE}"""

try:
    primary_project = ensure_project_open(PROJECT_FILE_PATH)
    if not PARENT_POU_FULL_PATH:
        raise ValueError("Parent POU path empty.")
    if not METHOD_NAME:
        raise ValueError("Method name empty.")

    parent_pou_object = find_object_by_path_robust(primary_project, PARENT_POU_FULL_PATH, "parent POU")
    if not parent_pou_object:
        raise ValueError("Parent POU object not found: %s" % PARENT_POU_FULL_PATH)
    if not hasattr(parent_pou_object, 'create_method'):
        raise TypeError("Parent object does not support create_method().")

    actual_return_type = RETURN_TYPE if RETURN_TYPE else None
    new_method_object = parent_pou_object.create_method(
        name=METHOD_NAME,
        return_type=actual_return_type,
        language=None,
    )
    if not new_method_object:
        raise RuntimeError("create_method returned None.")

    created_name = getattr(new_method_object, 'get_name', lambda: METHOD_NAME)()
    primary_project.save()
    try:
        primary_project.close()
    except Exception as close_err:
        print("WARN: Project close after save failed: %s" % close_err)
    print("Method Created: %s" % created_name)
    print("Parent POU: %s" % PARENT_POU_FULL_PATH)
    print("Return Type: %s" % (RETURN_TYPE if RETURN_TYPE else "(None)"))
    print("SCRIPT_SUCCESS: Method created successfully.")
    sys.exit(0)
except Exception as exc:
    print(
        "Error creating method '%s' under POU '%s' in project '%s': %s"
        % (METHOD_NAME, PARENT_POU_FULL_PATH, PROJECT_FILE_PATH, exc)
    )
    traceback.print_exc()
    print("SCRIPT_ERROR: %s" % exc)
    sys.exit(1)
