import sys
import scriptengine as script_engine
import traceback

PROJECT_FILE_PATH = """{PROJECT_FILE_PATH}"""
SEARCH_PATTERN = """{SEARCH_PATTERN}"""
CASE_SENSITIVE = "{CASE_SENSITIVE}" == "1"

try:
    print("DEBUG: search_code script: Pattern='%s', CaseSensitive=%s, Project='%s'" % (
        SEARCH_PATTERN, CASE_SENSITIVE, PROJECT_FILE_PATH))
    primary_project = ensure_project_open(PROJECT_FILE_PATH)
    if not SEARCH_PATTERN:
        raise ValueError("Search pattern empty.")

    match_count = [0]

    def _walk_and_search(node, depth=0):
        has_text = False
        try:
            if hasattr(node, 'textual_declaration') or hasattr(node, 'textual_implementation'):
                has_text = True
        except Exception:
            pass
        
        if has_text:
            name = getattr(node, 'get_name', lambda: '?')()
            decl = None
            impl = None
            try:
                if hasattr(node, 'textual_declaration') and node.textual_declaration:
                    decl = node.textual_declaration.text or ""
            except Exception:
                pass
            try:
                if hasattr(node, 'textual_implementation') and node.textual_implementation:
                    impl = node.textual_implementation.text or ""
            except Exception:
                pass
            
            for attr_name, text in [("declaration", decl), ("implementation", impl)]:
                if not text:
                    continue
                pattern = SEARCH_PATTERN if CASE_SENSITIVE else SEARCH_PATTERN.lower()
                search_text = text if CASE_SENSITIVE else text.lower()
                idx = 0
                while True:
                    idx = search_text.find(pattern, idx)
                    if idx < 0:
                        break
                    # Find line number
                    line_num = text[:idx].count('\n') + 1
                    line_content = text.split('\n')[line_num - 1] if line_num <= text.count('\n') + 1 else ""
                    print("MATCH: %s [%s] line %d: %s" % (name, attr_name, line_num, line_content.strip()[:120]))
                    match_count[0] += 1
                    idx += 1
        
        try:
            for child in node.get_children(False):
                _walk_and_search(child, depth + 1)
        except Exception:
            pass

    print("--- SEARCH RESULTS START ---")
    for child in primary_project.get_children(False):
        _walk_and_search(child)
    print("--- SEARCH RESULTS END ---")
    print("Total matches: %d" % match_count[0])
    print("SCRIPT_SUCCESS: Search completed.")
    sys.exit(0)
except Exception as exc:
    detailed_error = traceback.format_exc()
    error_message = "Error searching code in project '%s': %s\n%s" % (
        PROJECT_FILE_PATH, exc, detailed_error)
    print(error_message)
    print("SCRIPT_ERROR: %s" % exc)
    sys.exit(1)
