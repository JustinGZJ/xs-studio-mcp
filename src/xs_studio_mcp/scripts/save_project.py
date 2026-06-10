import os
import sys
import traceback

PROJECT_FILE_PATH = """{PROJECT_FILE_PATH}"""

try:
    primary_project = ensure_project_open(PROJECT_FILE_PATH)
    project_name = "Unknown"
    try:
        if primary_project:
            project_name = primary_project.get_name() or os.path.basename(PROJECT_FILE_PATH)
    except Exception:
        project_name = os.path.basename(PROJECT_FILE_PATH)

    print("DEBUG: Saving project: %s (%s)" % (project_name, PROJECT_FILE_PATH))
    primary_project.save()
    try:
        primary_project.close()
    except Exception as close_err:
        print("WARN: Project close after save failed: %s" % close_err)
    print("Project Saved: %s" % project_name)
    print("SCRIPT_SUCCESS: Project saved successfully.")
    sys.exit(0)
except Exception as exc:
    print("Error saving project %s: %s" % (PROJECT_FILE_PATH, exc))
    traceback.print_exc()
    print("SCRIPT_ERROR: Error saving project %s: %s" % (PROJECT_FILE_PATH, exc))
    sys.exit(1)
