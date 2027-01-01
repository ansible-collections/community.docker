# Copyright (c) Ansible Project
# GNU General Public License v3.0+ (see LICENSES/GPL-3.0-or-later.txt or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

"""Unit tests for docker_stack."""

from __future__ import annotations

import typing as t
from unittest import mock

import pytest

from ansible_collections.community.docker.plugins.modules import docker_stack


@pytest.mark.parametrize(
    "differences,expected_changed",
    [
        ({}, False),
        ({"web": {"UpdatedAt": "now", "Version": {"Index": 2}}}, False),
        (
            {
                "web": {"UpdatedAt": "now", "Version": {"Index": 2}},
                "db": {"UpdatedAt": "now", "Version": {"Index": 3}},
            },
            False,
        ),
        (
            {
                "web": {"UpdatedAt": "now", "Version": {"Index": 2}},
                "db": {"UpdatedAt": "now", "Spec": {"Name": "db"}},
            },
            True,
        ),
    ],
)
def test_present_ignores_metadata_updates(
    differences: dict[str, t.Any], expected_changed: bool
) -> None:
    client = mock.MagicMock()
    client.module.params = {
        "state": "present",
        "compose": ["compose.yml"],
        "name": "test",
        "absent_retries": 0,
        "absent_retries_interval": 1,
    }
    with (
        mock.patch.object(
            docker_stack, "AnsibleModuleDockerClient", return_value=client
        ),
        mock.patch.object(docker_stack, "HAS_JSONDIFF", True),
        mock.patch.object(docker_stack, "HAS_YAML", True),
        mock.patch.object(docker_stack, "docker_stack_inspect", return_value={}),
        mock.patch.object(
            docker_stack, "docker_stack_deploy", return_value=(0, "", "")
        ),
        mock.patch.object(
            docker_stack, "json_diff", return_value=differences, create=True
        ),
    ):
        docker_stack.main()

    client.module.exit_json.assert_called_once()
    assert client.module.exit_json.call_args.kwargs["changed"] is expected_changed
