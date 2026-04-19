"""Unit tests for FlagRot GitHub extraction behavior."""

from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from services.github_client import GithubPullRequestError, GithubSearchError, create_pull_request, search_and_extract_files


def test_search_and_extract_files_uses_mock_when_token_missing(monkeypatch):
    monkeypatch.setattr("services.github_client.USE_MOCKS", False)
    monkeypatch.setattr("services.github_client.GITHUB_TOKEN", "")
    monkeypatch.setattr("services.github_client.GITHUB_TARGET_REPO", "mock-org/flagrot-demo")

    files = search_and_extract_files("enable_new_checkout")

    assert len(files) == 1
    assert files[0]["file_path"] == "src/checkout.py"
    assert "if enable_new_checkout:" in files[0]["content"]


def test_search_and_extract_files_raises_friendly_rate_limit_error(monkeypatch):
    class FakeRateLimitExceededException(Exception):
        pass

    class FakeGithubException(Exception):
        def __init__(self, data):
            self.data = data

    class FakeGithubClient:
        def get_repo(self, repo_name):
            return object()

        def search_code(self, query, repo):
            raise FakeRateLimitExceededException("rate limit")

        def close(self):
            return None

    monkeypatch.setattr("services.github_client.USE_MOCKS", False)
    monkeypatch.setattr("services.github_client.GITHUB_TOKEN", "token")
    monkeypatch.setattr("services.github_client.GITHUB_TARGET_REPO", "mock-org/flagrot-demo")
    monkeypatch.setitem(sys.modules, "github", type("GithubModule", (), {
        "GithubException": FakeGithubException,
        "RateLimitExceededException": FakeRateLimitExceededException,
    }))
    monkeypatch.setattr("services.github_client._build_github_client", lambda: FakeGithubClient())

    try:
        search_and_extract_files("enable_new_checkout")
        assert False, "Expected GithubSearchError"
    except GithubSearchError as exc:
        assert "rate limit exceeded" in str(exc).lower()


def test_create_pull_request_uses_mock_fallback(monkeypatch):
    monkeypatch.setattr("services.github_client.USE_MOCKS", True)

    pr_url = create_pull_request(
        file_path="src/checkout.py",
        new_content="print('new-checkout')\n",
        flag_key="enable_new_checkout",
        pr_summary="Removed the stale flag path. Kept the always-on path.",
        confidence_score=95,
    )

    assert pr_url == "https://github.com/mock/repo/pull/1"
