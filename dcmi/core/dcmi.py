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

import re
import shlex
from datetime import datetime
from io import StringIO
from itertools import groupby
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from dcmi.utils.decorators import typechecked_dev as typechecked


class DCMI:
    """DCM Parameter file handler.

    This class loads and manages DCM parameter files, providing access to
    the parsed parameters through a dictionary.

    Example::

        param = DCMI(file_path=Path("path/to/file.dcm"))
        if param.parameter:
            value = param.parameter["parameter_name"]["value"]
    """

    DCMValueLength = 6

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
        """Parses a DCM file and converts it to a validated ParameterModel object.

        Args:
            file_path (Path): Path to the DCM file to load.

        Returns:
            dict[str, Any]: Validated parameter dictionary. Returns empty dict on error.
        """
        try:
            keywords = [
                "FESTWERT",
                "TEXTSTRING",
                "KENNLINIE",
                "KENNFELD",
                "FESTWERTEBLOCK",
                "FESTKENNLINIE",
                "FESTKENNFELD",
                "GRUPPENKENNFELD",
                "GRUPPENKENNLINIE",
                "STUETZSTELLENVERTEILUNG",
            ]
            parameter_pattern = (
                r"^ *(?:" + "|".join(map(re.escape, keywords)) + r") [\s\S]*?^ *END\b"
            )

            parameter: dict[str, Any] = {}

            with open(file_path, encoding=DCMI._detect_encoding(file_path)) as dcm_file:
                dcm_content = dcm_file.read()
                dcm_content = dcm_content.replace("\t", " ")
                dcm_parameters = re.findall(
                    parameter_pattern, dcm_content, flags=re.MULTILINE
                )

                for dcm_parameter in dcm_parameters:
                    lines = dcm_parameter.splitlines()

                    parameter_keyword = ""
                    parameter_name = ""
                    dim_str: list[str] = []
                    value: list[float | str] = []
                    breakpoints_1: list[float | str] = []
                    breakpoints_2: list[float | str] = []
                    description = None
                    unit_value = None
                    unit_breakpoints_1 = None
                    unit_breakpoints_2 = None
                    name_breakpoints_1 = None
                    name_breakpoints_2 = None

                    for line in lines:
                        line = line.strip()
                        if line.startswith("*"):
                            line = line[1:].strip()
                            if not line.startswith(("SSTX", "SSTY")):
                                continue
                        line_tokens = DCMI._split_line_tokens(line)

                        if line.startswith(tuple(keywords)):
                            parameter_keyword = line_tokens[0]
                            parameter_name = line_tokens[1]
                            dim_str = line_tokens[2:]
                            parameter[parameter_name] = {}
                            value = []
                            breakpoints_1 = []
                            breakpoints_2 = []
                            description = None
                            unit_value = None
                            unit_breakpoints_1 = None
                            unit_breakpoints_2 = None
                            name_breakpoints_1 = None
                            name_breakpoints_2 = None

                        elif line.startswith("LANGNAME"):
                            description = (
                                description_tmp.group(1)
                                if (description_tmp := re.search(r'"(.*?)"', line))
                                else None
                            )
                        elif line.startswith("EINHEIT_W"):
                            unit_value = (
                                unit_value_tmp.group(1)
                                if (unit_value_tmp := re.search(r'"(.*?)"', line))
                                else None
                            )
                        elif line.startswith("EINHEIT_X"):
                            unit_breakpoints_1 = (
                                unit_breakpoints_1_tmp.group(1)
                                if (
                                    unit_breakpoints_1_tmp := re.search(
                                        r'"(.*?)"', line
                                    )
                                )
                                else None
                            )
                        elif line.startswith("EINHEIT_Y"):
                            unit_breakpoints_2 = (
                                unit_breakpoints_2_tmp.group(1)
                                if (
                                    unit_breakpoints_2_tmp := re.search(
                                        r'"(.*?)"', line
                                    )
                                )
                                else None
                            )
                        elif line.startswith("SSTX"):
                            name_breakpoints_1 = (
                                line_tokens[1] if len(line_tokens) > 1 else None
                            )
                        elif line.startswith("SSTY"):
                            name_breakpoints_2 = (
                                line_tokens[1] if len(line_tokens) > 1 else None
                            )
                        elif line.startswith("ST_TX/X") or line.startswith("ST/X"):
                            value_tmp = DCMI._parse_mixed_values(line_tokens[1:])
                            breakpoints_1.extend(value_tmp)
                        elif line.startswith("ST_TX/Y") or line.startswith("ST/Y"):
                            value_tmp = DCMI._parse_mixed_values(line_tokens[1:])
                            breakpoints_2.extend(value_tmp)
                        elif line.startswith("WERT"):
                            value_tmp = DCMI._parse_mixed_values(line_tokens[1:])
                            value.extend(value_tmp)
                        elif line.startswith("TEXT"):
                            value_tmp = line_tokens[1:]
                            value.extend(value_tmp)

                    parameter[parameter_name]["description"] = description
                    parameter[parameter_name]["dcm_keyword"] = parameter_keyword
                    if parameter_keyword in ["FESTWERT"]:
                        parameter[parameter_name]["unit"] = unit_value
                        parameter[parameter_name]["value"] = value[0]
                    elif parameter_keyword in ["TEXTSTRING"]:
                        parameter[parameter_name]["value"] = value[0]
                    elif parameter_keyword in ["FESTWERTEBLOCK"]:
                        parameter[parameter_name]["unit"] = unit_value
                        dim_str = [x for x in dim_str if "@" not in x]
                        dim = [int(x) for x in dim_str]
                        if len(dim) <= 1:
                            parameter[parameter_name]["value"] = value
                        else:
                            parameter[parameter_name]["value"] = [
                                [value[i + j * dim[0]] for j in range(dim[1])]
                                for i in range(dim[0])
                            ]
                    elif parameter_keyword in ["FESTKENNLINIE", "KENNLINIE"]:
                        parameter[parameter_name]["unit"] = unit_value
                        name_breakpoints_1 = f"{parameter_name}_static_breakpoints_1"
                        parameter[parameter_name]["name_breakpoints_1"] = (
                            name_breakpoints_1
                        )
                        parameter[parameter_name]["value"] = value
                        parameter[name_breakpoints_1] = {}
                        parameter[name_breakpoints_1]["value"] = breakpoints_1
                        parameter[name_breakpoints_1]["unit"] = unit_breakpoints_1
                        parameter[name_breakpoints_1]["description"] = (
                            f"breakpoints 1 to static axis {parameter_name}"
                        )
                        parameter[name_breakpoints_1]["dcm_keyword"] = (
                            "STUETZSTELLENVERTEILUNG"
                        )
                    elif parameter_keyword in ["FESTKENNFELD", "KENNFELD"]:
                        parameter[parameter_name]["unit"] = unit_value
                        name_breakpoints_1 = f"{parameter_name}_static_breakpoints_1"
                        name_breakpoints_2 = f"{parameter_name}_static_breakpoints_2"
                        parameter[parameter_name]["name_breakpoints_1"] = (
                            name_breakpoints_1
                        )
                        parameter[parameter_name]["name_breakpoints_2"] = (
                            name_breakpoints_2
                        )
                        parameter[parameter_name]["value"] = [
                            [
                                value[i + j * len(breakpoints_1)]
                                for j in range(len(breakpoints_2))
                            ]
                            for i in range(len(breakpoints_1))
                        ]
                        parameter[name_breakpoints_1] = {}
                        parameter[name_breakpoints_1]["value"] = breakpoints_1
                        parameter[name_breakpoints_1]["unit"] = unit_breakpoints_1
                        parameter[name_breakpoints_1]["description"] = (
                            f"breakpoints 1 to static axis {parameter_name}"
                        )
                        parameter[name_breakpoints_1]["dcm_keyword"] = (
                            "STUETZSTELLENVERTEILUNG"
                        )
                        parameter[name_breakpoints_2] = {}
                        parameter[name_breakpoints_2]["value"] = breakpoints_2
                        parameter[name_breakpoints_2]["unit"] = unit_breakpoints_2
                        parameter[name_breakpoints_2]["description"] = (
                            f"breakpoints 2 to static axis {parameter_name}"
                        )
                        parameter[name_breakpoints_2]["dcm_keyword"] = (
                            "STUETZSTELLENVERTEILUNG"
                        )
                    elif parameter_keyword in ["GRUPPENKENNLINIE"]:
                        parameter[parameter_name]["unit"] = unit_value
                        parameter[parameter_name]["name_breakpoints_1"] = (
                            name_breakpoints_1
                        )
                        parameter[parameter_name]["value"] = value
                    elif parameter_keyword in ["GRUPPENKENNFELD"]:
                        parameter[parameter_name]["unit"] = unit_value
                        parameter[parameter_name]["name_breakpoints_1"] = (
                            name_breakpoints_1
                        )
                        parameter[parameter_name]["name_breakpoints_2"] = (
                            name_breakpoints_2
                        )
                        parameter[parameter_name]["value"] = [
                            [
                                value[i + j * len(breakpoints_1)]
                                for j in range(len(breakpoints_2))
                            ]
                            for i in range(len(breakpoints_1))
                        ]
                    elif parameter_keyword in ["STUETZSTELLENVERTEILUNG"]:
                        parameter[parameter_name]["unit"] = unit_breakpoints_1
                        parameter[parameter_name]["value"] = breakpoints_1

            return parameter

        except FileNotFoundError:
            error_msg = f"DCM file not found: '{file_path}'"
            print(error_msg)
            return {}
        except OSError as e:
            error_msg = f"Error reading DCM file '{file_path}': {e}"
            print(error_msg)
            return {}
        except Exception as e:
            # For all other unexpected errors
            error_msg = f"An unexpected error occurred while parsing the DCM file '{file_path}': {e}"
            print(error_msg)
            return {}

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
        """Split a line into tokens using shlex, falling back to str.split on parse errors.

        This handles malformed lines that contain unmatched or stray quote
        characters (e.g. a lone ``"``) which would otherwise cause
        :func:`shlex.split` to raise a :class:`ValueError`.

        Args:
            line (str): A single text line to split into tokens.

        Returns:
            list[str]: List of tokens. Uses :func:`shlex.split` when possible,
                otherwise falls back to :meth:`str.split`.
        """
        try:
            return shlex.split(line)
        except ValueError:
            return line.split()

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
        """Writes the loaded parameter model to a DCM file.

        The method formats the validated Pydantic object into a DCM-compliant
        string and saves it to the specified file path. It handles various
        DCM parameter types (e.g., FESTWERT, KENNFELD).

        DAMOS DCM format is defined on:
        https://www.etas.com/ww/en/downloads/?path=%252F&page=1&order=asc&layout=table&search=TechNote_DCM_File_Formats.pdf

        Args:
            output_path (Path): The full path to the output DCM file.
            meta_data (dict[str, str]): A dictionary containing metadata such as the ARES
                version and the current username.
        """
        try:
            encoding_type = "utf-8"
            time_stamp = datetime.now().astimezone()
            metadata_str = [
                f'* encoding="{encoding_type}"',
                "* DAMOS-Austauschdatei",
                f"* Erstellt mit ARES {meta_data.get('version', 'UNKNOWN')}",
                f"* Erstellt von: {meta_data.get('username', 'UNKNOWN')}",
                f"* Erstellt am: {time_stamp.strftime('%d.%m.%Y %H:%M:%S')}",
                "\n",
            ]
            metadata_str = "\n".join(metadata_str)

            fields = (
                "dcm_keyword",
                "description",
                "unit",
                "value",
                "name_breakpoints_1",
                "name_breakpoints_2",
            )
            parameters = {
                name: SimpleNamespace(**{**dict.fromkeys(fields), **parameter})
                if isinstance(parameter, dict)
                else parameter
                for name, parameter in self.parameter.items()
            }

            with StringIO() as file:
                file.write(metadata_str)

                for parameter_name, parameter_value in parameters.items():
                    parameter_keyword = DCMI._eval_dcm_keyword(
                        parameter_name=parameter_name,
                        parameter_value=parameter_value,
                    )

                    param_str = []
                    dim_str = None
                    unit_str: list[str] = []
                    axisname_str: list[str] = []
                    value_str: list[str] = []

                    match parameter_keyword:
                        case "FESTWERT":
                            unit_str.extend(
                                DCMI._dcm_text_str("EINHEIT_W", parameter_value.unit)
                            )
                            if isinstance(parameter_value.value, str):
                                value_str.append(f'\tTEXT\t"{parameter_value.value}"')
                            else:
                                value_str.append(f"\tWERT\t{parameter_value.value!s}")
                        case "TEXTSTRING":
                            value_str.append(f'\tTEXT\t"{parameter_value.value}"')
                        case "FESTWERTEBLOCK":
                            if not parameter_value.value or not isinstance(
                                parameter_value.value[0], list
                            ):
                                dim_str = f"{len(parameter_value.value)}"
                                unit_str.extend(
                                    DCMI._dcm_text_str(
                                        "EINHEIT_W", parameter_value.unit
                                    )
                                )
                                value_str.extend(
                                    DCMI._dcm_array1d_str("WERT", parameter_value.value)
                                )
                            else:
                                dim_str = f"{len(parameter_value.value)} @ {len(parameter_value.value[0])}"
                                unit_str.extend(
                                    DCMI._dcm_text_str(
                                        "EINHEIT_W", parameter_value.unit
                                    )
                                )
                                value_block = DCMI._dcm_array2d_str(
                                    "WERT", DCMI._transpose(parameter_value.value)
                                )
                                for block in value_block:
                                    value_str.extend(block)
                        case "FESTKENNLINIE" | "KENNLINIE":
                            dim_str = f"{len(parameter_value.value)}"
                            breakpoints_1 = parameters[
                                parameter_value.name_breakpoints_1
                            ]
                            unit_str.extend(
                                DCMI._dcm_text_str("EINHEIT_X", breakpoints_1.unit)
                            )
                            unit_str.extend(
                                DCMI._dcm_text_str("EINHEIT_W", parameter_value.unit)
                            )
                            value_str.extend(
                                DCMI._dcm_array1d_str("ST/X", breakpoints_1.value)
                            )
                            value_str.extend(
                                DCMI._dcm_array1d_str("WERT", parameter_value.value)
                            )
                        case "FESTKENNFELD" | "KENNFELD":
                            breakpoints_1 = parameters[
                                parameter_value.name_breakpoints_1
                            ]
                            unit_str.extend(
                                DCMI._dcm_text_str("EINHEIT_X", breakpoints_1.unit)
                            )
                            breakpoints_2 = parameters[
                                parameter_value.name_breakpoints_2
                            ]
                            dim_str = (
                                f"{len(breakpoints_1.value)} {len(breakpoints_2.value)}"
                            )
                            unit_str.extend(
                                DCMI._dcm_text_str("EINHEIT_Y", breakpoints_2.unit)
                            )
                            unit_str.extend(
                                DCMI._dcm_text_str("EINHEIT_W", parameter_value.unit)
                            )
                            value_str.extend(
                                DCMI._dcm_array1d_str("ST/X", breakpoints_1.value)
                            )
                            value_str.extend(
                                DCMI._dcm_map_str(
                                    breakpoints_2.value, parameter_value.value
                                )
                            )
                        case "GRUPPENKENNLINIE":
                            dim_str = f"{len(parameter_value.value)}"
                            breakpoints_1 = parameters[
                                parameter_value.name_breakpoints_1
                            ]
                            unit_str.extend(
                                DCMI._dcm_text_str("EINHEIT_X", breakpoints_1.unit)
                            )
                            unit_str.extend(
                                DCMI._dcm_text_str("EINHEIT_W", parameter_value.unit)
                            )
                            axisname_str.append(
                                f"* SSTX {parameter_value.name_breakpoints_1}"
                            )
                            value_str.extend(
                                DCMI._dcm_array1d_str("ST/X", breakpoints_1.value)
                            )
                            value_str.extend(
                                DCMI._dcm_array1d_str("WERT", parameter_value.value)
                            )
                        case "GRUPPENKENNFELD":
                            breakpoints_1 = parameters[
                                parameter_value.name_breakpoints_1
                            ]
                            unit_str.extend(
                                DCMI._dcm_text_str("EINHEIT_X", breakpoints_1.unit)
                            )
                            breakpoints_2 = parameters[
                                parameter_value.name_breakpoints_2
                            ]
                            dim_str = (
                                f"{len(breakpoints_1.value)} {len(breakpoints_2.value)}"
                            )
                            unit_str.extend(
                                DCMI._dcm_text_str("EINHEIT_Y", breakpoints_2.unit)
                            )
                            unit_str.extend(
                                DCMI._dcm_text_str("EINHEIT_W", parameter_value.unit)
                            )
                            axisname_str.append(
                                f"* SSTX {parameter_value.name_breakpoints_1}"
                            )
                            axisname_str.append(
                                f"* SSTY {parameter_value.name_breakpoints_2}"
                            )
                            value_str.extend(
                                DCMI._dcm_array1d_str("ST/X", breakpoints_1.value)
                            )
                            value_str.extend(
                                DCMI._dcm_map_str(
                                    breakpoints_2.value, parameter_value.value
                                )
                            )
                        case "STUETZSTELLENVERTEILUNG":
                            if parameter_name.endswith(
                                ("_static_breakpoints_1", "_static_breakpoints_2")
                            ):
                                # this parameters are static and not only defined via dcm inport
                                # see definition of "FESTKENNLINIE", "KENNLINIE", "FESTKENNFELD", "KENNFELD"
                                continue
                            dim_str = f"{len(parameter_value.value)}"
                            unit_str.extend(
                                DCMI._dcm_text_str("EINHEIT_X", parameter_value.unit)
                            )
                            value_str.extend(
                                DCMI._dcm_array1d_str("ST/X", parameter_value.value)
                            )
                        case _:
                            raise ValueError(
                                f"Parameter '{parameter_name}' has no supported DCM "
                                f"keyword: {parameter_keyword}"
                            )

                    header = f"{parameter_keyword} {parameter_name}"
                    param_str.append(
                        header if dim_str is None else f"{header} {dim_str}"
                    )
                    param_str.extend(
                        DCMI._dcm_text_str("LANGNAME", parameter_value.description)
                    )
                    param_str.extend(unit_str)
                    param_str.extend(axisname_str)
                    param_str.extend(value_str)
                    param_str.append("")
                    param_str = "\n".join(param_str)

                    file.write(param_str)
                    file.write("END\n\n")

                content = file.getvalue()

            output_path.write_text(content, encoding=encoding_type)

        except OSError as e:
            error_msg = (
                f"Error writing DCM file '{output_path}': Missing write permissions or "
                f"an invalid path.\nDetails: {e}"
            )
            print(error_msg)
        except KeyError as e:
            print(
                f"Error writing DCM file '{output_path}': The axis parameter {e} is "
                "missing."
            )
        except Exception as e:
            error_msg = f"An unexpected error occurred while writing the DCM file '{output_path}': {e}"
            print(error_msg)

    @staticmethod
    @typechecked
    def _dcm_text_str(title: str, text: str | None) -> list[str]:
        """Format an optional text such as a description or unit.

        Args:
            title (str): DCM keyword, for example `LANGNAME`.
            text (str | None): Text to write.

        Returns:
            list[str]: The formatted line, or an empty list if there is no text.
        """
        return [] if text is None else [f'\t{title} "{text}"']

    @staticmethod
    @typechecked
    def _dcm_array1d_str(title: str, input_array: list[int | float | str]) -> list[str]:
        """Formats a one-dimensional array into DCM string lines.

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
            values = [f'"{n}"' if is_text else str(n) for n in group]
            output_array.extend(
                f"\t\t{line_title} {' '.join(values[i : i + DCMI.DCMValueLength])}"
                for i in range(0, len(values), DCMI.DCMValueLength)
            )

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

    @staticmethod
    @typechecked
    def _eval_dcm_keyword(
        parameter_name: str,
        parameter_value: Any,
    ) -> str | None:
        """Evaluates the DCM keyword from a ParameterElement object.

        Args:
            parameter_name (str): The name of the parameter.
            parameter_value (Any): The Pydantic object containing parameter
                metadata.

        Returns:
            str | None: The DCM keyword if found, otherwise None.
        """
        try:
            keyword = None

            if hasattr(parameter_value, "dcm_keyword"):
                keyword = parameter_value.dcm_keyword

            return keyword

        except Exception as e:
            print(
                f"Failed to evaluate DCM keyword of parameter {parameter_name}: {e}",
            )
            return None
