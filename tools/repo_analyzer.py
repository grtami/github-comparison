"""
仓库基础分析器 —— 纯确定性代码，不做 LLM 调用。

负责：
- URL 解析（从各种 GitHub URL 格式中提取 owner/name）
- 基础信息提取（从 API 返回 dict 到 RepoMetadata 模型）
"""

import re
from urllib.parse import urlparse
from tools.models import RepoMetadata


def parse_repo_url(url: str) -> tuple[str, str]:
    """
    解析 GitHub URL，返回 (owner, repo_name)。

    支持格式：
    - https://github.com/owner/repo
    - https://github.com/owner/repo.git
    - https://github.com/owner/repo/tree/main/...
    - github.com/owner/repo
    - owner/repo
    """
    url = url.strip().rstrip("/")

    # 去掉 .git 后缀
    if url.endswith(".git"):
        url = url[:-4]

    # 去掉 /tree/... 或 /blob/... 后缀
    url = re.sub(r"/(tree|blob)/.*$", "", url)

    # 提取 owner/repo
    # 匹配 github.com/owner/repo 或 owner/repo
    patterns = [
        r"github\.com[:/]([^/]+)/([^/]+)",   # 完整 URL
        r"^([^/]+)/([^/]+)$",                 # 简短格式 owner/repo
    ]

    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1), match.group(2)

    raise ValueError(f"无法解析 GitHub URL: {url}。支持的格式: https://github.com/owner/repo 或 owner/repo")


def extract_metadata(repo_data: dict) -> RepoMetadata:
    """从 GitHub API 返回的 repo 数据中提取 RepoMetadata。"""
    if not repo_data:
        return RepoMetadata()

    license_name = ""
    if repo_data.get("license") and repo_data["license"]:
        license_name = repo_data["license"].get("spdx_id", "")

    return RepoMetadata(
        owner=repo_data.get("owner", {}).get("login", ""),
        name=repo_data.get("name", ""),
        full_name=repo_data.get("full_name", ""),
        description=repo_data.get("description", "") or "",
        stars=repo_data.get("stargazers_count", 0),
        forks=repo_data.get("forks_count", 0),
        watchers=repo_data.get("watchers_count", 0),
        open_issues_count=repo_data.get("open_issues_count", 0),
        language=repo_data.get("language", "") or "",
        license=license_name,
        topics=repo_data.get("topics", []),
        homepage=repo_data.get("homepage", "") or "",
        created_at=repo_data.get("created_at", ""),
        updated_at=repo_data.get("updated_at", ""),
        pushed_at=repo_data.get("pushed_at", ""),
        default_branch=repo_data.get("default_branch", "main"),
        html_url=repo_data.get("html_url", ""),
    )
