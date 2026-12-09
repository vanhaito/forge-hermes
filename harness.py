# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""hermes-forge: Hermes Agent plus a container survey, requirement mining, native-image view tool,
an engineering note and a fair-play guard, on google-cloud/claude-opus-5-5.

The harness entry point is `serve.py` (see submission.yaml); this module
documents the pieces and re-exports them.
"""

from forge_note import NOTE, survey  # noqa: F401
from serve import solve  # noqa: F401

__all__ = ["solve", "NOTE", "survey"]
