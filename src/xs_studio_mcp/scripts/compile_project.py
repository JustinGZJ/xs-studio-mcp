import sys
import time
import traceback
import scriptengine as script_engine

PROJECT_FILE_PATH = """{PROJECT_FILE_PATH}"""


def _resolve_system():
    system_obj = globals().get("System")
    if system_obj is not None:
        return system_obj
    for attr_name in ("system", "System"):
        try:
            system_obj = getattr(script_engine, attr_name)
            if system_obj is not None:
                return system_obj
        except Exception:
            pass
    return None


SYSTEM = _resolve_system()


def _delay(milliseconds):
    if SYSTEM is not None and hasattr(SYSTEM, "delay"):
        try:
            SYSTEM.delay(milliseconds)
            return
        except Exception:
            pass
    time.sleep(float(milliseconds) / 1000.0)


def _get_message_objects(category):
    if SYSTEM is None or not hasattr(SYSTEM, "get_message_objects"):
        return []
    return SYSTEM.get_message_objects(category)


def _collect_messages_sp16():
    """SP16 compatible: use System.get_message_objects(None) with before/after."""
    before_messages = []
    try:
        before_messages = _get_message_objects(None)
    except Exception as before_err:
        print("WARN: Failed to read pre-build messages: %s" % before_err)

    target_app.build()
    _delay(1000)

    after_messages = []
    try:
        after_messages = _get_message_objects(None)
    except Exception as after_err:
        print("WARN: Failed to read post-build messages: %s" % after_err)

    new_messages = after_messages
    if len(after_messages) >= len(before_messages):
        new_messages = after_messages[len(before_messages):]

    return _categorize_messages(new_messages)


def _collect_messages_sp19plus():
    """SP19+ with structured message categories."""
    if SYSTEM is None or not hasattr(SYSTEM, 'get_message_categories'):
        return None  # Signal to fall back

    try:
        categories = SYSTEM.get_message_categories()
    except Exception as cat_err:
        print("WARN: get_message_categories() failed, falling back: %s" % cat_err)
        return None

    target_app.build()
    _delay(1000)

    errors = 0
    warnings = 0
    infos = 0
    lines = []

    for cat in categories:
        try:
            cat_name = str(cat)
            msgs = _get_message_objects(cat)
            for msg in msgs:
                try:
                    text = msg.text
                except Exception:
                    text = "<unreadable message>"
                sev = ""
                try:
                    sev = str(msg.severity)
                except Exception:
                    pass
                if "Error" in sev or "Fatal" in sev:
                    errors += 1
                elif "Warning" in sev:
                    warnings += 1
                else:
                    infos += 1
                lines.append("[%s] %s" % (sev, text))
        except Exception as cat_exc:
            print("WARN: Failed to process category %s: %s" % (cat, cat_exc))

    return errors, warnings, infos, lines


def _categorize_messages(message_objects):
    errors = 0
    warnings = 0
    infos = 0
    lines = []
    for message_object in message_objects:
        try:
            text = message_object.text
        except Exception:
            text = "<unreadable message>"
        try:
            sev_name = str(message_object.severity)
        except Exception:
            sev_name = ""
        if "FatalError" in sev_name or "Error" in sev_name:
            errors += 1
        elif "Warning" in sev_name:
            warnings += 1
        else:
            infos += 1
        lines.append("[%s] %s" % (sev_name, text))
    return errors, warnings, infos, lines


try:
    primary_project = ensure_project_open(PROJECT_FILE_PATH)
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
            target_app = None

    if not target_app:
        raise RuntimeError("No compilable application found in project.")

    # Try SP19+ structured approach first, fall back to SP16 approach.
    result = _collect_messages_sp19plus()
    if result is None:
        print("DEBUG: Using SP16-compatible message collection.")
        result = _collect_messages_sp16()

    error_count, warning_count, info_count, lines = result

    print("COMPILE_ERRORS: %d" % error_count)
    print("COMPILE_WARNINGS: %d" % warning_count)
    print("COMPILE_INFOS: %d" % info_count)
    print("--- BUILD MESSAGES START ---")
    print("\n".join(lines))
    print("--- BUILD MESSAGES END ---")
    print("SCRIPT_SUCCESS: Application compilation finished.")
    sys.exit(0)
except Exception as exc:
    print("Error compiling project %s: %s" % (PROJECT_FILE_PATH, exc))
    traceback.print_exc()
    print("SCRIPT_ERROR: %s" % exc)
    sys.exit(1)
