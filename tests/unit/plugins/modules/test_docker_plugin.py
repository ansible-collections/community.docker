# Copyright (c) Ansible Project
# GNU General Public License v3.0+ (see LICENSES/GPL-3.0-or-later.txt or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

"""Unit tests for docker_plugin."""

from __future__ import annotations

import typing as t
from types import SimpleNamespace

import pytest

from ansible_collections.community.docker.plugins.modules.docker_plugin import (
    DockerPluginManager,
    TaskParameters,
)


def _create_manager(
    plugin_options: dict[str, t.Any], env: list[str]
) -> DockerPluginManager:
    manager = DockerPluginManager.__new__(DockerPluginManager)
    manager.parameters = t.cast(
        TaskParameters, SimpleNamespace(plugin_options=plugin_options)
    )
    manager.existing_plugin = {"Settings": {"Env": env}}
    return manager


@pytest.mark.parametrize(
    "plugin_options, env",
    [
        ({"DEBUG": "1"}, ["DEBUG=1"]),
        ({"DEBUG": 1}, ["DEBUG=1"]),
        ({"DEBUG": True}, ["DEBUG=True"]),
        ({"DEBUG": False}, ["DEBUG=False"]),
        ({"DEBUG": 0}, ["DEBUG=0"]),
        ({"DEBUG": ""}, ["DEBUG="]),
        ({"DEBUG": None}, ["DEBUG="]),
        ({"DEBUG": "a=b"}, ["DEBUG=a=b", "OTHER=x"]),
    ],
)
def test_has_different_config_no_change(
    plugin_options: dict[str, t.Any], env: list[str]
) -> None:
    manager = _create_manager(plugin_options, env)
    assert manager.has_different_config().empty


@pytest.mark.parametrize(
    "plugin_options, env",
    [
        ({"DEBUG": "1"}, ["DEBUG=0"]),
        ({"DEBUG": True}, ["DEBUG=False"]),
        ({"DEBUG": ""}, ["DEBUG=1"]),
        ({"DEBUG": None}, ["DEBUG=1"]),
        ({"DEBUG": "1"}, ["OTHER=1"]),
        ({"DEBUG": ""}, ["OTHER=1"]),
    ],
)
def test_has_different_config_change(
    plugin_options: dict[str, t.Any], env: list[str]
) -> None:
    manager = _create_manager(plugin_options, env)
    assert not manager.has_different_config().empty
