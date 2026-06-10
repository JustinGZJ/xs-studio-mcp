import traceback


def find_object_by_path_robust(start_node, full_path, target_type_name="object"):
    print("DEBUG: Finding %s by path: '%s'" % (target_type_name, full_path))
    path_with_slashes = full_path.replace('\\', '/').strip('/')
    normalized_path = path_with_slashes.replace('.', '/')
    path_parts = normalized_path.split('/')
    if not path_parts:
        print("ERROR: Path is empty.")
        return None

    project = start_node
    if not hasattr(start_node, 'active_application') and hasattr(start_node, 'project'):
        try:
            project = start_node.project
        except Exception as proj_ref_err:
            print("WARN: Could not get project reference from start node: %s" % proj_ref_err)

    app = None
    if hasattr(project, 'active_application'):
        try:
            app = project.active_application
        except Exception:
            app = None
        if not app:
            try:
                apps = project.find("Application", True)
                if apps:
                    app = apps[0]
            except Exception:
                app = None

    app_name_lower = ""
    if app:
        try:
            app_name_lower = (app.get_name() or "application").lower()
        except Exception:
            app_name_lower = "application"

    current_obj = start_node
    if hasattr(project, 'active_application'):
        if app and path_parts[0].lower() == app_name_lower:
            print("DEBUG: Path starts with application name '%s'." % path_parts[0])
            current_obj = app
            path_parts = path_parts[1:]
            if not path_parts:
                return current_obj
        else:
            current_obj = project
            print("DEBUG: Starting traversal from project root.")

    parent_name = getattr(current_obj, 'get_name', lambda: str(current_obj))()

    for index, part_name in enumerate(path_parts):
        is_last_part = index == len(path_parts) - 1
        found_in_parent = None
        print(
            "DEBUG: Searching for part [%d/%d]: '%s' under '%s'"
            % (index + 1, len(path_parts), part_name, parent_name)
        )
        try:
            children = current_obj.get_children(False)
            for child in children:
                child_name = getattr(child, 'get_name', lambda: None)()
                if child_name == part_name:
                    found_in_parent = child
                    break

            if not found_in_parent and is_last_part:
                recursive_matches = current_obj.find(part_name, True)
                if recursive_matches:
                    found_in_parent = recursive_matches[0]

            if found_in_parent:
                current_obj = found_in_parent
                parent_name = getattr(current_obj, 'get_name', lambda: part_name)()
            else:
                print("ERROR: Path part '%s' not found under '%s'." % (part_name, parent_name))
                return None
        except Exception as find_err:
            print(
                "ERROR: Exception while searching for '%s' under '%s': %s"
                % (part_name, parent_name, find_err)
            )
            traceback.print_exc()
            return None

    final_expected_name = full_path.replace('\\', '/').strip('/').split('/')[-1]
    found_final_name = getattr(current_obj, 'get_name', lambda: None)()
    if found_final_name == final_expected_name:
        return current_obj

    print(
        "ERROR: Traversal ended on '%s' but expected '%s'."
        % (found_final_name, final_expected_name)
    )
    return None

