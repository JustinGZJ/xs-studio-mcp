import sys
import traceback

PROJECT_FILE_PATH = """{PROJECT_FILE_PATH}"""
VARIABLE_PATH = """{VARIABLE_PATH}"""
VARIABLE_VALUE = """{VARIABLE_VALUE}"""
VALUE_TYPE = """{VALUE_TYPE}"""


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


def _coerce_value(raw_value, type_hint):
    """Attempt to coerce the string value to the appropriate type for writing."""
    if not type_hint or not type_hint.strip():
        return raw_value

    t = type_hint.strip().lower()
    if t in ("bool", "boolean"):
        if raw_value.strip().lower() in ("true", "1", "yes"):
            return True
        return False
    if t in ("int", "integer", "dint", "sint", "lint", "udint", "usint", "ulint"):
        return int(raw_value.strip())
    if t in ("real", "lreal", "float", "double"):
        return float(raw_value.strip())
    return raw_value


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

    # Prepare and write the variable value
    var_path = VARIABLE_PATH.strip()
    coerced_value = _coerce_value(VARIABLE_VALUE, VALUE_TYPE)
    print("DEBUG: Writing variable '%s' = %s (type hint: %s)" % (var_path, coerced_value, VALUE_TYPE))

    # Try the recommended write approach: set_prepared_value + force_prepared_values
    online_app.set_prepared_value(var_path, coerced_value)
    online_app.force_prepared_values()

    # Read back to verify
    try:
        readback = online_app.read_value(var_path)
        print("VERIFICATION_VALUE: %s" % str(readback))
    except Exception as verify_err:
        print("WARN: Could not read back variable for verification: %s" % verify_err)

    print("VARIABLE_PATH: %s" % var_path)
    print("VARIABLE_VALUE_WRITTEN: %s" % str(coerced_value))
    print("SCRIPT_SUCCESS: Variable written successfully.")
    sys.exit(0)
except Exception as exc:
    print("Error writing variable '%s': %s" % (VARIABLE_PATH, exc))
    traceback.print_exc()
    print("SCRIPT_ERROR: %s" % exc)
    sys.exit(1)
