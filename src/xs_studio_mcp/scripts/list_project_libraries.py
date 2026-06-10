import sys
import scriptengine as script_engine
import traceback

PROJECT_FILE_PATH = """{PROJECT_FILE_PATH}"""

try:
    print("DEBUG: list_project_libraries script: Project='%s'" % PROJECT_FILE_PATH)
    primary_project = ensure_project_open(PROJECT_FILE_PATH)
    
    lm = None
    try:
        lm = primary_project.library_manager
    except Exception as lm_err:
        print("WARN: Could not get library_manager: %s" % lm_err)
    
    if not lm:
        raise RuntimeError("Could not access library_manager on project.")
    
    print("--- LIBRARIES START ---")
    try:
        # Try iteration (most compatible across SP versions)
        count = 0
        for lib in lm:
            name = getattr(lib, 'get_name', lambda: '?')()
            ver = getattr(lib, 'get_version', lambda: '')()
            print("LIB: %s (version: %s)" % (name, ver))
            count += 1
        print("Total libraries: %d" % count)
    except Exception as list_err:
        print("ERROR: Failed to iterate libraries: %s" % list_err)
        traceback.print_exc()
    print("--- LIBRARIES END ---")
    print("SCRIPT_SUCCESS: Libraries listed.")
    sys.exit(0)
except Exception as exc:
    detailed_error = traceback.format_exc()
    error_message = "Error listing libraries in project '%s': %s\n%s" % (
        PROJECT_FILE_PATH, exc, detailed_error)
    print(error_message)
    print("SCRIPT_ERROR: %s" % exc)
    sys.exit(1)
