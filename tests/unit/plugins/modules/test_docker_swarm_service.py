# Copyright (c) Ansible Project
# GNU General Public License v3.0+ (see LICENSES/GPL-3.0-or-later.txt or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

import typing as t

import pytest

from ansible_collections.community.docker.plugins.modules import (
    docker_swarm_service,
)

docker_errors = pytest.importorskip("docker.errors")
APIError = docker_errors.APIError


def test_retry_on_out_of_sequence_error(mocker: t.Any) -> None:
    run_mock = mocker.MagicMock(
        side_effect=APIError(
            message="",
            response=None,
            explanation="rpc error: code = Unknown desc = update out of sequence",
        )
    )
    mocker.patch("time.sleep")
    manager = docker_swarm_service.DockerServiceManager(client=None)  # type: ignore
    manager.run = run_mock  # type: ignore
    with pytest.raises(APIError):
        manager.run_safe()
    assert run_mock.call_count == 3


def test_no_retry_on_general_api_error(mocker: t.Any) -> None:
    run_mock = mocker.MagicMock(
        side_effect=APIError(message="", response=None, explanation="some error")
    )
    mocker.patch("time.sleep")
    manager = docker_swarm_service.DockerServiceManager(client=None)  # type: ignore
    manager.run = run_mock  # type: ignore
    with pytest.raises(APIError):
        manager.run_safe()
    assert run_mock.call_count == 1


def test_get_docker_environment(mocker: t.Any) -> None:
    env_file_result = {"TEST1": "A", "TEST2": "B", "TEST3": "C"}
    env_dict = {"TEST3": "CC", "TEST4": "D"}
    env_string = "TEST3=CC,TEST4=D"

    env_list = ["TEST3=CC", "TEST4=D"]
    expected_result = sorted(["TEST1=A", "TEST2=B", "TEST3=CC", "TEST4=D"])
    mocker.patch.object(
        docker_swarm_service, "parse_env_file", return_value=env_file_result
    )
    mocker.patch.object(
        docker_swarm_service,
        "format_environment",
        side_effect=lambda d: [f"{key}={value}" for key, value in d.items()],
    )
    # Test with env dict and file
    result = docker_swarm_service.get_docker_environment(
        env_dict, env_files=["dummypath"]
    )
    assert result == expected_result
    # Test with env list and file
    result = docker_swarm_service.get_docker_environment(
        env_list, env_files=["dummypath"]
    )
    assert result == expected_result
    # Test with env string and file
    result = docker_swarm_service.get_docker_environment(
        env_string, env_files=["dummypath"]
    )
    assert result == expected_result

    assert result == expected_result
    # Test with empty env
    result = docker_swarm_service.get_docker_environment([], env_files=None)
    assert result == []
    # Test with empty env_files
    result = docker_swarm_service.get_docker_environment(None, env_files=[])
    assert result == []


def test_get_nanoseconds_from_raw_option() -> None:
    value = docker_swarm_service.get_nanoseconds_from_raw_option("test", None)
    assert value is None

    value = docker_swarm_service.get_nanoseconds_from_raw_option("test", "1m30s535ms")
    assert value == 90535000000

    value = docker_swarm_service.get_nanoseconds_from_raw_option("test", 10000000000)
    assert value == 10000000000

    with pytest.raises(ValueError):
        docker_swarm_service.get_nanoseconds_from_raw_option("test", [])


def test_has_dict_changed() -> None:
    assert not docker_swarm_service.has_dict_changed(
        {"a": 1},
        {"a": 1},
    )
    assert not docker_swarm_service.has_dict_changed({"a": 1}, {"a": 1, "b": 2})
    assert docker_swarm_service.has_dict_changed({"a": 1}, {"a": 2, "b": 2})
    assert docker_swarm_service.has_dict_changed({"a": 1, "b": 1}, {"a": 1})
    assert not docker_swarm_service.has_dict_changed(None, {"a": 2, "b": 2})
    assert docker_swarm_service.has_dict_changed({}, {"a": 2, "b": 2})
    assert docker_swarm_service.has_dict_changed({"a": 1}, {})
    assert docker_swarm_service.has_dict_changed({"a": 1}, None)
    assert not docker_swarm_service.has_dict_changed({}, {})
    assert not docker_swarm_service.has_dict_changed(None, None)
    assert not docker_swarm_service.has_dict_changed({}, None)
    assert not docker_swarm_service.has_dict_changed(None, {})


def test_has_list_changed() -> None:
    # List comparisons without dictionaries
    # I could improve the indenting, but pycodestyle wants this instead
    assert not docker_swarm_service.has_list_changed(None, None)
    assert not docker_swarm_service.has_list_changed(None, [])
    assert not docker_swarm_service.has_list_changed(None, [1, 2])

    assert not docker_swarm_service.has_list_changed([], None)
    assert not docker_swarm_service.has_list_changed([], [])
    assert docker_swarm_service.has_list_changed([], [1, 2])

    assert docker_swarm_service.has_list_changed([1, 2], None)
    assert docker_swarm_service.has_list_changed([1, 2], [])

    assert docker_swarm_service.has_list_changed([1, 2, 3], [1, 2])
    assert docker_swarm_service.has_list_changed([1, 2], [1, 2, 3])

    # Check list sorting
    assert not docker_swarm_service.has_list_changed([1, 2], [2, 1])
    assert docker_swarm_service.has_list_changed([1, 2], [2, 1], sort_lists=False)

    # Check type matching
    assert docker_swarm_service.has_list_changed([None, 1], [2, 1])
    assert docker_swarm_service.has_list_changed([2, 1], [None, 1])
    assert docker_swarm_service.has_list_changed(
        ["command --with args"], ["command", "--with", "args"]
    )
    assert docker_swarm_service.has_list_changed(
        ["sleep", "3400"], ["sleep", "3600"], sort_lists=False
    )

    # List comparisons with dictionaries
    assert not docker_swarm_service.has_list_changed(
        [{"a": 1}], [{"a": 1}], sort_key="a"
    )

    assert not docker_swarm_service.has_list_changed(
        [{"a": 1}, {"a": 2}], [{"a": 1}, {"a": 2}], sort_key="a"
    )

    with pytest.raises(ValueError):
        docker_swarm_service.has_list_changed(
            [{"a": 1}, {"a": 2}], [{"a": 1}, {"a": 2}]
        )

    # List sort checking with sort key
    assert not docker_swarm_service.has_list_changed(
        [{"a": 1}, {"a": 2}], [{"a": 2}, {"a": 1}], sort_key="a"
    )
    assert docker_swarm_service.has_list_changed(
        [{"a": 1}, {"a": 2}], [{"a": 2}, {"a": 1}], sort_lists=False
    )

    assert docker_swarm_service.has_list_changed(
        [{"a": 1}, {"a": 2}, {"a": 3}], [{"a": 2}, {"a": 1}], sort_key="a"
    )
    assert docker_swarm_service.has_list_changed(
        [{"a": 1}, {"a": 2}], [{"a": 1}, {"a": 2}, {"a": 3}], sort_lists=False
    )

    # Additional dictionary elements
    assert not docker_swarm_service.has_list_changed(
        [
            {"src": 1, "dst": 2},
            {"src": 1, "dst": 2, "protocol": "udp"},
        ],
        [
            {"src": 1, "dst": 2, "protocol": "tcp"},
            {"src": 1, "dst": 2, "protocol": "udp"},
        ],
        sort_key="dst",
    )
    assert not docker_swarm_service.has_list_changed(
        [
            {"src": 1, "dst": 2, "protocol": "udp"},
            {"src": 1, "dst": 3, "protocol": "tcp"},
        ],
        [
            {"src": 1, "dst": 2, "protocol": "udp"},
            {"src": 1, "dst": 3, "protocol": "tcp"},
        ],
        sort_key="dst",
    )
    assert docker_swarm_service.has_list_changed(
        [
            {"src": 1, "dst": 2, "protocol": "udp"},
            {"src": 1, "dst": 2},
            {"src": 3, "dst": 4},
        ],
        [
            {"src": 1, "dst": 3, "protocol": "udp"},
            {"src": 1, "dst": 2, "protocol": "tcp"},
            {"src": 3, "dst": 4, "protocol": "tcp"},
        ],
        sort_key="dst",
    )
    assert docker_swarm_service.has_list_changed(
        [
            {"src": 1, "dst": 3, "protocol": "tcp"},
            {"src": 1, "dst": 2, "protocol": "udp"},
        ],
        [
            {"src": 1, "dst": 2, "protocol": "tcp"},
            {"src": 1, "dst": 2, "protocol": "udp"},
        ],
        sort_key="dst",
    )
    assert docker_swarm_service.has_list_changed(
        [
            {"src": 1, "dst": 2, "protocol": "udp"},
            {"src": 1, "dst": 2, "protocol": "tcp", "extra": {"test": "foo"}},
        ],
        [
            {"src": 1, "dst": 2, "protocol": "udp"},
            {"src": 1, "dst": 2, "protocol": "tcp"},
        ],
        sort_key="dst",
    )
    assert not docker_swarm_service.has_list_changed(
        [{"id": "123", "aliases": []}], [{"id": "123"}], sort_key="id"
    )


def test_have_networks_changed() -> None:
    assert not docker_swarm_service.have_networks_changed(None, None)

    assert not docker_swarm_service.have_networks_changed([], None)

    assert not docker_swarm_service.have_networks_changed([{"id": 1}], [{"id": 1}])

    assert docker_swarm_service.have_networks_changed(
        [{"id": 1}], [{"id": 1}, {"id": 2}]
    )

    assert not docker_swarm_service.have_networks_changed(
        [{"id": 1}, {"id": 2}], [{"id": 1}, {"id": 2}]
    )

    assert not docker_swarm_service.have_networks_changed(
        [{"id": 1}, {"id": 2}], [{"id": 2}, {"id": 1}]
    )

    assert not docker_swarm_service.have_networks_changed(
        [{"id": 1}, {"id": 2, "aliases": []}], [{"id": 1}, {"id": 2}]
    )

    assert docker_swarm_service.have_networks_changed(
        [{"id": 1}, {"id": 2, "aliases": ["alias1"]}], [{"id": 1}, {"id": 2}]
    )

    assert docker_swarm_service.have_networks_changed(
        [{"id": 1}, {"id": 2, "aliases": ["alias1", "alias2"]}],
        [{"id": 1}, {"id": 2, "aliases": ["alias1"]}],
    )

    assert not docker_swarm_service.have_networks_changed(
        [{"id": 1}, {"id": 2, "aliases": ["alias1", "alias2"]}],
        [{"id": 1}, {"id": 2, "aliases": ["alias1", "alias2"]}],
    )

    assert not docker_swarm_service.have_networks_changed(
        [{"id": 1}, {"id": 2, "aliases": ["alias1", "alias2"]}],
        [{"id": 1}, {"id": 2, "aliases": ["alias2", "alias1"]}],
    )

    assert not docker_swarm_service.have_networks_changed(
        [{"id": 1, "options": {}}, {"id": 2, "aliases": ["alias1", "alias2"]}],
        [{"id": 1}, {"id": 2, "aliases": ["alias2", "alias1"]}],
    )

    assert not docker_swarm_service.have_networks_changed(
        [
            {"id": 1, "options": {"option1": "value1"}},
            {"id": 2, "aliases": ["alias1", "alias2"]},
        ],
        [
            {"id": 1, "options": {"option1": "value1"}},
            {"id": 2, "aliases": ["alias2", "alias1"]},
        ],
    )

    assert docker_swarm_service.have_networks_changed(
        [
            {"id": 1, "options": {"option1": "value1"}},
            {"id": 2, "aliases": ["alias1", "alias2"]},
        ],
        [
            {"id": 1, "options": {"option1": "value2"}},
            {"id": 2, "aliases": ["alias2", "alias1"]},
        ],
    )


def test_get_docker_networks() -> None:
    network_names = [
        "network_1",
        "network_2",
        "network_3",
        "network_4",
    ]
    networks: list[str | dict[str, t.Any]] = [
        network_names[0],
        {"name": network_names[1]},
        {"name": network_names[2], "aliases": ["networkalias1"]},
        {
            "name": network_names[3],
            "aliases": ["networkalias2"],
            "options": {"foo": "bar"},
        },
    ]
    network_ids = {
        network_names[0]: "1",
        network_names[1]: "2",
        network_names[2]: "3",
        network_names[3]: "4",
    }
    parsed_networks = docker_swarm_service.get_docker_networks(networks, network_ids)
    assert len(parsed_networks) == 4
    for i, network in enumerate(parsed_networks):
        assert "name" not in network
        assert "id" in network
        expected_name = network_names[i]
        assert network["id"] == network_ids[expected_name]
        if i == 2:
            assert network["aliases"] == ["networkalias1"]
        if i == 3:
            assert network["aliases"] == ["networkalias2"]
        if i == 3:
            assert "foo" in network["options"]
    # Test missing name
    with pytest.raises(TypeError):
        docker_swarm_service.get_docker_networks([{"invalid": "err"}], {"err": "x"})
    # test for invalid aliases type
    with pytest.raises(TypeError):
        docker_swarm_service.get_docker_networks(
            [{"name": "test", "aliases": 1}], {"test": "x"}
        )
    # Test invalid aliases elements
    with pytest.raises(TypeError):
        docker_swarm_service.get_docker_networks(
            [{"name": "test", "aliases": [1]}], {"test": "x"}
        )
    # Test for invalid options type
    with pytest.raises(TypeError):
        docker_swarm_service.get_docker_networks(
            [{"name": "test", "options": 1}], {"test": "x"}
        )
    # Test for non existing networks
    with pytest.raises(ValueError):
        docker_swarm_service.get_docker_networks(
            [{"name": "idontexist"}], {"test": "x"}
        )
    # Test empty values
    assert docker_swarm_service.get_docker_networks([], {}) == []
    assert docker_swarm_service.get_docker_networks(None, {}) is None
    # Test invalid options
    with pytest.raises(TypeError):
        docker_swarm_service.get_docker_networks(
            [{"name": "test", "nonexisting_option": "foo"}], {"test": "1"}
        )


def _create_network_client(
    mocker: t.Any,
    networks: list[t.Any] | None,
    swarm_networks: dict[str, dict[str, str]],
) -> t.Any:
    def inspect_network(name: str, scope: str | None = None) -> dict[str, str]:
        assert scope == "swarm"
        if name not in swarm_networks:
            raise docker_errors.NotFound("not found")
        return swarm_networks[name]

    client = mocker.MagicMock()
    client.docker_py_version = docker_swarm_service.LooseVersion("7.1.0")
    client.docker_api_version = docker_swarm_service.LooseVersion("1.45")
    client.module.params = {"networks": networks}
    client.networks.return_value = [
        {"Name": "host", "Id": "local_host_id", "Scope": "local"},
        {"Name": "none", "Id": "local_none_id", "Scope": "local"},
        {"Name": "overlay_net", "Id": "overlay_id", "Scope": "swarm"},
    ]
    client.inspect_network.side_effect = inspect_network
    return client


def test_get_networks_names_ids_uses_swarm_scoped_predefined_network(
    mocker: t.Any,
) -> None:
    client = _create_network_client(
        mocker,
        ["host", {"name": "overlay_net"}],
        {"host": {"Name": "host", "Id": "swarm_host_id", "Scope": "swarm"}},
    )
    manager = docker_swarm_service.DockerServiceManager(client=client)
    network_ids = manager.get_networks_names_ids()
    assert network_ids["host"] == "swarm_host_id"
    assert network_ids["overlay_net"] == "overlay_id"
    client.inspect_network.assert_called_once_with("host", scope="swarm")


def test_get_networks_names_ids_without_swarm_scoped_network(mocker: t.Any) -> None:
    client = _create_network_client(mocker, [{"name": "none"}], {})
    manager = docker_swarm_service.DockerServiceManager(client=client)
    assert manager.get_networks_names_ids()["none"] == "local_none_id"


def test_get_networks_names_ids_no_lookup_when_not_requested(mocker: t.Any) -> None:
    client = _create_network_client(mocker, None, {})
    manager = docker_swarm_service.DockerServiceManager(client=client)
    assert manager.get_networks_names_ids()["host"] == "local_host_id"
    client.inspect_network.assert_not_called()


def test_get_networks_names_ids_skips_invalid_network_entries(
    mocker: t.Any,
) -> None:
    client = _create_network_client(mocker, [[1, 2, 3], {"foo": "bar"}], {})
    manager = docker_swarm_service.DockerServiceManager(client=client)
    assert manager.get_networks_names_ids()["host"] == "local_host_id"
    client.inspect_network.assert_not_called()


def test_combine_command_args() -> None:
    """command + args combine into a single argv list for CLI-compatible mode."""
    combine = docker_swarm_service._combine_command_args
    assert combine(None, None) is None
    assert combine(["sleep"], ["3600"]) == ["sleep", "3600"]
    # Flag-style command alone (issue #1044 / #212)
    assert combine(["-config.file=/etc/loki/loki-config.yaml"], None) == [
        "-config.file=/etc/loki/loki-config.yaml"
    ]
    assert combine(None, ["--path.rootfs=/host"]) == ["--path.rootfs=/host"]
    assert combine(["prometheus"], ["--config.file=a.yml"]) == [
        "prometheus",
        "--config.file=a.yml",
    ]


def _make_service(
    command: list[str] | None = None,
    args: list[str] | None = None,
    command_as_args: bool = False,
) -> docker_swarm_service.DockerService:
    svc = docker_swarm_service.DockerService(
        docker_swarm_service.LooseVersion("1.40"),
        docker_swarm_service.LooseVersion("5.0.0"),
    )
    svc.image = "alpine:latest"
    svc.command = command
    svc.args = args
    svc.command_as_args = command_as_args
    return svc


def test_build_container_spec_legacy_command_mapping(mocker: t.Any) -> None:
    """Default command_as_args=false keeps historical Command/Args split."""
    captured: dict[str, t.Any] = {}

    class FakeContainerSpec:
        def __init__(self, image: str, **kwargs: t.Any) -> None:
            captured["image"] = image
            captured.update(kwargs)

    mocker.patch.object(docker_swarm_service.types, "ContainerSpec", FakeContainerSpec)

    svc = _make_service(command=["sleep"], args=["3600"], command_as_args=False)
    svc.build_container_spec()
    assert captured.get("command") == ["sleep"]
    assert captured.get("args") == ["3600"]


def test_build_container_spec_command_as_args(mocker: t.Any) -> None:
    """command_as_args=true maps command+args to ContainerSpec.Args only."""
    captured: dict[str, t.Any] = {}

    class FakeContainerSpec:
        def __init__(self, image: str, **kwargs: t.Any) -> None:
            captured["image"] = image
            captured.update(kwargs)

    mocker.patch.object(docker_swarm_service.types, "ContainerSpec", FakeContainerSpec)

    svc = _make_service(
        command=["-config.file=/etc/loki/loki-config.yaml"],
        args=None,
        command_as_args=True,
    )
    svc.build_container_spec()
    assert "command" not in captured
    assert captured.get("args") == ["-config.file=/etc/loki/loki-config.yaml"]

    captured.clear()
    svc = _make_service(command=["sleep"], args=["3600"], command_as_args=True)
    svc.build_container_spec()
    assert "command" not in captured
    assert captured.get("args") == ["sleep", "3600"]
