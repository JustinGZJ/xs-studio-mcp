import sys
import scriptengine as script_engine
import traceback

PROJECT_FILE_PATH = """{PROJECT_FILE_PATH}"""

try:
    print("DEBUG: get_all_pou_code script: Project='%s'" % PROJECT_FILE_PATH)
    primary_project = ensure_project_open(PROJECT_FILE_PATH)

    print("--- ALL POU CODE START ---")
    
    def _walk_and_print(node, depth=0):
        """Walk project tree and print code for POU-like objects."""
        has_text = False
        try:
            if hasattr(node, 'textual_declaration') or hasattr(node, 'textual_implementation'):
                has_text = True
        except Exception:
            pass
        
        if has_text:
            name = getattr(node, 'get_name', lambda: '?')()
            print("=== POU: %s ===" % name)
            decl = None
            impl = None
            try:
                decl = node.textual_declaration
            except Exception:
                pass
            try:
                impl = node.textual_implementation
            except Exception:
                pass
            if decl:
                try:
                    print("--- DECLARATION ---")
                    print(decl.text)
                    print("--- END DECLARATION ---")
                except Exception as decl_err:
                    print("WARN: Could not read declaration for '%s': %s" % (name, decl_err))
            if impl:
                try:
                    print("--- IMPLEMENTATION ---")
                    print(impl.text)
                    print("--- END IMPLEMENTATION ---")
                except Exception as impl_err:
                    print("WARN: Could not read implementation for '%s': %s" % (name, impl_err))
        
        try:
            for child in node.get_children(False):
                _walk_and_print(child, depth + 1)
        except Exception:
            pass

    for child in primary_project.get_children(False):
        _walk_and_print(child)

    print("--- ALL POU CODE END ---")
    print("SCRIPT_SUCCESS: All POU code retrieved.")
    sys.exit(0)
except Exception as exc:
    detailed_error = traceback.format_exc()
    error_message = "Error getting all POU code in project '%s': %s\n%s" % (
        PROJECT_FILE_PATH, exc, detailed_error)
    print(error_message)
    print("SCRIPT_ERROR: %s" % exc)
    sys.exit(1)
