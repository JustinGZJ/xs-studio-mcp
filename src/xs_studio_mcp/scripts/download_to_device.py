import sys
import traceback

PROJECT_FILE_PATH = """{PROJECT_FILE_PATH}"""
DOWNLOAD_MODE = """{DOWNLOAD_MODE}"""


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


def _parse_download_mode(mode_str):
    """Parse download mode string to OnlineChangeOption."""
    mode = mode_str.strip().lower() if mode_str else "auto"
    if mode == "online_change":
        try:
            return OnlineChangeOption.OnlineChange
        except AttributeError:
            return None
    elif mode == "full":
        try:
            return OnlineChangeOption.FullDownload
        except AttributeError:
            return None
    # "auto" or default — use Try
    try:
        return OnlineChangeOption.Try
    except AttributeError:
        return None


try:
    primary_project = ensure_project_open(PROJECT_FILE_PATH)

    # Build (compile) the application first
    target_app = None
    try:
        target_app = primary_project.active_application
    except Exception:
        target_app = None

    if not target_app:
        try:
            for child in primary_project.get_children(True):
                if hasattr(child, 'is_application') and child.is_application and hasattr(child, 'build'):
                    target_app = child
                    break
        except Exception:
            pass

    if not target_app:
        raise RuntimeError("No compilable application found in project.")

    print("DEBUG: Building application before download...")
    target_app.build()
    try:
        System.delay(2000)
    except Exception:
        pass

    # Create online application and login with download
    online_app = online.create_online_application(target_app)
    change_option = _parse_download_mode(DOWNLOAD_MODE)

    if change_option is not None:
        print("DEBUG: Logging in with OnlineChangeOption and download=True...")
        online_app.login(change_option, True)
    else:
        # Fallback: login without OnlineChangeOption
        print("DEBUG: Logging in without OnlineChangeOption (fallback)...")
        try:
            online_app.login(True)
        except TypeError:
            online_app.login()

    try:
        System.delay(1000)
    except Exception:
        pass

    # Report download state
    state_str = "Unknown"
    try:
        state_str = str(online_app.application_state)
    except Exception:
        pass

    print("DOWNLOAD_MODE: %s" % (DOWNLOAD_MODE or "auto"))
    print("APPLICATION_STATE: %s" % state_str)
    print("SCRIPT_SUCCESS: Download to device completed successfully.")
    sys.exit(0)
except Exception as exc:
    print("Error downloading to device: %s" % exc)
    traceback.print_exc()
    print("SCRIPT_ERROR: %s" % exc)
    sys.exit(1)
