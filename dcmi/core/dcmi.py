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

import math
import re
from datetime import datetime
from itertools import groupby
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from dcmi.utils.decorators import typechecked_dev as typechecked

_FIELDS = (
    "dcm_keyword",
    "description",
    "unit",
    "value",
    "name_breakpoints_1",
    "name_breakpoints_2",
)
_MAX_EXACT_INTEGER = 2**53
_STATIC_AXIS_SUFFIXES = ("_static_breakpoints_1", "_static_breakpoints_2")
_MAP_KEYWORDS = ("KENNFELD", "FESTKENNFELD", "GRUPPENKENNFELD")
_GROUP_KEYWORDS = ("GRUPPENKENNLINIE", "GRUPPENKENNFELD")
_KEYWORDS = (
    "FESTWERT",
    "TEXTSTRING",
    "FESTWERTEBLOCK",
    "KENNLINIE",
    "FESTKENNLINIE",
    "GRUPPENKENNLINIE",
    "KENNFELD",
    "FESTKENNFELD",
    "GRUPPENKENNFELD",
    "STUETZSTELLENVERTEILUNG",
)


class DCMI:
    """DCM Parameter file handler.

    This class loads and manages DCM parameter files, providing access to
    the parsed parameters through a dictionary.

    Example::

        param = DCMI(file_path=Path("path/to/file.dcm"))
        if param.parameter:
            value = param.parameter["parameter_name"]["value"]
    """

    @typechecked
    def __init__(self, file_path: Path | None = None):
        """Initialize DCMI and optionally load a DCM file.

        DAMOS DCM format is defined on:
        https://www.etas.com/ww/en/downloads/?path=%252F&page=1&order=asc&layout=table&search=TechNote_DCM_File_Formats.pdf

        Args:
            file_path (Path | None): Path to the DCM file to load. If None, the
                object starts without parameters.
        """
        self.file_path: Path | None = file_path
        self.parameter: dict[str, Any] = (
            {} if file_path is None else self._load(file_path)
        )

    @typechecked
    def _load(self, file_path: Path) -> dict[str, Any]:
        """Parse a DCM file into the parameter dictionary.

        Args:
            file_path (Path): Path to the DCM file to load.

        Returns:
            dict[str, Any]: Parameters by name.
        """
        with open(file_path, encoding=DCMI._detect_encoding(file_path)) as dcm_file:
            dcm_content = dcm_file.read().replace("\t", " ")

        block_pattern = rf"^ *(?:{'|'.join(_KEYWORDS)}) [\s\S]*?^ *END\b"

        parameter: dict[str, Any] = {}
        for block in re.findall(block_pattern, dcm_content, flags=re.MULTILINE):
            try:
                parameter.update(DCMI._parse_parameter(block))
            except ValueError as e:
                header = block.strip().splitlines()[0].strip()
                raise ValueError(
                    f"Invalid parameter '{header}' in DCM file '{file_path}': {e}"
                ) from e
        DCMI._resolve_axis_names(parameter)
        return parameter

    @staticmethod
    @typechecked
    def _resolve_axis_names(parameter: dict[str, Any]):
        """Remove the module from axis names such as `axis\\module` in place.

        ASCET appends the module to the name of a distribution in `SSTX` and `SSTY`,
        but not in `STUETZSTELLENVERTEILUNG`.

        Args:
            parameter (dict[str, Any]): Parameters by name.
        """
        for entry in parameter.values():
            for field in ("name_breakpoints_1", "name_breakpoints_2"):
                axis_name = entry.get(field)
                if axis_name is None or axis_name in parameter:
                    continue
                short_name = axis_name.split("\\", maxsplit=1)[0]
                if short_name in parameter:
                    entry[field] = short_name

    @staticmethod
    @typechecked
    def _parse_parameter(block: str) -> dict[str, dict[str, Any]]:
        """Parse one parameter, from its keyword to `END`.

        Args:
            block (str): Text of the parameter.

        Returns:
            dict[str, dict[str, Any]]: The parameter by name, followed by its axes if
                they are defined in the parameter itself.
        """
        header, *lines = block.strip().splitlines()
        keyword, *names = DCMI._split_line_tokens(header)
        if not names:
            raise ValueError("The name is missing.")
        name, *dimensions = names

        texts: dict[str, str | None] = {}
        axis_names: dict[str, str | None] = {}
        breakpoints_1: list[float | str] = []
        breakpoints_2: list[float | str] = []
        value: list[float | str] = []

        for line in lines:
            line = line.strip()
            is_comment = line.startswith("*")
            line = line.removeprefix("*").strip()
            title = re.split(r'[\s"]', line, maxsplit=1)[0]
            data = DCMI._split_line_tokens(line[len(title) :])

            if is_comment and title not in ("SSTX", "SSTY"):
                continue

            match title:
                case "LANGNAME" | "EINHEIT_W" | "EINHEIT_X" | "EINHEIT_Y":
                    text = re.search(r'"(.*?)"', line)
                    texts[title] = text.group(1) if text else None
                case "SSTX" | "SSTY":
                    axis_names[title] = data[0] if data else None
                case "ST/X" | "ST_TX/X":
                    breakpoints_1.extend(DCMI._parse_mixed_values(data))
                case "ST/Y" | "ST_TX/Y":
                    breakpoints_2.extend(DCMI._parse_mixed_values(data))
                case "WERT":
                    value.extend(DCMI._parse_mixed_values(data))
                case "TEXT":
                    value.extend(data)

        parameter: dict[str, Any] = {
            "description": texts.get("LANGNAME"),
            "dcm_keyword": keyword,
        }
        result = {name: parameter}

        sizes: list[int] = []
        if keyword in ("FESTWERT", "TEXTSTRING"):
            if not value:
                raise ValueError("The value is missing.")
        else:
            sizes = [
                int(size) for size in " ".join(dimensions).replace("@", " ").split()
            ]
            DCMI._check_sizes(keyword, sizes, value, breakpoints_1, breakpoints_2)

        if keyword == "STUETZSTELLENVERTEILUNG":
            parameter["unit"] = texts.get("EINHEIT_X")
            parameter["value"] = breakpoints_1
            return result
        if keyword == "TEXTSTRING":
            parameter["value"] = value[0]
            return result

        parameter["unit"] = texts.get("EINHEIT_W")
        if keyword == "FESTWERT":
            parameter["value"] = value[0]
        elif keyword == "FESTWERTEBLOCK":
            parameter["value"] = (
                value if len(sizes) == 1 else DCMI._reshape(value, sizes[0], sizes[1])
            )
        else:
            axes = [("X", breakpoints_1)]
            if keyword in _MAP_KEYWORDS:
                axes.append(("Y", breakpoints_2))
                parameter["value"] = DCMI._reshape(value, sizes[0], sizes[1])
            else:
                parameter["value"] = value

            for number, (axis, breakpoints) in enumerate(axes, start=1):
                if keyword in _GROUP_KEYWORDS:
                    parameter[f"name_breakpoints_{number}"] = axis_names.get(
                        f"SST{axis}"
                    )
                    continue
                axis_name = f"{name}_static_breakpoints_{number}"
                parameter[f"name_breakpoints_{number}"] = axis_name
                result[axis_name] = {
                    "description": f"breakpoints {number} to static axis {name}",
                    "dcm_keyword": "STUETZSTELLENVERTEILUNG",
                    "unit": texts.get(f"EINHEIT_{axis}"),
                    "value": breakpoints,
                }
        return result

    @staticmethod
    @typechecked
    def _check_sizes(
        keyword: str,
        sizes: list[int],
        value: list[float | str],
        breakpoints_1: list[float | str],
        breakpoints_2: list[float | str],
    ):
        """Check the number of values and breakpoints against the declared sizes.

        Args:
            keyword (str): DCM keyword of the parameter.
            sizes (list[int]): Sizes declared after the name.
            value (list[float | str]): Values in the order of the file.
            breakpoints_1 (list[float | str]): Breakpoints of the x-axis.
            breakpoints_2 (list[float | str]): Breakpoints of the y-axis.
        """
        if keyword in _MAP_KEYWORDS:
            expected_sizes = (2,)
        elif keyword == "FESTWERTEBLOCK":
            expected_sizes = (1, 2)
        else:
            expected_sizes = (1,)
        if len(sizes) not in expected_sizes:
            raise ValueError("The size is missing or invalid.")

        counts = []
        if keyword != "STUETZSTELLENVERTEILUNG":
            counts.append(("values", math.prod(sizes), len(value)))
        if keyword != "FESTWERTEBLOCK":
            axes = [("x-axis breakpoints", sizes[0], len(breakpoints_1))]
            if keyword in _MAP_KEYWORDS:
                axes.append(("y-axis breakpoints", sizes[1], len(breakpoints_2)))
            is_omitted = not breakpoints_1 and not breakpoints_2
            if keyword not in _GROUP_KEYWORDS or not is_omitted:
                counts.extend(axes)

        for title, expected, found in counts:
            if expected != found:
                raise ValueError(f"Expected {expected} {title}, but found {found}.")

    @staticmethod
    @typechecked
    def _reshape(
        value: list[float | str], size_x: int, size_y: int
    ) -> list[list[float | str]]:
        """Convert the flat list of a DCM file, stored row by row, to `value[x][y]`.

        Args:
            value (list[float | str]): Values in the order of the file.
            size_x (int): Number of values per row.
            size_y (int): Number of rows.

        Returns:
            list[list[float | str]]: Two-dimensional list.
        """
        return [[value[x + y * size_x] for y in range(size_y)] for x in range(size_x)]

    @staticmethod
    @typechecked
    def _detect_encoding(file_path: Path) -> str:
        """Return the encoding of the DCM file: UTF-8 or Windows-1252.

        Calibration tools on Windows commonly write DCM files as Windows-1252. Text
        in this encoding with umlauts or a degree sign is practically never valid
        UTF-8, therefore trying UTF-8 first is safe. A UTF-8 byte order mark is
        skipped.

        Args:
            file_path (Path): Path to the DCM file.

        Returns:
            str: Name of the encoding.
        """
        try:
            file_path.read_bytes().decode("utf-8")
        except UnicodeDecodeError:
            return "cp1252"
        return "utf-8-sig"

    @staticmethod
    @typechecked
    def _split_line_tokens(line: str) -> list[str]:
        """Split a line into tokens at spaces, except for spaces in quoted texts.

        DCM has no escape sequences. Backslashes, for example in axis names, and
        apostrophes are normal characters.

        Args:
            line (str): A single text line to split into tokens.

        Returns:
            list[str]: List of tokens without the quotes around texts.
        """
        return [
            token[1:-1] if re.fullmatch(r'"[^"]*"', token) else token
            for token in re.findall(r'"[^"]*"|\S+', line)
        ]

    @staticmethod
    @typechecked
    def _parse_mixed_values(tokens: list[str]) -> list[float | str]:
        """Convert numeric tokens to float and keep non-numeric tokens as string.

        Args:
            tokens (list[str]): Token list from one DCM data line.

        Returns:
            list[float | str]: Parsed values with mixed numeric/text support.
        """

        def _parse_token(token: str) -> float | str:
            normalized = token.strip().strip('"')
            try:
                return float(normalized)
            except ValueError:
                pass
            # Accept scientific notation variants like 1.23D+03 used in some DCM files.
            if re.match(r"^[+-]?(?:\d+\.?\d*|\.\d+)[dD][+-]?\d+$", normalized):
                return float(normalized.replace("D", "E").replace("d", "e"))
            return normalized

        return [_parse_token(t) for t in tokens]

    @typechecked
    def write(
        self,
        output_path: Path,
        meta_data: dict[str, str],
    ):
        """Write `parameter` to a DCM file in format 2.0.

        An existing file stays unchanged if a parameter is invalid.

        DAMOS DCM format is defined on:
        https://www.etas.com/ww/en/downloads/?path=%252F&page=1&order=asc&layout=table&search=TechNote_DCM_File_Formats.pdf

        Args:
            output_path (Path): The full path to the output DCM file.
            meta_data (dict[str, str]): Metadata for the file header with the
                optional keys `version` (ARES version) and `username`.
        """
        encoding_type = "utf-8"
        time_stamp = datetime.now().astimezone()
        metadata_str = [
            f'* encoding="{encoding_type}"',
            "* DAMOS-Austauschdatei",
            f"* Erstellt mit ARES {meta_data.get('version', 'UNKNOWN')}",
            f"* Erstellt von: {meta_data.get('username', 'UNKNOWN')}",
            f"* Erstellt am: {time_stamp.strftime('%d.%m.%Y %H:%M:%S')}",
            "",
            "KONSERVIERUNG_FORMAT 2.0",
            "\n",
        ]
        metadata_str = "\n".join(metadata_str)

        parameters = {
            name: SimpleNamespace(**{**dict.fromkeys(_FIELDS), **parameter})
            if isinstance(parameter, dict)
            else parameter
            for name, parameter in self.parameter.items()
        }

        content = metadata_str + "".join(
            DCMI._format_parameter(name, parameters) for name in parameters
        )
        output_path.write_text(content, encoding=encoding_type)

    @staticmethod
    @typechecked
    def _format_parameter(name: str, parameters: dict[str, Any]) -> str:
        """Format one parameter, from its keyword to `END`.

        Args:
            name (str): Name of the parameter.
            parameters (dict[str, Any]): All parameters, used to look up the axes.

        Returns:
            str: Text of the parameter. Empty for static axes, because they are
                written as part of their curve or map.
        """
        parameter = parameters[name]
        keyword = getattr(parameter, "dcm_keyword", None)
        if keyword not in _KEYWORDS:
            raise ValueError(
                f"Parameter '{name}' has no supported DCM keyword: {keyword}"
            )
        if keyword == "STUETZSTELLENVERTEILUNG" and name.endswith(
            _STATIC_AXIS_SUFFIXES
        ):
            return ""

        if re.search(r"\s", name):
            raise ValueError(f"The parameter name '{name}' contains spaces.")

        value = parameter.value
        dimensions = ""
        units: list[str] = []
        axis_names: list[str] = []
        lines: list[str] = []

        if keyword not in ("TEXTSTRING", "STUETZSTELLENVERTEILUNG"):
            units = DCMI._dcm_text_str("EINHEIT_W", parameter.unit)

        if keyword in ("FESTWERT", "TEXTSTRING"):
            lines = DCMI._dcm_array1d_str(
                "WERT", [str(value) if keyword == "TEXTSTRING" else value]
            )
        elif keyword == "STUETZSTELLENVERTEILUNG":
            dimensions = f" {len(value)}"
            units = DCMI._dcm_text_str("EINHEIT_X", parameter.unit)
            lines = DCMI._dcm_array1d_str("ST/X", value)
        elif keyword == "FESTWERTEBLOCK":
            if value and isinstance(value[0], list):
                dimensions = f" {len(value)} @ {len(value[0])}"
                for row in DCMI._dcm_array2d_str("WERT", DCMI._transpose(value)):
                    lines.extend(row)
            else:
                dimensions = f" {len(value)}"
                lines = DCMI._dcm_array1d_str("WERT", value)
        else:
            required_axes = [parameter.name_breakpoints_1]
            if keyword in _MAP_KEYWORDS:
                required_axes.append(parameter.name_breakpoints_2)
            for axis_name in required_axes:
                if axis_name not in parameters:
                    raise ValueError(
                        f"The axis '{axis_name}' of parameter '{name}' is missing."
                    )

            axis_x = parameters[parameter.name_breakpoints_1]
            axis_units = DCMI._dcm_text_str("EINHEIT_X", axis_x.unit)
            lines = DCMI._dcm_array1d_str("ST/X", axis_x.value)
            if keyword in _MAP_KEYWORDS:
                axis_y = parameters[parameter.name_breakpoints_2]
                axis_units += DCMI._dcm_text_str("EINHEIT_Y", axis_y.unit)
                if len(value) != len(axis_x.value) or any(
                    len(row) != len(axis_y.value) for row in value
                ):
                    raise ValueError(
                        f"The values of parameter '{name}' do not match its axes."
                    )
                dimensions = f" {len(axis_x.value)} {len(axis_y.value)}"
                lines += DCMI._dcm_map_str(axis_y.value, value)
            else:
                if len(value) != len(axis_x.value):
                    raise ValueError(
                        f"The values of parameter '{name}' do not match its axis."
                    )
                dimensions = f" {len(value)}"
                lines += DCMI._dcm_array1d_str("WERT", value)
            units = axis_units + units

            if keyword in _GROUP_KEYWORDS:
                axis_names = [f"*SSTX {parameter.name_breakpoints_1}"]
                if keyword in _MAP_KEYWORDS:
                    axis_names.append(f"*SSTY {parameter.name_breakpoints_2}")

        return "\n".join(
            [
                f"{keyword} {name}{dimensions}",
                *DCMI._dcm_text_str("LANGNAME", parameter.description),
                *units,
                *axis_names,
                *lines,
                "END\n\n",
            ]
        )

    @staticmethod
    @typechecked
    def _dcm_text_str(title: str, text: str | None) -> list[str]:
        """Format a text such as a description or unit.

        Quotes and line breaks cannot be represented in DCM files. They are replaced
        by apostrophes and spaces.

        Args:
            title (str): DCM keyword, for example `LANGNAME`.
            text (str | None): Text to write. None is written as an empty text,
                because the line is mandatory in format 2.x.

        Returns:
            list[str]: The formatted line.
        """
        text = " ".join((text or "").splitlines()).replace('"', "'")
        return [f'\t{title} "{text}"']

    @staticmethod
    @typechecked
    def _dcm_value_str(value: bool | int | float | str) -> str:
        """Format a single value.

        Booleans are written as 1 and 0. Whole numbers are written without decimal
        point, which is valid for integer and floating-point parameters.

        Args:
            value (bool | int | float | str): Value to write.

        Returns:
            str: The formatted value, with quotes for texts.
        """
        if isinstance(value, str):
            if '"' in value or "".join(value.splitlines()) != value:
                raise ValueError(f"The text {value!r} contains quotes or line breaks.")
            return f'"{value}"'
        if not math.isfinite(value):
            raise ValueError(f"The value {value} cannot be written to a DCM file.")
        if isinstance(value, float) and not (
            value.is_integer() and abs(value) < _MAX_EXACT_INTEGER
        ):
            return str(value)
        return str(int(value))

    @staticmethod
    @typechecked
    def _dcm_array1d_str(title: str, input_array: list[int | float | str]) -> list[str]:
        """Formats a one-dimensional array into DCM string lines.

        All values are written in one line, because each line of a matrix or map
        contains `size_x` values and format 2.x does not limit the line length.

        Args:
            title (str): The DCM keyword or title for the data lines (e.g., 'WERT', 'ST/X').
            input_array (list[int | float | str]): A one-dimensional list of
                values.

        Returns:
            list[str]: A list of formatted string lines for the DCM file.
        """
        text_titles = {"WERT": "TEXT", "ST/X": "ST_TX/X", "ST/Y": "ST_TX/Y"}
        output_array = []
        for is_text, group in groupby(input_array, key=lambda n: isinstance(n, str)):
            line_title = text_titles[title] if is_text else title
            values = " ".join(DCMI._dcm_value_str(n) for n in group)
            output_array.append(f"\t{line_title} {values}")

        return output_array

    @staticmethod
    @typechecked
    def _dcm_array2d_str(
        title: str, input_array: list[list[int | float | str]]
    ) -> list[list[str]]:
        """Formats a two-dimensional array into a list of formatted string blocks.

        This method iterates over each inner list of a 2D array and uses the
        `_dcm_array1d_str` helper to format it into DCM-compliant string lines.

        Args:
            title (str): The DCM keyword or title for the data lines (e.g., 'WERT').
            input_array (list[list[int | float | str]]): A two-dimensional list
                of values to be formatted.

        Returns:
            list[list[str]]: A list of lists, where each inner list contains the
                formatted string lines for one row of the input array.
        """
        output_array = []
        for sublist in input_array:
            formatted_lines = DCMI._dcm_array1d_str(title, sublist)
            output_array.append(formatted_lines)

        return output_array

    @staticmethod
    @typechecked
    def _transpose(
        input_array: list[list[int | float | str]],
    ) -> list[list[int | float | str]]:
        """Swap `value[x][y]`, as used in `parameter`, and the row order of DCM files.

        Args:
            input_array (list[list[int | float | str]]): Two-dimensional list with
                rows of equal length.

        Returns:
            list[list[int | float | str]]: Transposed list.
        """
        return [list(row) for row in zip(*input_array, strict=True)]

    @staticmethod
    @typechecked
    def _dcm_map_str(
        breakpoints_2: list[int | float | str],
        value: list[list[int | float | str]],
    ) -> list[str]:
        """Format the values of a map, one block for each y-axis breakpoint.

        Args:
            breakpoints_2 (list[int | float | str]): Breakpoints of the y-axis.
            value (list[list[int | float | str]]): Map values as `value[x][y]`.

        Returns:
            list[str]: Formatted `ST/Y` and `WERT` lines.
        """
        rows = DCMI._dcm_array2d_str("WERT", DCMI._transpose(value))
        lines = []
        for breakpoint_2, row in zip(breakpoints_2, rows, strict=True):
            lines.extend(DCMI._dcm_array1d_str("ST/Y", [breakpoint_2]))
            lines.extend(row)
        return lines
