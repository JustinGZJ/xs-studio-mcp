import sys
import traceback

PROJECT_FILE_PATH = """{PROJECT_FILE_PATH}"""
VARIABLE_PATH = """{VARIABLE_PATH}"""


def _get_online_application(project):
    """Create and return an online_application object for the active application."""
    target_app = None
    try:
        target_app = project.active_application
    except Exception:
        target_app = None

    if not target_app:
        try:
            for child in project.get_children(True):
                if hasattr(child, 'is_application') and child.is_application:
                    target_app = child
                    break
        except Exception:
            pass

    if not target_app:
        raise RuntimeError("No application found in project.")

    return online.create_online_application(target_app), target_app


try:
    primary_project = ensure_project_open(PROJECT_FILE_PATH)
    online_app, target_app = _get_online_application(primary_project)

    # Ensure we are connected (login if not already)
    try:
        state = online_app.application_state
        state_str = str(state)
        print("DEBUG: Current application state: %s" % state_str)
    except Exception as state_err:
        print("DEBUG: Could not read application state, attempting login: %s" % state_err)
        try:
            online_app.login(OnlineChangeOption.Try, False)
        except NameError:
            try:
                online_app.login(False)
            except TypeError:
                online_app.login()

    # Read variable value
    var_path = VARIABLE_PATH.strip()
    value = online_app.read_value(var_path)

    print("VARIABLE_PATH: %s" % var_path)
    print("--- VARIABLE VALUE START ---")
    print(str(value))
    print("--- VARIABLE VALUE END ---")
    print("SCRIPT_SUCCESS: Variable read successfully.")
    sys.exit(0)
except Exception as exc:
    print("Error reading variable '%s': %s" % (VARIABLE_PATH, exc))
    traceback.print_exc()
    print("SCRIPT_ERROR: %s" % exc)
    sys.exit(1)
