"""GitHub client utilities for mock and real repository code extraction."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Dict, List, Optional

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(ROOT_DIR / "backend" / ".env")

logger = logging.getLogger(__name__)

USE_MOCKS = os.environ.get("USE_MOCKS", "True").lower() == "true"
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
GITHUB_TARGET_REPO = os.environ.get("GITHUB_TARGET_REPO", "").strip()

_MOCK_FILE_PATHS: Dict[str, str] = {
    "enable_new_checkout": "src/checkout.py",
}

_MOCK_SOURCE_BY_FLAG: Dict[str, str] = {
    "enable_new_checkout": """def render_checkout(enable_new_checkout: bool) -> str:
    if enable_new_checkout:
        checkout_version = "new-checkout"
        return f"Serving {checkout_version}"
    else:
        checkout_version = "legacy-checkout"
        return f"Serving {checkout_version}"
""",
}


class GithubSearchError(RuntimeError):
    """Raised when repository code search fails in a user-visible way."""


def _mock_file_match(flag_key: str) -> Dict[str, str]:
    return {
        "file_path": _MOCK_FILE_PATHS.get(flag_key, f"src/{flag_key}.py"),
        "content": _MOCK_SOURCE_BY_FLAG.get(
            flag_key,
            f"""def guarded_feature({flag_key}: bool) -> str:
    if {flag_key}:
        return "new-path"
    else:
        return "old-path"
""",
        ),
    }


def _use_mock_search() -> bool:
    return USE_MOCKS or not GITHUB_TOKEN or not GITHUB_TARGET_REPO


def _build_github_client():
    from github import Auth, Github  # type: ignore

    auth = Auth.Token(GITHUB_TOKEN)
    return Github(auth=auth)


def _decode_content_file(content_file) -> str:
    decoded = getattr(content_file, "decoded_content", b"")
    if decoded:
        return decoded.decode("utf-8", errors="replace")
    if getattr(content_file, "content", None):
        import base64

        return base64.b64decode(content_file.content).decode("utf-8", errors="replace")
    return ""


def search_and_extract_files(flag_key: str) -> List[Dict[str, str]]:
    """Search the configured GitHub repository for a flag and return raw file contents."""
    if _use_mock_search():
        logger.info("Using mock GitHub search for flag=%s", flag_key)
        return [_mock_file_match(flag_key)]

    try:
        from github import GithubException, RateLimitExceededException  # type: ignore
    except ImportError as exc:
        logger.warning("PyGithub is unavailable; falling back to mock GitHub search: %s", exc)
        return [_mock_file_match(flag_key)]

    github_client = _build_github_client()

    try:
        repo = github_client.get_repo(GITHUB_TARGET_REPO)
        search_results = github_client.search_code(f'"{flag_key}"', repo=GITHUB_TARGET_REPO)
        extracted_files: List[Dict[str, str]] = []

        for result in search_results:
            content_file = repo.get_contents(result.path, ref=getattr(result, "sha", None) or repo.default_branch)
            if isinstance(content_file, list):
                continue
            extracted_files.append(
                {
                    "file_path": result.path,
                    "content": _decode_content_file(content_file),
                }
            )

        return extracted_files
    except RateLimitExceededException as exc:
        raise GithubSearchError("GitHub API rate limit exceeded. Please retry later.") from exc
    except GithubException as exc:
        raise GithubSearchError(f"GitHub code search failed: {exc.data}") from exc
    except Exception as exc:
        raise GithubSearchError(f"GitHub extraction failed: {exc}") from exc
    finally:
        github_client.close()


def get_file_path(flag_key: str) -> str:
    """Return the mocked repository file path for a stale flag."""
    return _MOCK_FILE_PATHS.get(flag_key, f"src/{flag_key}.py")


def fetch_file_content(flag_key: str) -> str:
    """Return mocked source code that still contains the stale flag branch."""
    return _mock_file_match(flag_key)["content"]


def create_pull_request(file_path: str, new_content: str) -> str:
    """Pretend to open a GitHub pull request and return a mock PR URL."""
    pr_url = "https://github.com/mock-org/flagrot-demo/pull/101"
    logger.info("Opened mock pull request for %s with %d characters", file_path, len(new_content))
    return pr_url
