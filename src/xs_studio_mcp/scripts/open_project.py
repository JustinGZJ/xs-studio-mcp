import os
import sys
import traceback

PROJECT_FILE_PATH = """{PROJECT_FILE_PATH}"""

try:
    project = ensure_project_open(PROJECT_FILE_PATH)
    project_name = "Unknown"
    try:
        if project:
            project_name = project.get_name() or os.path.basename(PROJECT_FILE_PATH)
    except Exception:
        project_name = os.path.basename(PROJECT_FILE_PATH)

    print("Project Opened: %s" % project_name)
    print("SCRIPT_SUCCESS: Project opened successfully.")
    sys.exit(0)
except Exception as exc:
    print("Error opening project %s: %s" % (PROJECT_FILE_PATH, exc))
    traceback.print_exc()
    print("SCRIPT_ERROR: Error opening project %s: %s" % (PROJECT_FILE_PATH, exc))
    sys.exit(1)
