import sys
import traceback

PROJECT_FILE_PATH = """{PROJECT_FILE_PATH}"""
POU_FULL_PATH = """{POU_FULL_PATH}"""
HAS_DECLARATION_CONTENT = {HAS_DECLARATION_CONTENT}
HAS_IMPLEMENTATION_CONTENT = {HAS_IMPLEMENTATION_CONTENT}
DECLARATION_CONTENT = """{DECLARATION_CONTENT}"""
IMPLEMENTATION_CONTENT = """{IMPLEMENTATION_CONTENT}"""

try:
    primary_project = ensure_project_open(PROJECT_FILE_PATH)
    if not POU_FULL_PATH:
        raise ValueError("POU full path is empty.")

    target_object = find_object_by_path_robust(primary_project, POU_FULL_PATH, "target object")
    if not target_object:
        raise ValueError("Target object not found using path: %s" % POU_FULL_PATH)

    declaration_updated = False
    implementation_updated = False

    if HAS_DECLARATION_CONTENT:
        if hasattr(target_object, 'textual_declaration') and target_object.textual_declaration:
            target_object.textual_declaration.replace(DECLARATION_CONTENT)
            declaration_updated = True
        else:
            print("WARN: Target object has no textual declaration.")

    if HAS_IMPLEMENTATION_CONTENT:
        if hasattr(target_object, 'textual_implementation') and target_object.textual_implementation:
            target_object.textual_implementation.replace(IMPLEMENTATION_CONTENT)
            implementation_updated = True
        else:
            print("WARN: Target object has no textual implementation.")

    if declaration_updated or implementation_updated:
        primary_project.save()
        try:
            primary_project.close()
        except Exception as close_err:
            print("WARN: Project close after save failed: %s" % close_err)

    print("Code Set For: %s" % POU_FULL_PATH)
    print("SCRIPT_SUCCESS: Declaration and/or implementation set successfully.")
    sys.exit(0)
except Exception as exc:
    print(
        "Error setting code for object '%s' in project '%s': %s"
        % (POU_FULL_PATH, PROJECT_FILE_PATH, exc)
    )
    traceback.print_exc()
    print("SCRIPT_ERROR: %s" % exc)
    sys.exit(1)
