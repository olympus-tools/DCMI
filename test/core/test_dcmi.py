r"""
________________________________________________________________________
|                                                                      |
|               $$$$$$$\   $$$$$$\  $$\      $$\ $$$$$$\               |
|               $$  __$$\ $$  __$$\ $$$\    $$$ |\_$$  _|              |
|               $$ |  $$ |$$ /  \__|$$$$\  $$$$ |  $$ |                |
|               $$ |  $$ |$$ |      $$\$$\$$ $$ |  $$ |                |
|               $$ |  $$ |$$ |      $$ \$$$  $$ |  $$ |                |
|               $$ |  $$ |$$ |  $$\ $$ |\$  /$$ |  $$ |                |
|               $$$$$$$  |\$$$$$$  |$$ | \_/ $$ |$$$$$$\               |
|               \_______/  \______/ \__|     \__|\______|              |
|                                                                      |
|                     DCMI (*.dcm file interface) (c)                  |
|______________________________________________________________________|

Copyright 2026 olympus-tools contributors. Third-party licenses are
listed in THIRD_PARTY_LICENSES.txt, shipped with every release archive.

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License:

    https://github.com/olympus-tools/DCMI/blob/master/LICENSE
"""

from pathlib import Path
from types import SimpleNamespace

import pytest

from dcmi.core.dcmi import DCMI

META_DATA = {"version": "1.0.0", "username": "tester"}


def _read(tmp_path: Path, content: str) -> DCMI:
    """Write content to a DCM file and read it.

    Args:
        tmp_path (Path): Temporary directory.
        content (str): Content of the DCM file.

    Returns:
        DCMI: Object with the parsed parameters.
    """
    file_path = tmp_path / "input.dcm"
    file_path.write_text(content, encoding="utf-8")
    return DCMI(file_path=file_path)


# TEST: _load
@pytest.mark.parametrize(
    "content, expected",
    [
        (
            'FESTWERT a\n LANGNAME "text"\n EINHEIT_W "m"\n WERT 1.5\nEND\n',
            {
                "dcm_keyword": "FESTWERT",
                "description": "text",
                "unit": "m",
                "value": 1.5,
            },
        ),
        (
            'TEXTSTRING a\n TEXT "on state"\nEND\n',
            {"dcm_keyword": "TEXTSTRING", "description": None, "value": "on state"},
        ),
        (
            "FESTWERTEBLOCK a 3\n WERT 1 2\n WERT 3\nEND\n",
            {
                "dcm_keyword": "FESTWERTEBLOCK",
                "description": None,
                "unit": None,
                "value": [1.0, 2.0, 3.0],
            },
        ),
        (
            "FESTWERTEBLOCK a 3 @ 2\n WERT 1 2 3\n WERT 4 5 6\nEND\n",
            {
                "dcm_keyword": "FESTWERTEBLOCK",
                "description": None,
                "unit": None,
                "value": [[1.0, 4.0], [2.0, 5.0], [3.0, 6.0]],
            },
        ),
        (
            'STUETZSTELLENVERTEILUNG a 2\n EINHEIT_X "s"\n ST/X 1 1.5D+01\nEND\n',
            {
                "dcm_keyword": "STUETZSTELLENVERTEILUNG",
                "description": None,
                "unit": "s",
                "value": [1.0, 15.0],
            },
        ),
        (
            "GRUPPENKENNLINIE a 2\n* SSTX ax\n ST/X 1 2\n WERT 3 4\nEND\n",
            {
                "dcm_keyword": "GRUPPENKENNLINIE",
                "description": None,
                "unit": None,
                "name_breakpoints_1": "ax",
                "value": [3.0, 4.0],
            },
        ),
        (
            "GRUPPENKENNFELD a 3 2\n*SSTX ax\n*SSTY ay\n ST/X 1 2 3\n"
            " ST/Y 10\n WERT 1 2 3\n ST/Y 20\n WERT 4 5 6\nEND\n",
            {
                "dcm_keyword": "GRUPPENKENNFELD",
                "description": None,
                "unit": None,
                "name_breakpoints_1": "ax",
                "name_breakpoints_2": "ay",
                "value": [[1.0, 4.0], [2.0, 5.0], [3.0, 6.0]],
            },
        ),
    ],
)
def test_load_single_parameter(tmp_path: Path, content: str, expected: dict):
    """Each keyword is parsed into the documented dictionary.

    Args:
        tmp_path (Path): Temporary directory.
        content (str): Content of the DCM file.
        expected (dict): Expected entry of the parameter `a`.
    """
    assert _read(tmp_path, content).parameter == {"a": expected}


@pytest.mark.parametrize("keyword", ["KENNLINIE", "FESTKENNLINIE"])
def test_load_curve_adds_static_axis(tmp_path: Path, keyword: str):
    """Curves with their own axis add the axis as a separate parameter.

    Args:
        tmp_path (Path): Temporary directory.
        keyword (str): DCM keyword of the curve.
    """
    parameter = _read(
        tmp_path,
        f'{keyword} a 2\n EINHEIT_X "s"\n EINHEIT_W "m"\n ST/X 1 2\n WERT 3 4\nEND\n',
    ).parameter

    assert parameter["a"]["value"] == [3.0, 4.0]
    assert parameter["a"]["unit"] == "m"
    axis = parameter[parameter["a"]["name_breakpoints_1"]]
    assert axis["value"] == [1.0, 2.0]
    assert axis["unit"] == "s"


@pytest.mark.parametrize("keyword", ["KENNFELD", "FESTKENNFELD"])
def test_load_map_adds_static_axes(tmp_path: Path, keyword: str):
    """Maps with their own axes add both axes and use the order `value[x][y]`.

    Args:
        tmp_path (Path): Temporary directory.
        keyword (str): DCM keyword of the map.
    """
    parameter = _read(
        tmp_path,
        f"{keyword} a 3 2\n ST/X 1 2 3\n"
        " ST/Y 10\n WERT 1 2 3\n ST/Y 20\n WERT 4 5 6\nEND\n",
    ).parameter

    assert parameter["a"]["value"] == [[1.0, 4.0], [2.0, 5.0], [3.0, 6.0]]
    assert parameter["a_static_breakpoints_1"]["value"] == [1.0, 2.0, 3.0]
    assert parameter["a_static_breakpoints_2"]["value"] == [10.0, 20.0]


@pytest.mark.parametrize(
    "content",
    [
        "* FESTWERT list\nFESTWERT a\n WERT 1\nEND\n",
        'FUNKTIONEN\n FKT f "" "all KENNFELD data"\nEND\nFESTWERT a\n WERT 1\nEND\n',
        "FESTWERT a\n* WERT 5\n* FESTWERT old\n WERT 1\nEND\n",
        " FESTWERT a\n WERT 1\n END\n",
    ],
    ids=["comment", "other_section", "comment_in_parameter", "indented"],
)
def test_load_ignores_keywords_outside_of_parameters(tmp_path: Path, content: str):
    """Keywords in comments and other sections do not create or change parameters.

    Args:
        tmp_path (Path): Temporary directory.
        content (str): Content of the DCM file.
    """
    parameter = _read(tmp_path, content).parameter

    assert list(parameter) == ["a"]
    assert parameter["a"]["value"] == 1.0


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "cp1252"])
def test_load_supports_encoding(tmp_path: Path, encoding: str):
    """Files are read independent of the encodings used by common tools.

    Args:
        tmp_path (Path): Temporary directory.
        encoding (str): Encoding of the DCM file.
    """
    file_path = tmp_path / "input.dcm"
    file_path.write_text(
        'FESTWERT a\n LANGNAME "Kühler"\n EINHEIT_W "°C"\n WERT 1\nEND\n',
        encoding=encoding,
    )

    parameter = DCMI(file_path=file_path).parameter

    assert parameter["a"]["description"] == "Kühler"
    assert parameter["a"]["unit"] == "°C"


def test_load_text_without_space(tmp_path: Path):
    """Texts are read even if there is no space after the keyword.

    Args:
        tmp_path (Path): Temporary directory.
    """
    parameter = _read(
        tmp_path, 'FESTWERT a\n LANGNAME"text"\n EINHEIT_W"m"\n WERT 1\nEND\n'
    ).parameter

    assert parameter["a"]["description"] == "text"
    assert parameter["a"]["unit"] == "m"


def test_load_missing_file(tmp_path: Path):
    """A missing file raises an error.

    Args:
        tmp_path (Path): Temporary directory.
    """
    with pytest.raises(FileNotFoundError, match="missing.dcm"):
        DCMI(file_path=tmp_path / "missing.dcm")


@pytest.mark.parametrize(
    "content, message",
    [
        ("FESTWERT \n WERT 1\nEND\n", "'FESTWERT'.*name is missing"),
        ("FESTWERT b\nEND\n", "'FESTWERT b'.*value is missing"),
        ("TEXTSTRING b\nEND\n", "'TEXTSTRING b'.*value is missing"),
        ("FESTWERTEBLOCK b 3 @ 2\n WERT 1 2\nEND\n", "b 3 @ 2'.*Expected 6.*found 2"),
        ("FESTWERTEBLOCK b\n WERT 1\nEND\n", "size is missing"),
        ("KENNLINIE b 2\n ST/X 1\n WERT 1 2\nEND\n", "2 x-axis.*found 1"),
        ("KENNFELD b 1 2\n ST/X 1\n ST/Y 1\n WERT 1 2\nEND\n", "2 y-axis.*found 1"),
        (
            "KENNFELD b 1 2\n ST/X 1\n ST/Y 1 2\n WERT 1\nEND\n",
            "Expected 2 values.*found 1",
        ),
    ],
    ids=["name", "scalar", "text", "block", "size", "x_axis", "y_axis", "map"],
)
def test_load_invalid_parameter(tmp_path: Path, content: str, message: str):
    """An invalid parameter raises an error that names it.

    Args:
        tmp_path (Path): Temporary directory.
        content (str): Invalid parameter.
        message (str): Expected pattern of the error message.
    """
    with pytest.raises(ValueError, match=message):
        _read(tmp_path, f"FESTWERT a\n WERT 1\nEND\n{content}")


def test_load_axis_name_with_module(tmp_path: Path):
    """The module that ASCET appends to axis names is removed.

    Args:
        tmp_path (Path): Temporary directory.
    """
    parameter = _read(
        tmp_path,
        "GRUPPENKENNLINIE a 1\n*SSTX ax\\module\n ST/X 1\n WERT 2\nEND\n"
        "GRUPPENKENNLINIE b 1\n*SSTX unknown\\module\n ST/X 1\n WERT 2\nEND\n"
        "STUETZSTELLENVERTEILUNG ax 1\n ST/X 1\nEND\n",
    ).parameter

    assert parameter["a"]["name_breakpoints_1"] == "ax"
    assert parameter["b"]["name_breakpoints_1"] == "unknown\\module"


def test_load_scalar_ignores_size(tmp_path: Path):
    """Scalars written by older DCMI versions have `None` as size.

    Args:
        tmp_path (Path): Temporary directory.
    """
    parameter = _read(tmp_path, "FESTWERT a None\n WERT 1\nEND\n").parameter

    assert parameter["a"]["value"] == 1.0


def test_load_matrix_size_without_spaces(tmp_path: Path):
    """The size of a matrix does not need spaces around the separator.

    Args:
        tmp_path (Path): Temporary directory.
    """
    parameter = _read(
        tmp_path, "FESTWERTEBLOCK a 2@2\n WERT 1 2\n WERT 3 4\nEND\n"
    ).parameter

    assert parameter["a"]["value"] == [[1.0, 3.0], [2.0, 4.0]]


def test_load_group_map_without_breakpoints(tmp_path: Path):
    """Format 1.x may omit the breakpoints of group maps.

    Args:
        tmp_path (Path): Temporary directory.
    """
    parameter = _read(
        tmp_path,
        "GRUPPENKENNFELD a 2 2\n*SSTX ax\n*SSTY ay\n WERT 1 2\n WERT 3 4\nEND\n",
    ).parameter

    assert parameter["a"]["value"] == [[1.0, 3.0], [2.0, 4.0]]


# TEST: __init__
def test_init_without_file():
    """Without a file, the object starts without parameters."""
    assert DCMI().parameter == {}
    assert DCMI(file_path=None).parameter == {}


# TEST: write
def _write_and_read(tmp_path: Path, content: str) -> tuple[DCMI, DCMI, str]:
    """Read content, write it with DCMI, and read the result again.

    Args:
        tmp_path (Path): Temporary directory.
        content (str): Content of the DCM file.

    Returns:
        tuple[DCMI, DCMI, str]: Original object, object read from the written file,
            and the written text.
    """
    dcm = _read(tmp_path, content)
    output_path = tmp_path / "output.dcm"
    dcm.write(output_path=output_path, meta_data=META_DATA)
    return dcm, DCMI(file_path=output_path), output_path.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "content",
    [
        'FESTWERT a\n LANGNAME "text"\n EINHEIT_W "m"\n WERT 1.5\nEND\n',
        'TEXTSTRING a\n LANGNAME "text"\n TEXT "on state"\nEND\n',
        'FESTWERTEBLOCK a 8\n LANGNAME "text"\n EINHEIT_W "m"\n'
        " WERT 1 2 3 4 5 6\n WERT 7 8\nEND\n",
        'KENNLINIE a 2\n LANGNAME "text"\n EINHEIT_X "s"\n EINHEIT_W "m"\n'
        " ST/X 1 2\n WERT 3 4\nEND\n",
        'STUETZSTELLENVERTEILUNG ax 2\n LANGNAME "text"\n EINHEIT_X "s"\n'
        " ST/X 1 2\nEND\n"
        'GRUPPENKENNLINIE a 2\n LANGNAME "text"\n EINHEIT_X "s"\n EINHEIT_W "m"\n'
        "* SSTX ax\n ST/X 1 2\n WERT 3 4\nEND\n",
        'FESTWERTEBLOCK a 3 @ 2\n LANGNAME "text"\n EINHEIT_W "m"\n'
        " WERT 1 2 3\n WERT 4 5 6\nEND\n",
        'KENNFELD a 3 2\n LANGNAME "text"\n EINHEIT_X "s"\n EINHEIT_Y "K"\n'
        ' EINHEIT_W "m"\n ST/X 1 2 3\n'
        " ST/Y 10\n WERT 1 2 3\n ST/Y 20\n WERT 4 5 6\nEND\n",
        'STUETZSTELLENVERTEILUNG ax 3\n LANGNAME "x"\n EINHEIT_X "s"\n'
        " ST/X 1 2 3\nEND\n"
        'STUETZSTELLENVERTEILUNG ay 2\n LANGNAME "y"\n EINHEIT_X "K"\n'
        " ST/X 10 20\nEND\n"
        'GRUPPENKENNFELD a 3 2\n LANGNAME "text"\n EINHEIT_X "s"\n EINHEIT_Y "K"\n'
        ' EINHEIT_W "m"\n* SSTX ax\n* SSTY ay\n ST/X 1 2 3\n'
        " ST/Y 10\n WERT 1 2 3\n ST/Y 20\n WERT 4 5 6\nEND\n",
        'FESTWERT a\n LANGNAME "text"\n EINHEIT_W "m"\n TEXT "on state"\nEND\n',
        'FESTWERTEBLOCK a 3\n LANGNAME "text"\n EINHEIT_W "m"\n'
        ' TEXT "on state" "2"\n WERT 3\nEND\n',
        'STUETZSTELLENVERTEILUNG a 2\n LANGNAME "text"\n EINHEIT_X "s"\n'
        ' ST_TX/X "on state" "off"\nEND\n',
    ],
    ids=[
        "scalar",
        "text",
        "block",
        "curve",
        "group_curve",
        "block_2d",
        "map",
        "group_map",
        "scalar_text",
        "block_text",
        "axis_text",
    ],
)
def test_write_round_trip(tmp_path: Path, content: str):
    """Parameters that were read can be written without changes.

    Args:
        tmp_path (Path): Temporary directory.
        content (str): Content of the DCM file.
    """
    original, written, _ = _write_and_read(tmp_path, content)

    assert original.parameter
    assert written.parameter == original.parameter


def test_write_supports_attributes(tmp_path: Path):
    """Parameters can also be objects with attributes instead of dictionaries.

    Args:
        tmp_path (Path): Temporary directory.
    """
    dcm = DCMI()
    dcm.parameter["a"] = SimpleNamespace(
        dcm_keyword="FESTWERT", description="text", unit="m", value=1.5
    )
    dcm.write(output_path=tmp_path / "output.dcm", meta_data=META_DATA)

    written = DCMI(file_path=tmp_path / "output.dcm").parameter
    assert written["a"]["value"] == 1.5


@pytest.mark.parametrize(
    "parameter, message",
    [
        ({"value": 1.0}, "'a' has no supported DCM keyword"),
        (
            {
                "dcm_keyword": "GRUPPENKENNLINIE",
                "value": [1.0],
                "name_breakpoints_1": "ax",
            },
            "axis 'ax' of parameter 'a' is missing",
        ),
        (
            {
                "dcm_keyword": "GRUPPENKENNFELD",
                "value": [[1.0], [2.0]],
                "name_breakpoints_1": "b",
                "name_breakpoints_2": "b",
            },
            "values of parameter 'a' do not match its axes",
        ),
        (
            {
                "dcm_keyword": "GRUPPENKENNLINIE",
                "value": [1.0, 2.0],
                "name_breakpoints_1": "b",
            },
            "values of parameter 'a' do not match its axis",
        ),
        ({"dcm_keyword": "FESTWERT", "value": float("nan")}, "nan cannot be written"),
        ({"dcm_keyword": "FESTWERT", "value": 'x"y'}, "contains quotes"),
        ({"dcm_keyword": "FESTWERT", "value": "x\n"}, "contains quotes or line"),
    ],
    ids=["keyword", "axis", "map_size", "curve_size", "nan", "quotes", "line_break"],
)
def test_write_invalid_parameter_keeps_existing_file(
    tmp_path: Path, parameter: dict, message: str
):
    """An invalid parameter raises an error and an existing file stays unchanged.

    Args:
        tmp_path (Path): Temporary directory.
        parameter (dict): Invalid parameter.
        message (str): Expected part of the error message.
    """
    output_path = tmp_path / "output.dcm"
    output_path.write_text("existing", encoding="utf-8")
    dcm = DCMI()
    dcm.parameter["a"] = parameter
    dcm.parameter["b"] = {"dcm_keyword": "STUETZSTELLENVERTEILUNG", "value": [1.0]}

    with pytest.raises(ValueError, match=message):
        dcm.write(output_path=output_path, meta_data=META_DATA)

    assert output_path.read_text(encoding="utf-8") == "existing"


def test_write_missing_directory(tmp_path: Path):
    """An output path that cannot be written raises an error.

    Args:
        tmp_path (Path): Temporary directory.
    """
    with pytest.raises(FileNotFoundError):
        DCMI().write(
            output_path=tmp_path / "missing" / "output.dcm", meta_data=META_DATA
        )


def test_write_map_format(tmp_path: Path):
    """Maps are written with the x-size first and one block per y-breakpoint.

    Args:
        tmp_path (Path): Temporary directory.
    """
    _, _, text = _write_and_read(
        tmp_path,
        "KENNFELD a 3 2\n ST/X 1 2 3\n"
        " ST/Y 10\n WERT 1 2 3\n ST/Y 20\n WERT 4 5 6\nEND\n",
    )

    lines = [line.strip() for line in text.splitlines()]
    assert "KENNFELD a 3 2" in lines
    start = lines.index("ST/X 1 2 3")
    assert lines[start + 1 : start + 5] == [
        "ST/Y 10",
        "WERT 1 2 3",
        "ST/Y 20",
        "WERT 4 5 6",
    ]


def test_write_missing_texts_as_empty(tmp_path: Path):
    """Missing descriptions and units are written as empty mandatory lines.

    Args:
        tmp_path (Path): Temporary directory.
    """
    _, written, text = _write_and_read(tmp_path, "FESTWERT a\n WERT 1\nEND\n")

    assert 'FESTWERT a\n\tLANGNAME ""\n\tEINHEIT_W ""\n\tWERT 1\nEND\n' in text
    assert written.parameter["a"]["description"] == ""
    assert written.parameter["a"]["unit"] == ""


def test_write_skips_only_static_axes(tmp_path: Path):
    """Static axes are not written separately, other parameters always are.

    Args:
        tmp_path (Path): Temporary directory.
    """
    _, _, text = _write_and_read(
        tmp_path,
        "KENNLINIE a 1\n ST/X 1\n WERT 2\nEND\n"
        "FESTWERT b_static_breakpoints_1\n WERT 1\nEND\n",
    )

    assert "STUETZSTELLENVERTEILUNG" not in text
    assert "FESTWERT b_static_breakpoints_1" in text


def test_write_format_2(tmp_path: Path):
    """The file declares format 2.0 and marks axis names as in the specification.

    Args:
        tmp_path (Path): Temporary directory.
    """
    _, _, text = _write_and_read(
        tmp_path,
        "STUETZSTELLENVERTEILUNG ax 1\n ST/X 1\nEND\n"
        "GRUPPENKENNLINIE a 1\n*SSTX ax\n ST/X 1\n WERT 2\nEND\n",
    )

    lines = [line for line in text.splitlines() if line]
    assert next(line for line in lines if line[0] != "*") == "KONSERVIERUNG_FORMAT 2.0"
    assert "*SSTX ax" in lines


@pytest.mark.parametrize(
    "value, expected",
    [
        (True, "WERT 1"),
        (False, "WERT 0"),
        (-98.0, "WERT -98"),
        (0.25, "WERT 0.25"),
        (1e22, "WERT 1e+22"),
        ("on", 'TEXT "on"'),
    ],
)
def test_write_value_format(
    tmp_path: Path, value: bool | int | float | str, expected: str
):
    """Values are written in a notation that is valid in format 2.x.

    Args:
        tmp_path (Path): Temporary directory.
        value (bool | int | float | str): Value to write.
        expected (str): Expected line in the file.
    """
    output_path = tmp_path / "output.dcm"
    dcm = DCMI()
    dcm.parameter["a"] = {"dcm_keyword": "FESTWERT", "value": value}

    dcm.write(output_path=output_path, meta_data=META_DATA)

    assert f"\t{expected}\n" in output_path.read_text(encoding="utf-8")


def test_write_matrix_rows_in_one_line(tmp_path: Path):
    """Each line of a matrix contains all values in x-direction.

    Args:
        tmp_path (Path): Temporary directory.
    """
    _, _, text = _write_and_read(
        tmp_path,
        "FESTWERTEBLOCK a 7 @ 2\n WERT 1 2 3 4 5 6 7\n WERT 8 9 10 11 12 13 14\nEND\n",
    )

    assert "\tWERT 1 2 3 4 5 6 7\n\tWERT 8 9 10 11 12 13 14\n" in text


def test_write_replaces_quotes_in_description(tmp_path: Path):
    """Quotes and line breaks in descriptions do not break the file.

    Args:
        tmp_path (Path): Temporary directory.
    """
    output_path = tmp_path / "output.dcm"
    dcm = DCMI()
    dcm.parameter["a"] = {
        "dcm_keyword": "FESTWERT",
        "value": 1,
        "description": 'first "line"\nEND',
    }

    dcm.write(output_path=output_path, meta_data=META_DATA)

    parameter = DCMI(file_path=output_path).parameter
    assert parameter["a"]["description"] == "first 'line' END"
