from xs_studio_mcp.script_loader import render_script


def test_render_script_includes_utf8_header_and_helpers():
    rendered = render_script(
        "create_pou",
        {
            "PROJECT_FILE_PATH": "demo.project",
            "POU_NAME": "MAIN",
            "POU_TYPE_STR": "Program",
            "IMPL_LANGUAGE_STR": "ST",
            "PARENT_PATH": "Application",
        },
    )

    assert rendered.startswith("# -*- coding: utf-8 -*-")
    assert "def ensure_project_open(" in rendered
    assert "def find_object_by_path_robust(" in rendered
    assert "POU_NAME = \"\"\"MAIN\"\"\"" in rendered

