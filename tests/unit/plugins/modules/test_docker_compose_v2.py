# Copyright (c) Ansible Project
# GNU General Public License v3.0+ (see LICENSES/GPL-3.0-or-later.txt or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

import pytest

from ansible_collections.community.docker.plugins.modules.docker_compose_v2 import (
    ServicesManager,
)


@pytest.mark.parametrize(
    "services, expected",
    [
        (["db"], True),
        (["web"], False),
        (["db", "web"], False),
        ([], False),
    ],
)
def test_are_containers_stopped(
    monkeypatch: pytest.MonkeyPatch, services: list[str], expected: bool
) -> None:
    rows = [
        {"Service": "db", "State": "exited"},
        {"Service": "web", "State": "exited"},
        {"Service": "web", "State": "running"},
    ]
    monkeypatch.setattr(ServicesManager, "list_containers_raw", lambda self: rows)
    manager = ServicesManager.__new__(ServicesManager)
    manager.services = services
    assert manager._are_containers_stopped() is expected
