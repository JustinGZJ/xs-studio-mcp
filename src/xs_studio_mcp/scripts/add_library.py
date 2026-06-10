import sys
import scriptengine as script_engine
import traceback

PROJECT_FILE_PATH = """{PROJECT_FILE_PATH}"""
LIB_NAME = """{LIB_NAME}"""

try:
    print("DEBUG: add_library script: Lib='%s', Project='%s'" % (LIB_NAME, PROJECT_FILE_PATH))
    primary_project = ensure_project_open(PROJECT_FILE_PATH)
    if not LIB_NAME:
        raise ValueError("Library name empty.")

    lm = None
    try:
        lm = primary_project.library_manager
    except Exception as lm_err:
        print("WARN: Could not get library_manager: %s" % lm_err)

    if not lm:
        raise RuntimeError("Could not access library_manager on project.")

    # Try add_library (SP16 compatible)
    try:
        print("DEBUG: Calling library_manager.add_library('%s')" % LIB_NAME)
        lm.add_library(LIB_NAME)
        primary_project.save()
        print("Library Added: %s" % LIB_NAME)
        print("SCRIPT_SUCCESS: Library added successfully.")
        sys.exit(0)
    except Exception as add_err:
        print("ERROR: add_library failed: %s" % add_err)
        traceback.print_exc()
        raise
except Exception as exc:
    detailed_error = traceback.format_exc()
    error_message = "Error adding library '%s' in project '%s': %s\n%s" % (
        LIB_NAME, PROJECT_FILE_PATH, exc, detailed_error)
    print(error_message)
    print("SCRIPT_ERROR: %s" % exc)
    sys.exit(1)
