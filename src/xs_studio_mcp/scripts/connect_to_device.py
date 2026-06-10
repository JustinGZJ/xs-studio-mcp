import sys
import traceback

PROJECT_FILE_PATH = """{PROJECT_FILE_PATH}"""
GATEWAY_ADDRESS = """{GATEWAY_ADDRESS}"""
DEVICE_NAME = """{DEVICE_NAME}"""


def _get_online_application(project, gateway_address, device_name):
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

    # Try to set gateway/address on the device if provided
    if gateway_address or device_name:
        try:
            device = None
            if hasattr(target_app, 'get_device'):
                device = target_app.get_device()
            elif hasattr(target_app, 'parent') and hasattr(target_app.parent, 'get_device'):
                device = target_app.parent.get_device()

            if device and hasattr(device, 'set_gateway_and_address'):
                gateway = gateway_address if gateway_address else ""
                dev_name = device_name if device_name else ""
                device.set_gateway_and_address(gateway, dev_name)
                print("DEBUG: Device gateway/address configured: gateway='%s', device='%s'" % (gateway, dev_name))
            elif device:
                print("DEBUG: Device found but set_gateway_and_address not available.")
        except Exception as gw_err:
            print("WARN: Could not configure device gateway/address: %s" % gw_err)

    online_app = online.create_online_application(target_app)
    return online_app, target_app


try:
    primary_project = ensure_project_open(PROJECT_FILE_PATH)
    online_app, target_app = _get_online_application(
        primary_project, GATEWAY_ADDRESS, DEVICE_NAME
    )

    # Attempt login (no download — just connect)
    try:
        online_app.login(OnlineChangeOption.Try, False)
    except NameError:
        # SP16 may not expose OnlineChangeOption; try direct login
        try:
            online_app.login(False)
        except TypeError:
            # Some versions: login() with no args
            online_app.login()

    try:
        System.delay(500)
    except Exception:
        pass

    # Report connection state
    state_str = "Unknown"
    try:
        state_str = str(online_app.application_state)
    except Exception:
        pass

    print("CONNECTION_STATE: %s" % state_str)
    print("GATEWAY: %s" % (GATEWAY_ADDRESS or "default"))
    print("DEVICE: %s" % (DEVICE_NAME or "default"))
    print("SCRIPT_SUCCESS: Connected to device successfully.")
    sys.exit(0)
except Exception as exc:
    print("Error connecting to device: %s" % exc)
    traceback.print_exc()
    print("SCRIPT_ERROR: %s" % exc)
    sys.exit(1)
