import os
import shutil
import sys
import time
import traceback
import scriptengine as script_engine

TEMPLATE_PROJECT_PATH = "D:/Program Files/XS Studio/CODESYS/Templates/Empty.project"
PROJECT_FILE_PATH = "D:/Projects/XS-MCP/test/MyPLC.project"

try:
    print("DEBUG: Copying template '%s' to '%s'" % (TEMPLATE_PROJECT_PATH, PROJECT_FILE_PATH))
    if not PROJECT_FILE_PATH:
        raise ValueError("Target project path is empty.")
    if not TEMPLATE_PROJECT_PATH:
        raise ValueError("Template project path is empty.")
    if not os.path.exists(TEMPLATE_PROJECT_PATH):
        raise IOError("Template project file not found: %s" % TEMPLATE_PROJECT_PATH)

    target_dir = os.path.dirname(PROJECT_FILE_PATH)
    if target_dir and not os.path.exists(target_dir):
        os.makedirs(target_dir)

    shutil.copy2(TEMPLATE_PROJECT_PATH, PROJECT_FILE_PATH)

    update_mode = (
        script_engine.VersionUpdateFlags.NoUpdates
        | script_engine.VersionUpdateFlags.SilentMode
    )
    project = script_engine.projects.open(PROJECT_FILE_PATH, update_flags=update_mode)
    if not project:
        raise RuntimeError("projects.open returned None after copying the template.")

    time.sleep(1.0)
    try:
        project.save()
    except Exception as save_err:
        print("WARN: Explicit save after project creation failed: %s" % save_err)

    print("Project Created from Template Copy at: %s" % PROJECT_FILE_PATH)
    print("SCRIPT_SUCCESS: Project copied from template and opened successfully.")
    sys.exit(0)
except Exception as exc:
    print(
        "Error creating project '%s' from template '%s': %s"
        % (PROJECT_FILE_PATH, TEMPLATE_PROJECT_PATH, exc)
    )
    traceback.print_exc()
    print("SCRIPT_ERROR: Error copying/opening template: %s" % exc)
    sys.exit(1)
