import sys
import traceback

PROJECT_FILE_PATH = """{PROJECT_FILE_PATH}"""
PARENT_POU_FULL_PATH = """{PARENT_POU_FULL_PATH}"""
PROPERTY_NAME = """{PROPERTY_NAME}"""
PROPERTY_TYPE = """{PROPERTY_TYPE}"""

try:
    primary_project = ensure_project_open(PROJECT_FILE_PATH)
    if not PARENT_POU_FULL_PATH:
        raise ValueError("Parent POU path empty.")
    if not PROPERTY_NAME:
        raise ValueError("Property name empty.")
    if not PROPERTY_TYPE:
        raise ValueError("Property type empty.")

    parent_pou_object = find_object_by_path_robust(primary_project, PARENT_POU_FULL_PATH, "parent POU")
    if not parent_pou_object:
        raise ValueError("Parent POU object not found: %s" % PARENT_POU_FULL_PATH)
    if not hasattr(parent_pou_object, 'create_property'):
        raise TypeError("Parent object does not support create_property().")

    new_property_object = parent_pou_object.create_property(
        name=PROPERTY_NAME,
        return_type=PROPERTY_TYPE,
        language=None,
    )
    if not new_property_object:
        raise RuntimeError("create_property returned None.")

    created_name = getattr(new_property_object, 'get_name', lambda: PROPERTY_NAME)()
    primary_project.save()
    try:
        primary_project.close()
    except Exception as close_err:
        print("WARN: Project close after save failed: %s" % close_err)
    print("Property Created: %s" % created_name)
    print("Parent POU: %s" % PARENT_POU_FULL_PATH)
    print("Type: %s" % PROPERTY_TYPE)
    print("SCRIPT_SUCCESS: Property created successfully.")
    sys.exit(0)
except Exception as exc:
    print(
        "Error creating property '%s' under POU '%s' in project '%s': %s"
        % (PROPERTY_NAME, PARENT_POU_FULL_PATH, PROJECT_FILE_PATH, exc)
    )
    traceback.print_exc()
    print("SCRIPT_ERROR: %s" % exc)
    sys.exit(1)
