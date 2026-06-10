import sys
import traceback

PROJECT_FILE_PATH = """{PROJECT_FILE_PATH}"""


def get_object_structure(obj, indent, max_depth):
    lines = []
    indent_str = "  " * indent
    if obj is None:
        lines.append("%s- ERROR: Null object received" % indent_str)
        return lines
    if indent > max_depth:
        lines.append("%s- Max recursion depth reached." % indent_str)
        return lines

    try:
        name = getattr(obj, 'get_name', lambda: "Unnamed")() or "Unnamed"
        object_type = type(obj).__name__
        lines.append("%s- %s (%s)" % (indent_str, name, object_type))
        if hasattr(obj, 'get_children'):
            try:
                children = obj.get_children(False)
            except Exception:
                children = []
            for child in children:
                lines.extend(get_object_structure(child, indent + 1, max_depth))
    except Exception as exc:
        lines.append("%s- Error processing node: %s" % (indent_str, exc))
        traceback.print_exc()
    return lines


try:
    primary_project = ensure_project_open(PROJECT_FILE_PATH)
    structure_output = "\n".join(get_object_structure(primary_project, 0, 15))
    print("--- PROJECT STRUCTURE START ---")
    print(structure_output)
    print("--- PROJECT STRUCTURE END ---")
    print("SCRIPT_SUCCESS: Project structure retrieved.")
    sys.exit(0)
except Exception as exc:
    print("Error getting structure for %s: %s" % (PROJECT_FILE_PATH, exc))
    traceback.print_exc()
    print("SCRIPT_ERROR: %s" % exc)
    sys.exit(1)

