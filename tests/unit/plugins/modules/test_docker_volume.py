# Copyright (c) Ansible Project
# GNU General Public License v3.0+ (see LICENSES/GPL-3.0-or-later.txt or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

from unittest.mock import Mock

import pytest

from ansible_collections.community.docker.plugins.modules.docker_volume import (
    DockerVolumeManager,
)


@pytest.mark.parametrize("check_mode", [False, True])
@pytest.mark.parametrize(
    "existing_options, changed",
    [
        ({"type": "tmpfs", "device": "tmpfs", "o": ""}, False),
        ({"type": "tmpfs", "device": "tmpfs"}, True),
        ({"type": "tmpfs", "device": "tmpfs", "o": "size=32m"}, True),
    ],
    ids=["empty-option-matches", "missing-option", "different-option"],
)
def test_recreate_with_empty_driver_option(
    check_mode: bool, existing_options: dict[str, str], changed: bool
) -> None:
    client = Mock()
    client.check_mode = check_mode
    client.module._diff = False
    client.module.params = {
        "volume_name": "test",
        "recreate": "options-changed",
        "driver_options": {"type": "tmpfs", "device": "tmpfs", "o": ""},
    }
    volume = {"Name": "test", "Driver": "local", "Options": existing_options}
    client.get_json.side_effect = lambda path, *args: (
        {"Volumes": [volume]} if path == "/volumes" else volume
    )
    client.post_json_to_json.return_value = {"Name": "test"}

    result = DockerVolumeManager(client).results
    assert result["changed"] is changed
    if changed and not check_mode:
        client.delete_call.assert_called_once_with("/volumes/{0}", "test")
        client.post_json_to_json.assert_called_once()
    else:
        client.delete_call.assert_not_called()
        client.post_json_to_json.assert_not_called()
