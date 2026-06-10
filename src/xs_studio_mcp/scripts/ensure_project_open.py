import os
import time
import traceback
import scriptengine as script_engine

MAX_RETRIES = 3
RETRY_DELAY = 2.0


def clean_path(path_str):
    cleaned = os.path.normcase(os.path.abspath(path_str.strip('"\'')))
    print("DEBUG: Cleaned path: '%s'" % cleaned)
    return cleaned


def open_project(project_path, update_mode):
    attempts = []
    if 'projects' in globals():
        attempts.append(("projects.open(path, '', True)", lambda: projects.open(project_path, "", True)))
    else:
        print("DEBUG: Global projects API is not available; using script_engine.projects.")
    attempts.extend([
        (
            "script_engine.projects.open(path, '', True)",
            lambda: script_engine.projects.open(project_path, "", True),
        ),
        (
            "script_engine.projects.open(path, update_flags=...)",
            lambda: script_engine.projects.open(project_path, update_flags=update_mode),
        ),
    ])
    last_error = None
    for label, opener in attempts:
        try:
            print("DEBUG: Opening target project with %s" % label)
            opened_project = opener()
            if opened_project:
                return opened_project
            print("WARN: %s returned None for %s" % (label, project_path))
        except Exception as open_err:
            last_error = open_err
            print("ERROR: %s failed: %s" % (label, open_err))
            traceback.print_exc()
    if last_error:
        raise last_error
    return None


def ensure_project_open(target_project_path):
    print("DEBUG: Ensuring project is open: %s" % target_project_path)
    normalized_target_path = clean_path(target_project_path)

    for attempt in range(MAX_RETRIES):
        print(
            "DEBUG: Ensure project attempt %d/%d for %s"
            % (attempt + 1, MAX_RETRIES, normalized_target_path)
        )
        primary_project = None
        current_project_path = ""

        try:
            primary_project = script_engine.projects.primary
        except Exception as primary_err:
            print("WARN: Error getting primary project: %s. Assuming none." % primary_err)

        if primary_project:
            try:
                current_project_path = os.path.normcase(os.path.abspath(primary_project.path))
                print("DEBUG: Current primary project path: %s" % current_project_path)
                if current_project_path == normalized_target_path:
                    try:
                        _ = len(primary_project.get_children(False))
                        print("DEBUG: Target project is already primary and accessible.")
                        return primary_project
                    except Exception as access_err:
                        print(
                            "WARN: Primary project access check failed for '%s': %s."
                            % (current_project_path, access_err)
                        )
                        primary_project = None
                else:
                    print(
                        "DEBUG: Different primary project is open: %s" % current_project_path
                    )
                    primary_project = None
            except Exception as path_err:
                print(
                    "WARN: Could not read current primary project path: %s" % path_err
                )
                primary_project = None

        if primary_project is None:
            try:
                update_mode = (
                    script_engine.VersionUpdateFlags.NoUpdates
                    | script_engine.VersionUpdateFlags.SilentMode
                )
                opened_project = open_project(normalized_target_path, update_mode)
                if opened_project:
                    time.sleep(RETRY_DELAY)
                    _ = len(opened_project.get_children(False))
                    print("DEBUG: Project opened and confirmed accessible.")
                    return opened_project
                else:
                    print("WARN: projects.open returned None for %s" % normalized_target_path)
            except Exception as open_err:
                print(
                    "ERROR: Exception during projects.open attempt %d: %s"
                    % (attempt + 1, open_err)
                )
                traceback.print_exc()

        if attempt < MAX_RETRIES - 1:
            print("DEBUG: Waiting %0.1f seconds before retry..." % RETRY_DELAY)
            time.sleep(RETRY_DELAY)

    raise RuntimeError(
        "Failed to ensure project '%s' is open and accessible after %d attempts."
        % (target_project_path, MAX_RETRIES)
    )
