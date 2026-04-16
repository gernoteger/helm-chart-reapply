import json
from unittest.mock import patch

import pytest

from reapply import get_current_revision, get_releases, helm_cmd, is_excluded, is_included, rollback
from tests.conftest import helm_side_effect, make_result


class TestHelmCmd:
    def test_no_context(self):
        result = helm_cmd(["list", "-o", "json"], None)
        assert result == ["helm", "list", "-o", "json"]

    def test_with_context(self):
        result = helm_cmd(["list", "-o", "json"], "my-cluster")
        assert result == ["helm", "--kube-context", "my-cluster", "list", "-o", "json"]


class TestGetReleases:
    def test_multiple_namespaces(self, releases):
        releases_json = json.dumps([
            {"name": r["name"], "namespace": r["namespace"]} for r in releases
        ])
        with patch("reapply.run", return_value=make_result(stdout=releases_json)):
            result = get_releases(None)
        expected = [(r["namespace"], r["name"]) for r in releases]
        assert result == expected

    def test_with_context(self):
        releases_json = json.dumps([{"name": "app", "namespace": "default"}])
        with patch("reapply.run", return_value=make_result(stdout=releases_json)) as mock_run:
            get_releases("my-cluster")
        cmd = mock_run.call_args[0][0]
        assert "--kube-context" in cmd
        assert "my-cluster" in cmd

    def test_empty_list(self):
        with patch("reapply.run", return_value=make_result(stdout="[]")):
            result = get_releases(None)
        assert result == []

    def test_empty_string_output(self):
        with patch("reapply.run", return_value=make_result(stdout="")):
            result = get_releases(None)
        assert result == []

    def test_helm_error_exits(self):
        with patch("reapply.run", return_value=make_result(stderr="helm error", returncode=1)):
            with pytest.raises(SystemExit):
                get_releases(None)


class TestGetCurrentRevision:
    def test_single_revision(self):
        history = [{"revision": 1, "status": "deployed"}]
        with patch("reapply.run", return_value=make_result(stdout=json.dumps(history))):
            result = get_current_revision("ns", "release", None)
        assert result == "1"

    def test_with_context(self):
        history = [{"revision": 1, "status": "deployed"}]
        with patch("reapply.run", return_value=make_result(stdout=json.dumps(history))) as mock_run:
            get_current_revision("ns", "release", "my-cluster")
        cmd = mock_run.call_args[0][0]
        assert "--kube-context" in cmd
        assert "my-cluster" in cmd

    def test_latest_of_multiple(self):
        history = [
            {"revision": 1, "status": "superseded"},
            {"revision": 2, "status": "superseded"},
            {"revision": 5, "status": "deployed"},
        ]
        with patch("reapply.run", return_value=make_result(stdout=json.dumps(history))):
            result = get_current_revision("ns", "release", None)
        assert result == "5"

    def test_empty_history(self):
        with patch("reapply.run", return_value=make_result(stdout="[]")):
            result = get_current_revision("ns", "release", None)
        assert result is None

    def test_helm_error(self):
        with patch("reapply.run", return_value=make_result(stderr="not found", returncode=1)):
            result = get_current_revision("ns", "release", None)
        assert result is None


class TestRollback:
    def test_success(self):
        with patch("reapply.run", return_value=make_result(stdout="")):
            result = rollback("ns", "release", "3", None)
        assert result is True

    def test_with_context(self):
        with patch("reapply.run", return_value=make_result(stdout="")) as mock_run:
            rollback("ns", "release", "3", "my-cluster")
        cmd = mock_run.call_args[0][0]
        assert "--kube-context" in cmd
        assert "my-cluster" in cmd

    def test_failure(self):
        with patch("reapply.run", return_value=make_result(stderr="error", returncode=1)):
            result = rollback("ns", "release", "3", None)
        assert result is False


class TestMain:
    def test_no_releases(self, capsys):
        with patch("reapply.run") as mock_run, patch("sys.argv", ["reapply.py"]):
            mock_run.return_value = make_result(stdout="[]")
            from reapply import main
            main()
        captured = capsys.readouterr()
        assert "No Helm releases found" in captured.out

    def test_all_succeed(self, capsys, helm_mock):
        with patch("reapply.run", side_effect=helm_mock), patch("sys.argv", ["reapply.py"]):
            from reapply import main
            main()

        captured = capsys.readouterr()
        assert "3 succeeded" in captured.out
        assert "0 failed" in captured.out

    def test_dry_run(self, capsys, helm_mock):
        with patch("reapply.run", side_effect=helm_mock), patch("sys.argv", ["reapply.py", "-t"]):
            from reapply import main
            main()

        captured = capsys.readouterr()
        assert "WOULD rollback to revision" in captured.out
        assert "3 release(s) would be rolled back" in captured.out

    def test_with_context(self, capsys, helm_mock):
        with patch("reapply.run", side_effect=helm_mock), patch("sys.argv", ["reapply.py", "-c", "my-cluster"]):
            from reapply import main
            main()

        captured = capsys.readouterr()
        assert "3 succeeded" in captured.out

    def test_exclude_single_namespace(self, capsys, helm_mock):
        with patch("reapply.run", side_effect=helm_mock), patch("sys.argv", ["reapply.py", "-e", "^ingress$"]):
            from reapply import main
            main()

        captured = capsys.readouterr()
        assert "1 excluded" in captured.out
        assert "2 succeeded" in captured.out

    def test_exclude_multiple_namespaces(self, capsys, helm_mock):
        with patch("reapply.run", side_effect=helm_mock), patch("sys.argv", ["reapply.py", "-e", "^ingress$", "-e", "^monitoring$"]):
            from reapply import main
            main()

        captured = capsys.readouterr()
        assert "2 excluded" in captured.out
        assert "1 succeeded" in captured.out

    def test_exclude_regex_pattern(self, capsys, helm_mock):
        with patch("reapply.run", side_effect=helm_mock), patch("sys.argv", ["reapply.py", "-e", "^(ingress|monitoring)$"]):
            from reapply import main
            main()

        captured = capsys.readouterr()
        assert "2 excluded" in captured.out
        assert "1 succeeded" in captured.out

    def test_exclude_all(self, capsys, helm_mock):
        with patch("reapply.run", side_effect=helm_mock), patch("sys.argv", ["reapply.py", "-e", ".*"]):
            from reapply import main
            main()

        captured = capsys.readouterr()
        assert "3 excluded" in captured.out
        assert "0 succeeded" in captured.out

    def test_exclude_with_dry_run(self, capsys, helm_mock):
        with patch("reapply.run", side_effect=helm_mock), patch("sys.argv", ["reapply.py", "-t", "-e", "^ingress$"]):
            from reapply import main
            main()

        captured = capsys.readouterr()
        assert "1 excluded" in captured.out
        assert "2 release(s) would be rolled back" in captured.out

    def test_include_single_namespace(self, capsys, helm_mock):
        with patch("reapply.run", side_effect=helm_mock), patch("sys.argv", ["reapply.py", "-i", "^ingress$"]):
            from reapply import main
            main()

        captured = capsys.readouterr()
        assert "2 not included" in captured.out
        assert "1 succeeded" in captured.out

    def test_include_multiple_namespaces(self, capsys, helm_mock):
        with patch("reapply.run", side_effect=helm_mock), patch("sys.argv", ["reapply.py", "-i", "^ingress$", "-i", "^monitoring$"]):
            from reapply import main
            main()

        captured = capsys.readouterr()
        assert "1 not included" in captured.out
        assert "2 succeeded" in captured.out

    def test_include_regex_alternation(self, capsys, helm_mock):
        with patch("reapply.run", side_effect=helm_mock), patch("sys.argv", ["reapply.py", "-i", "^(ingress|monitoring)$"]):
            from reapply import main
            main()

        captured = capsys.readouterr()
        assert "1 not included" in captured.out
        assert "2 succeeded" in captured.out

    def test_include_none(self, capsys, helm_mock):
        with patch("reapply.run", side_effect=helm_mock), patch("sys.argv", ["reapply.py", "-i", "^nonexistent$"]):
            from reapply import main
            main()

        captured = capsys.readouterr()
        assert "3 not included" in captured.out
        assert "0 succeeded" in captured.out

    def test_exclude_overrides_include(self, capsys, helm_mock):
        with patch("reapply.run", side_effect=helm_mock), patch("sys.argv", ["reapply.py", "-i", ".*", "-e", "^ingress$"]):
            from reapply import main
            main()

        captured = capsys.readouterr()
        assert "1 excluded" in captured.out
        assert "0 not included" in captured.out
        assert "2 succeeded" in captured.out

    def test_include_with_dry_run(self, capsys, helm_mock):
        with patch("reapply.run", side_effect=helm_mock), patch("sys.argv", ["reapply.py", "-t", "-i", "^default$"]):
            from reapply import main
            main()

        captured = capsys.readouterr()
        assert "2 not included" in captured.out
        assert "1 release(s) would be rolled back" in captured.out


class TestIsExcluded:
    def test_exact_match(self):
        assert is_excluded("kube-system", ["^kube-system$"]) is True

    def test_partial_match(self):
        assert is_excluded("kube-system", ["kube"]) is True

    def test_no_match(self):
        assert is_excluded("default", ["^kube-"]) is False

    def test_multiple_patterns(self):
        assert is_excluded("monitoring", ["^kube-", "^monitoring$"]) is True

    def test_empty_patterns(self):
        assert is_excluded("default", []) is False

    def test_regex_special_chars(self):
        assert is_excluded("app-v1", ["^app-v\\d$"]) is True


class TestIsIncluded:
    def test_exact_match(self):
        assert is_included("kube-system", ["^kube-system$"]) is True

    def test_partial_match(self):
        assert is_included("kube-system", ["kube"]) is True

    def test_no_match(self):
        assert is_included("default", ["^kube-"]) is False

    def test_multiple_patterns(self):
        assert is_included("monitoring", ["^kube-", "^monitoring$"]) is True

    def test_empty_patterns(self):
        assert is_included("default", []) is True

    def test_regex_special_chars(self):
        assert is_included("app-v1", ["^app-v\\d$"]) is True
