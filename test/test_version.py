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
from importlib.metadata import version


def test_package_version_is_present_and_semver_like() -> None:
    package_version = version("dcmi")
    assert re.fullmatch(r"\d+\.\d+\.\d+(?:[.+-][0-9A-Za-z.+-]+)?", package_version)
