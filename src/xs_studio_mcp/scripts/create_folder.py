import sys
import scriptengine as script_engine
import os
import traceback

PROJECT_FILE_PATH = """{PROJECT_FILE_PATH}"""
FOLDER_NAME = """{FOLDER_NAME}"""
PARENT_PATH_REL = """{PARENT_PATH}"""

try:
    print("DEBUG: create_folder script: Name='%s', Parent='%s', Project='%s'" % (
        FOLDER_NAME, PARENT_PATH_REL, PROJECT_FILE_PATH))
    primary_project = ensure_project_open(PROJECT_FILE_PATH)
    if not FOLDER_NAME:
        raise ValueError("Folder name empty.")
    if not PARENT_PATH_REL:
        raise ValueError("Parent path empty.")

    parent_object = None
    if PARENT_PATH_REL == "Application":
        project_name = os.path.splitext(os.path.basename(PROJECT_FILE_PATH))[0]
        potential_paths = [
            PARENT_PATH_REL,
            "%s.%s" % (project_name, PARENT_PATH_REL),
            "%s/%s" % (project_name, PARENT_PATH_REL),
        ]
        for path in potential_paths:
            parent_candidate = find_object_by_path_robust(primary_project, path, "parent container")
            if parent_candidate:
                parent_object = parent_candidate
                print("DEBUG: Found parent using path '%s'" % path)
                break
        if not parent_object:
            try:
                if hasattr(primary_project, 'active_application'):
                    app = primary_project.active_application
                    if app:
                        parent_object = app
            except Exception:
                pass
    else:
        parent_object = find_object_by_path_robust(primary_project, PARENT_PATH_REL, "parent container")

    if not parent_object:
        raise ValueError("Parent object not found for path: %s" % PARENT_PATH_REL)

    # Strategy 1: parent.create_folder(name)
    new_folder = None
    if hasattr(parent_object, 'create_folder'):
        try:
            print("DEBUG: Trying parent.create_folder('%s')" % FOLDER_NAME)
            ret = parent_object.create_folder(FOLDER_NAME)
            # create_folder may return None (void in SP16). Check children.
            if ret is not None:
                new_folder = ret
            else:
                # Walk children to find the new folder
                try:
                    for child in parent_object.get_children(False):
                        if getattr(child, 'get_name', lambda: '')() == FOLDER_NAME:
                            new_folder = child
                            break
                except Exception:
                    pass
        except Exception as e:
            print("WARN: parent.create_folder('%s') raised: %s" % (FOLDER_NAME, e))

    # Strategy 2: project.create_folder(name) (for Application-level)
    if new_folder is None and hasattr(primary_project, 'create_folder'):
        try:
            print("DEBUG: Trying primary_project.create_folder('%s')" % FOLDER_NAME)
            ret = primary_project.create_folder(FOLDER_NAME)
            if ret is not None:
                new_folder = ret
            else:
                try:
                    for child in primary_project.get_children(False):
                        if getattr(child, 'get_name', lambda: '')() == FOLDER_NAME:
                            new_folder = child
                            break
                except Exception:
                    pass
        except Exception as e:
            print("WARN: primary_project.create_folder('%s') raised: %s" % (FOLDER_NAME, e))

    if new_folder is None:
        raise RuntimeError("Failed to create folder '%s' in parent '%s'." % (
            FOLDER_NAME, getattr(parent_object, 'get_name', lambda: '?')()))

    new_folder_name = getattr(new_folder, 'get_name', lambda: FOLDER_NAME)()
    print("DEBUG: Folder object created: %s" % new_folder_name)

    try:
        print("DEBUG: Saving Project...")
        primary_project.save()
        print("DEBUG: Project saved successfully after folder creation.")
    except Exception as save_err:
        print("ERROR: Failed to save Project after folder creation: %s" % save_err)
        detailed_error = traceback.format_exc()
        error_message = "Error saving Project after creating folder '%s': %s\n%s" % (
            new_folder_name, save_err, detailed_error)
        print(error_message)
        print("SCRIPT_ERROR: %s" % error_message)
        sys.exit(1)

    print("Folder Created: %s" % new_folder_name)
    print("Parent Path: %s" % PARENT_PATH_REL)
    print("SCRIPT_SUCCESS: Folder created successfully.")
    sys.exit(0)
except Exception as exc:
    detailed_error = traceback.format_exc()
    error_message = "Error creating folder '%s' in project '%s': %s\n%s" % (
        FOLDER_NAME, PROJECT_FILE_PATH, exc, detailed_error)
    print(error_message)
    print("SCRIPT_ERROR: %s" % error_message)
    sys.exit(1)
