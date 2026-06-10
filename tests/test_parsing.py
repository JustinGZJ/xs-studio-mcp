from xs_studio_mcp.parsing import (
    parse_compile_report,
    parse_pou_code_output,
    parse_pou_code_uri,
    parse_project_structure_output,
    parse_project_structure_uri,
)


def test_parse_project_structure_uri():
    uri = "codesys://project/examples/hello_xs/HelloXs.project/structure"
    assert parse_project_structure_uri(uri) == "examples/hello_xs/HelloXs.project"


def test_parse_pou_code_uri():
    uri = "codesys://project/examples/hello_xs/HelloXs.project/pou/Application/MAIN/code"
    assert parse_pou_code_uri(uri) == (
        "examples/hello_xs/HelloXs.project",
        "Application/MAIN",
    )


def test_parse_project_structure_output():
    output = "\n".join(
        [
            "noise",
            "--- PROJECT STRUCTURE START ---",
            "- Application (ScriptApplication)",
            "--- PROJECT STRUCTURE END ---",
        ]
    )
    assert parse_project_structure_output(output) == "- Application (ScriptApplication)"


def test_parse_pou_code_output():
    output = "\n".join(
        [
            "### POU DECLARATION START ###",
            "VAR",
            "END_VAR",
            "### POU DECLARATION END ###",
            "### POU IMPLEMENTATION START ###",
            "x := TRUE;",
            "### POU IMPLEMENTATION END ###",
        ]
    )
    parsed = parse_pou_code_output(output)

    assert parsed.declaration == "VAR\nEND_VAR"
    assert parsed.implementation == "x := TRUE;"


def test_parse_compile_report():
    output = "\n".join(
        [
            "COMPILE_ERRORS: 1",
            "COMPILE_WARNINGS: 2",
            "COMPILE_INFOS: 3",
            "--- BUILD MESSAGES START ---",
            "[Error] bad",
            "--- BUILD MESSAGES END ---",
        ]
    )
    report = parse_compile_report(output)

    assert report.error_count == 1
    assert report.warning_count == 2
    assert report.info_count == 3
    assert report.messages == "[Error] bad"

