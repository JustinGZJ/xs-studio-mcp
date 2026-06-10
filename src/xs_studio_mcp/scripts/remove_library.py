import sys
import scriptengine as script_engine
import traceback

PROJECT_FILE_PATH = """{PROJECT_FILE_PATH}"""
LIB_NAME = """{LIB_NAME}"""

try:
    print("DEBUG: remove_library script: Lib='%s', Project='%s'" % (LIB_NAME, PROJECT_FILE_PATH))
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

    print("DEBUG: Calling library_manager.remove_library('%s')" % LIB_NAME)
    lm.remove_library(LIB_NAME)
    primary_project.save()
    print("Library Removed: %s" % LIB_NAME)
    print("SCRIPT_SUCCESS: Library removed successfully.")
    sys.exit(0)
except Exception as exc:
    detailed_error = traceback.format_exc()
    error_message = "Error removing library '%s' in project '%s': %s\n%s" % (
        LIB_NAME, PROJECT_FILE_PATH, exc, detailed_error)
    print(error_message)
    print("SCRIPT_ERROR: %s" % exc)
    sys.exit(1)
