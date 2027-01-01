#!/usr/bin/python
#
# Copyright 2016 Red Hat | Ansible
# Copyright (c) 2026, Amirhosein Shaerpour (shaerpourr@gmail.com)
# GNU General Public License v3.0+ (see LICENSES/GPL-3.0-or-later.txt or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r"""
module: docker_containers_info

short_description: Retrieves facts about docker containers

version_added: 5.5.0

description:
  - Retrieves facts about all docker containers in remote host.
  - Essentially returns the output of C(docker inspect <name>), similar to what M(community.docker.docker_container) returns
    for a non-absent container.
extends_documentation_fragment:
  - community.docker._docker.api_documentation
  - community.docker._attributes
  - community.docker._attributes.actiongroup_docker
  - community.docker._attributes.info_module
  - community.docker._attributes.idempotent_not_modify_state

author:
  - "Amirhosein Shaerpour (@shaerpour)"

options:
  all:
    description:
      - Return all containers. By default, only running containers are shown.
    type: bool
    required: false

  filters:
    description:
      - Filters to apply to the container list.
      - Each key represents a Docker Engine API filter.
      - Each value can be a string or a list of strings.
      - Multiple filters and values are supported.
      - Common filters include C(status), C(name),
        C(label), C(ancestor), C(health), and C(network).
      - Supported filters depend on the Docker Engine API version.
      - Filter names, values, and matching semantics are
        determined by the Docker daemon.
      - See U(https://docs.docker.com/reference/api/engine/)
        for the complete list of supported filters.
    type: dict
    required: false

requirements:
  - "Docker API >= 1.25"
"""

EXAMPLES = r"""
---
- name: Get info of all containers
  community.docker.docker_containers_info:
  register: all

- name: Print information about container
  ansible.builtin.debug:
    var: all.containers

- name: Filter exited containers
  community.docker.docker_containers_info:
    all: true
    filters:
      status: exited
  register: exited_containers

- name: Print exited containers info
  ansible.builtin.debug:
    var: exited_containers
"""

RETURN = r"""
containers:
  description:
    - List of all containers facts in remote host.
  returned: always
  type: list
  elements: dict
  contains:
    container:
      description:
        - Facts representing the current state of the container. Matches the docker inspection output.
        - Will be V(none) if container does not exist.
      returned: always
      type: dict
      sample: '{ "AppArmorProfile": "", "Args": [], "Config": { "AttachStderr": false, "AttachStdin": false, "AttachStdout": false,
        "Cmd": [ "/usr/bin/supervisord" ], "Domainname": "", "Entrypoint": null, "Env": [ "PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
        ], "ExposedPorts": { "443/tcp": {}, "80/tcp": {} }, "Hostname": "8e47bf643eb9", "Image": "lnmp_nginx:v1", "Labels": {},
        "OnBuild": null, "OpenStdin": false, "StdinOnce": false, "Tty": false, "User": "", "Volumes": { "/tmp/lnmp/nginx-sites/logs/":
        {} }, ... }'
"""

import json
import traceback

from ansible_collections.community.docker.plugins.module_utils._api.errors import (
    DockerException,
)
from ansible_collections.community.docker.plugins.module_utils._common_api import (
    AnsibleDockerClient,
    RequestException,
)


def normalize_filters(module: AnsibleDockerClient, filters: dict) -> dict:
    normalized = {}

    for key, values in filters.items():
        if not isinstance(key, str):
            module.module.fail_json(msg="Filter names must be non-empty strings.")

        if isinstance(values, str):
            values = [values]

        if not isinstance(values, list):
            module.module.fail_json(
                msg=f"Filter '{key}' must be a string or a list of strings."
            )

        if not all(isinstance(value, str) for value in values):
            module.module.fail_json(msg=f"Filter '{key}' must contain only strings.")

        if not values:
            module.module.fail_json(msg=f"Filter '{key}' must not be empty.")

        normalized[key] = values
    return normalized


def main() -> None:
    argument_spec = {
        "all": {"type": "bool", "required": False},
        "filters": {"type": "dict", "required": False},
    }

    client = AnsibleDockerClient(
        argument_spec=argument_spec,
        supports_check_mode=True,
    )

    params = {}
    filters: dict = client.module.params["filters"]
    all_containers: bool = client.module.params["all"]

    if filters:
        filters = normalize_filters(client, client.module.params["filters"])
        params.update({"filters": json.dumps(filters)})
    if all_containers:
        params.update({"all": f"{all_containers}"})

    try:
        containers = client.get_containers(params)

        client.module.exit_json(
            changed=False,
            containers=containers,
        )
    except DockerException as e:
        client.fail(
            f"An unexpected Docker error occurred: {e}",
            exception=traceback.format_exc(),
        )
    except RequestException as e:
        client.fail(
            f"An unexpected requests error occurred when trying to talk to the Docker daemon: {e}",
            exception=traceback.format_exc(),
        )


if __name__ == "__main__":
    main()
