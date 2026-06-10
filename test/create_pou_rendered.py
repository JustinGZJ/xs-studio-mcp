import os
import sys
import traceback
import scriptengine as script_engine

PROJECT_FILE_PATH = "D:/Projects/XS-MCP/test/MyPLC.project"
POU_NAME = "PLC_PRG"
POU_TYPE_STR = "Program"
IMPL_LANGUAGE_STR = "ST"
PARENT_PATH_REL = "Application"

pou_type_map = {
    "Program": script_engine.PouType.Program,
    "FunctionBlock": script_engine.PouType.FunctionBlock,
    "Function": script_engine.PouType.Function,
}

try:
    print(
        "DEBUG: create_pou script: Name='%s', Type='%s', Lang='%s', Parent='%s', Project='%s'"
        % (POU_NAME, POU_TYPE_STR, IMPL_LANGUAGE_STR, PARENT_PATH_REL, PROJECT_FILE_PATH)
    )
    # --- ensure_project_open inline ---
    import glob as _gl, time as _ti
    _pp = PROJECT_FILE_PATH.replace('\', '/')
    _projs = script_engine.projects
    primary_project = None
    for _p in getattr(_projs, 'get_all_opened_projects', lambda: [])():
        try:
            if getattr(_p, 'get_project_path', lambda: '')().replace('\', '/') == _pp:
                primary_project = _p
                break
        except Exception:
            pass
    if not primary_project:
        _ul = []
        _uf = getattr(_projs, 'get_update_flags', lambda: 0)()
        try:
            primary_project = _projs.open(_pp, update_flags=_uf)
        except Exception:
            try:
                primary_project = _projs.open(_pp)
            except Exception as _e:
                raise RuntimeError("Cannot open project %s: %s" % (_pp, _e))
    if not PARENT_PATH_REL:
        raise ValueError("Parent path empty.")

    pou_type_enum = pou_type_map.get(POU_TYPE_STR)
    if not pou_type_enum:
        raise ValueError("Invalid POU type string: %s" % POU_TYPE_STR)

    parent_object = None
    if PARENT_PATH_REL == "Application":
        project_name = os.path.splitext(os.path.basename(PROJECT_FILE_PATH))[0]
        potential_paths = [
            PARENT_PATH_REL,
            "%s.%s" % (project_name, PARENT_PATH_REL),
            "%s/%s" % (project_name, PARENT_PATH_REL),
            "PLCWinNT/Plc Logic/Application",
            "PLCWinNT.Plc Logic.Application",
            project_name,
        ]
        for path in potential_paths:
            try:
                obj = _projs.find_object_by_path(primary_project, path)
                if obj:
                    parent_object = obj
                    print("DEBUG: Found parent object using path '%s'" % path)
                    break
            except Exception:
                pass
    else:
        try:
            parent_object = _projs.find_object_by_path(primary_project, PARENT_PATH_REL)
        except Exception:
            pass

    if not parent_object:
        raise ValueError(
            "Parent object not found for path: %s. Run get_project_structure first."
            % PARENT_PATH_REL
        )
    if not hasattr(parent_object, 'create_pou'):
        raise TypeError(
            "Parent object does not support create_pou."
        )

    new_pou = parent_object.create_pou(
        name=POU_NAME,
        type=pou_type_enum,
        language=None,
    )
    if not new_pou:
        raise RuntimeError("create_pou returned None.")

    created_name = getattr(new_pou, 'get_name', lambda: POU_NAME)()
    primary_project.save()
    try:
        primary_project.close()
    except Exception as close_err:
        print("WARN: Project close after save failed: %s" % close_err)
    print("POU Created: %s" % created_name)
    print("Type: %s" % POU_TYPE_STR)
    print("Language: %s (defaulted by XS Studio)" % IMPL_LANGUAGE_STR)
    print("Parent Path: %s" % PARENT_PATH_REL)
    print("SCRIPT_SUCCESS: POU created successfully.")
    sys.exit(0)
except Exception as exc:
    print(
        "Error creating POU '%s' in project '%s': %s"
        % (POU_NAME, PROJECT_FILE_PATH, exc)
    )
    traceback.print_exc()
    print("SCRIPT_ERROR: Error creating POU '%s': %s" % (POU_NAME, exc))
    sys.exit(1)
