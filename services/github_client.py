"""GitHub client utilities for repository code extraction and PR automation."""

from __future__ import annotations

import logging
import os
from pathlib import Path
import secrets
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


class GithubPullRequestError(RuntimeError):
    """Raised when automated PR creation fails in a user-visible way."""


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


def _read_repo_file(repo, file_path: str, branch_name: str) -> Dict[str, str]:
    content_file = repo.get_contents(file_path, ref=branch_name)
    if isinstance(content_file, list):
        raise GithubSearchError(f"Expected a file at {file_path}, but GitHub returned a directory.")
    return {
        "file_path": file_path,
        "content": _decode_content_file(content_file),
    }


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
            extracted_files.append(_read_repo_file(repo, result.path, repo.default_branch))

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


def fetch_file_content_by_path(file_path: str, flag_key: Optional[str] = None) -> str:
    """Fetch raw content for a specific file path from the target repository."""
    if _use_mock_search():
        if flag_key:
            return _mock_file_match(flag_key)["content"]
        return _MOCK_SOURCE_BY_FLAG.get(
            "enable_new_checkout",
            _mock_file_match("enable_new_checkout")["content"],
        )

    try:
        from github import GithubException, RateLimitExceededException  # type: ignore
    except ImportError as exc:
        raise GithubSearchError(f"PyGithub is unavailable: {exc}") from exc

    github_client = _build_github_client()
    try:
        repo = github_client.get_repo(GITHUB_TARGET_REPO)
        return _read_repo_file(repo, file_path, repo.default_branch)["content"]
    except RateLimitExceededException as exc:
        raise GithubSearchError("GitHub API rate limit exceeded. Please retry later.") from exc
    except GithubException as exc:
        raise GithubSearchError(f"GitHub file retrieval failed: {exc.data}") from exc
    except Exception as exc:
        raise GithubSearchError(f"GitHub file retrieval failed: {exc}") from exc
    finally:
        github_client.close()


def _build_pr_body(flag_key: str, pr_summary: str, confidence_score: Optional[int]) -> str:
    confidence_block = f"- Confidence score: {confidence_score}/100" if confidence_score is not None else "- Confidence score: n/a"
    return "\n".join(
        [
            "## FlagRot Automated Cleanup",
            "",
            "![Generated by FlagRot Agent](https://img.shields.io/badge/Generated%20by-FlagRot%20Agent-111827?style=flat-square)",
            "",
            f"Removed stale feature flag `{flag_key}` and opened this automated cleanup PR.",
            "",
            "### Summary",
            pr_summary,
            "",
            "### Analysis",
            confidence_block,
            "",
            "This pull request was generated automatically by FlagRot.",
        ]
    )


def create_pull_request(
    file_path: str,
    new_content: str,
    flag_key: str,
    pr_summary: str,
    confidence_score: Optional[int] = None,
) -> str:
    """Create a cleanup branch, update the file, and open a pull request."""
    if _use_mock_search():
        logger.info("Mock PR creation for flag=%s file=%s", flag_key, file_path)
        return "https://github.com/mock/repo/pull/1"

    try:
        from github import GithubException, InputGitTreeElement, RateLimitExceededException  # type: ignore
    except ImportError as exc:
        raise GithubPullRequestError(f"PyGithub is unavailable: {exc}") from exc

    github_client = _build_github_client()
    try:
        repo = github_client.get_repo(GITHUB_TARGET_REPO)
        default_branch = repo.default_branch
        default_branch_ref = repo.get_git_ref(f"heads/{default_branch}")
        branch_name = f"flagrot/cleanup-{flag_key}-{secrets.token_hex(3)}"

        repo.create_git_ref(ref=f"refs/heads/{branch_name}", sha=default_branch_ref.object.sha)

        existing_file = repo.get_contents(file_path, ref=branch_name)
        if isinstance(existing_file, list):
            raise GithubPullRequestError(f"Expected a file at {file_path}, but GitHub returned a directory.")

        repo.update_file(
            path=file_path,
            message=f"chore: remove dead feature flag {flag_key}",
            content=new_content,
            sha=existing_file.sha,
            branch=branch_name,
        )

        pull_request = repo.create_pull(
            title=f"chore: remove dead feature flag {flag_key}",
            body=_build_pr_body(flag_key, pr_summary, confidence_score),
            base=default_branch,
            head=branch_name,
        )
        return pull_request.html_url
    except RateLimitExceededException as exc:
        raise GithubPullRequestError("GitHub API rate limit exceeded while creating the pull request.") from exc
    except GithubException as exc:
        raise GithubPullRequestError(f"GitHub pull request creation failed: {exc.data}") from exc
    except Exception as exc:
        raise GithubPullRequestError(f"GitHub pull request creation failed: {exc}") from exc
    finally:
        github_client.close()
