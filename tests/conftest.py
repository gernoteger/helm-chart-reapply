import json
from pathlib import Path
from subprocess import CompletedProcess

import pytest
import yaml

FIXTURES_DIR = Path(__file__).parent / "fixtures"
RELEASES_FILE = FIXTURES_DIR / "releases.yaml"
TEMPLATE_FILE = FIXTURES_DIR / "releases.yaml.template"


def load_releases():
    source = RELEASES_FILE if RELEASES_FILE.exists() else TEMPLATE_FILE
    with open(source) as f:
        data = yaml.safe_load(f)
    return data.get("releases", [])


def make_result(stdout="", stderr="", returncode=0):
    return CompletedProcess(args=[], returncode=returncode, stdout=stdout, stderr=stderr)


def helm_side_effect(releases=None):
    if releases is None:
        releases = load_releases()

    def _side_effect(cmd):
        if "list" in cmd and "--all-namespaces" in cmd:
            return make_result(stdout=json.dumps([
                {"name": r["name"], "namespace": r["namespace"]} for r in releases
            ]))
        elif "history" in cmd:
            name = cmd[cmd.index("history") + 1]
            match = next((r for r in releases if r["name"] == name), None)
            if match:
                return make_result(stdout=json.dumps([
                    {"revision": match["revision"], "status": "deployed"}
                ]))
            return make_result(stdout="[]")
        elif "rollback" in cmd:
            return make_result(stdout="")
        return make_result()

    return _side_effect


@pytest.fixture
def releases():
    return load_releases()


@pytest.fixture
def helm_mock(releases):
    return helm_side_effect(releases)
