import sys
import traceback

PROJECT_FILE_PATH = """{PROJECT_FILE_PATH}"""

try:
    print("DEBUG: close_project script: Project='%s'" % PROJECT_FILE_PATH)
    closed = False
    try:
        primary_project = script_engine.projects.primary
        if primary_project:
            project_name = getattr(primary_project, 'get_name', lambda: '?')()
            project_path = getattr(primary_project, 'path', PROJECT_FILE_PATH)
            print("DEBUG: Closing primary project: %s" % project_path)
            primary_project.close()
            closed = True
            print("Project Closed: %s" % project_name)
    except Exception as close_err:
        print("WARN: Error closing primary project: %s" % close_err)
        traceback.print_exc()

    if not closed:
        print("DEBUG: No primary project was open (or close failed).")
        print("Project Close: no project was open.")

    print("SCRIPT_SUCCESS: Project close operation completed.")
    sys.exit(0)
except Exception as exc:
    print("Error in close_project for '%s': %s" % (PROJECT_FILE_PATH, exc))
    traceback.print_exc()
    print("SCRIPT_ERROR: %s" % exc)
    sys.exit(1)
