# Copyright (c) Ansible Project
# GNU General Public License v3.0+ (see LICENSES/GPL-3.0-or-later.txt or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

import pytest

from ansible_collections.community.docker.plugins.module_utils import _secrets

pytestmark = pytest.mark.skipif(
    not _secrets.HAS_SECRETS_API, reason="ansible-core without secrets API"
)


def test_mark_values_as_secrets_registers_only_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    registered: list[str] = []
    monkeypatch.setattr(_secrets, "register_secrets", registered.extend)
    value = {
        "Worker": "token-w",
        "Manager": ["token-m", {"nested": "token-n"}],
        "Count": 3,
    }
    assert _secrets.mark_values_as_secrets(value) is value
    assert sorted(registered) == ["token-m", "token-n", "token-w"]


def test_mark_values_as_secrets_int_to_string(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    registered: list[str] = []
    monkeypatch.setattr(_secrets, "register_secrets", registered.extend)
    _secrets.mark_values_as_secrets({"a": 1234, "b": True}, int_to_string=True)
    assert registered == ["1234"]
