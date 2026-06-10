import sys
import scriptengine as script_engine
import os
import traceback

PROJECT_FILE_PATH = """{PROJECT_FILE_PATH}"""
GVL_NAME = """{GVL_NAME}"""
PARENT_PATH_REL = """{PARENT_PATH}"""

try:
    print("DEBUG: create_gvl script: Name='%s', Parent='%s', Project='%s'" % (
        GVL_NAME, PARENT_PATH_REL, PROJECT_FILE_PATH))
    primary_project = ensure_project_open(PROJECT_FILE_PATH)
    if not GVL_NAME:
        raise ValueError("GVL name empty.")
    if not PARENT_PATH_REL:
        raise ValueError("Parent path empty.")

    parent_object = find_object_by_path_robust(primary_project, PARENT_PATH_REL, "parent container")
    if not parent_object:
        raise ValueError("Parent object not found for path: %s" % PARENT_PATH_REL)

    if not hasattr(parent_object, 'create_gvl'):
        raise TypeError("Parent object '%s' does not support create_gvl." % (
            getattr(parent_object, 'get_name', lambda: PARENT_PATH_REL)()))

    new_gvl = parent_object.create_gvl(GVL_NAME)
    if not new_gvl:
        raise RuntimeError("create_gvl returned None.")

    created_name = getattr(new_gvl, 'get_name', lambda: GVL_NAME)()
    primary_project.save()
    print("GVL Created: %s" % created_name)
    print("Parent Path: %s" % PARENT_PATH_REL)
    print("SCRIPT_SUCCESS: GVL created successfully.")
    sys.exit(0)
except Exception as exc:
    detailed_error = traceback.format_exc()
    error_message = "Error creating GVL '%s' in project '%s': %s\n%s" % (
        GVL_NAME, PROJECT_FILE_PATH, exc, detailed_error)
    print(error_message)
    print("SCRIPT_ERROR: %s" % exc)
    sys.exit(1)
