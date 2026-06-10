import sys
import traceback

PROJECT_FILE_PATH = """{PROJECT_FILE_PATH}"""
ACTION = """{ACTION}"""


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

    # Ensure we are connected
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

    # Read current state before action
    before_state = "Unknown"
    try:
        before_state = str(online_app.application_state)
    except Exception:
        pass
    print("STATE_BEFORE: %s" % before_state)

    action = ACTION.strip().lower()
    if action == "start":
        print("DEBUG: Starting application...")
        online_app.start()
    elif action == "stop":
        print("DEBUG: Stopping application...")
        online_app.stop()
    elif action == "reset":
        print("DEBUG: Resetting application...")
        try:
            online_app.stop()
            try:
                System.delay(500)
            except Exception:
                pass
            online_app.start()
        except Exception as reset_err:
            print("WARN: Reset via stop+start failed: %s" % reset_err)
            raise
    else:
        raise RuntimeError("Unknown action '%s'. Must be 'start', 'stop', or 'reset'." % action)

    try:
        System.delay(500)
    except Exception:
        pass

    # Read state after action
    after_state = "Unknown"
    try:
        after_state = str(online_app.application_state)
    except Exception:
        pass
    print("STATE_AFTER: %s" % after_state)
    print("ACTION: %s" % action)
    print("SCRIPT_SUCCESS: Application '%s' completed successfully." % action)
    sys.exit(0)
except Exception as exc:
    print("Error performing '%s' on application: %s" % (ACTION, exc))
    traceback.print_exc()
    print("SCRIPT_ERROR: %s" % exc)
    sys.exit(1)
