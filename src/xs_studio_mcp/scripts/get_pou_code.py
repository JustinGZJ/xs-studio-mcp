import sys
import traceback

PROJECT_FILE_PATH = """{PROJECT_FILE_PATH}"""
POU_FULL_PATH = """{POU_FULL_PATH}"""

try:
    primary_project = ensure_project_open(PROJECT_FILE_PATH)
    target_object = find_object_by_path_robust(primary_project, POU_FULL_PATH, "target object")
    if not target_object:
        raise ValueError("Target object not found: %s" % POU_FULL_PATH)

    declaration_code = ""
    implementation_code = ""

    if hasattr(target_object, 'textual_declaration') and target_object.textual_declaration:
        try:
            declaration_code = target_object.textual_declaration.text
        except Exception as decl_err:
            declaration_code = "/* ERROR reading declaration: %s */" % decl_err

    if hasattr(target_object, 'textual_implementation') and target_object.textual_implementation:
        try:
            implementation_code = target_object.textual_implementation.text
        except Exception as impl_err:
            implementation_code = "/* ERROR reading implementation: %s */" % impl_err

    print("### POU DECLARATION START ###")
    print(declaration_code)
    print("### POU DECLARATION END ###")
    print("### POU IMPLEMENTATION START ###")
    print(implementation_code)
    print("### POU IMPLEMENTATION END ###")
    print("SCRIPT_SUCCESS: Code retrieved.")
    sys.exit(0)
except Exception as exc:
    print(
        "Error getting code for object '%s' in project '%s': %s"
        % (POU_FULL_PATH, PROJECT_FILE_PATH, exc)
    )
    traceback.print_exc()
    print("SCRIPT_ERROR: %s" % exc)
    sys.exit(1)

