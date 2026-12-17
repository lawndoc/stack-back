"""Unit tests for the mounts of the backup process container"""

from unittest import mock
import pytest

from restic_compose_backup import cli
from restic_compose_backup.config import config
from restic_compose_backup.containers import RunningContainers
from . import fixtures
from .conftest import BaseTestCase

pytestmark = pytest.mark.unit

list_containers_func = "restic_compose_backup.utils.list_containers"
run_func = "restic_compose_backup.cli.backup_runner.run"


class BackupContainerMountTests(BaseTestCase):
    """Tests for mounting the docker socket into the backup container"""

    def test_docker_socket_mount_survives_duplicate_source(self):
        """Another container mounting the same socket must not replace ours"""
        containers = self.createContainers()
        containers[0]["image"] = "ghcr.io/lawndoc/stack-back:latest"
        containers[0]["mounts"] = [
            {
                "Source": "/var/run/docker.sock",
                "Destination": "/tmp/docker.sock",
                "Type": "bind",
            }
        ]
        containers += [
            {
                "service": "socket-proxy",
                "labels": {"stack-back.volumes": True},
                "mounts": [
                    {
                        "Source": "/var/run/docker.sock",
                        "Destination": "/var/run/docker.sock",
                        "Type": "bind",
                    }
                ],
            }
        ]
        with (
            mock.patch(
                list_containers_func, fixtures.containers(containers=containers)
            ),
            mock.patch(run_func, return_value=0) as run,
        ):
            cnt = RunningContainers()
            cli.backup(config, cnt)
        volumes = run.call_args.kwargs["volumes"]
        self.assertIn("/var/run/docker.sock:/tmp/docker.sock:rw", volumes)
        self.assertIn(
            "/var/run/docker.sock:/volumes/socket-proxy/var/run/docker.sock:ro",
            volumes,
        )
