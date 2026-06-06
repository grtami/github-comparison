"""
GitHub 项目功能指纹提取脚本。
用法: python fetch.py <github-url>
输出: 结构化 JSON（项目功能指纹，用于后续搜索相似项目）
"""

import asyncio
import json
import sys
import os
import base64

try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

from tools.github_client import github
from tools.repo_analyzer import parse_repo_url, extract_metadata
from tools.readme_analyzer import analyze_readme
from tools.activity_analyzer import analyze_activity

_CONFIG_FILES = [
    "package.json", "requirements.txt", "pyproject.toml",
    "Cargo.toml", "go.mod", "Gemfile", "composer.json",
    "next.config.js", "vite.config.ts", "Dockerfile",
    "docker-compose.yml",
]


async def _fetch_config_files(owner: str, name: str) -> dict[str, str]:
    async def _fetch_one(path: str) -> tuple[str, str | None]:
        content = await github._get(f"/repos/{owner}/{name}/contents/{path}")
        if isinstance(content, dict) and "content" in content:
            try:
                return path, base64.b64decode(content["content"]).decode("utf-8", errors="replace")
            except Exception:
                return path, None
        return path, None

    fetched = await asyncio.gather(*[_fetch_one(f) for f in _CONFIG_FILES])
    return {path: text for path, text in fetched if text}


async def fetch(url: str) -> dict:
    owner, name = parse_repo_url(url)

    repo_data, readme_text, contents, config_files = await asyncio.gather(
        github.get_repo(owner, name),
        github.get_readme(owner, name),
        github._get(f"/repos/{owner}/{name}/contents/"),
        _fetch_config_files(owner, name),
    )

    if not repo_data:
        print(json.dumps({"error": f"仓库不存在: {owner}/{name}"}, ensure_ascii=False))
        sys.exit(1)

    meta = extract_metadata(repo_data)
    dir_files = [it.get("name", "") for it in (contents or []) if isinstance(it, dict)][:40]

    commits = await github.get_commits(owner, name, max_pages=2)
    activity = analyze_activity(repo_data, commits, [], [])

    readme_struct = analyze_readme(readme_text)

    config_summary = {}
    for fname, ftext in config_files.items():
        config_summary[fname] = ftext[:2000]

    return {
        "repo": {
            "full_name": meta.full_name,
            "description": meta.description,
            "stars": meta.stars,
            "forks": meta.forks,
            "language": meta.language,
            "license": meta.license,
            "topics": meta.topics,
            "homepage": meta.homepage,
            "created_at": meta.created_at,
            "updated_at": meta.updated_at,
            "html_url": meta.html_url,
        },
        "readme": {
            "exists": readme_struct.exists,
            "completeness_score": readme_struct.completeness_score,
            "has_quickstart": readme_struct.has_quickstart,
            "has_installation": readme_struct.has_installation,
            "has_examples": readme_struct.has_examples,
            "has_api_docs": readme_struct.has_api_docs,
            "has_contributing": readme_struct.has_contributing,
            "assessment": readme_struct.assessment,
            "text": (readme_text or "")[:6000],
        },
        "activity": {
            "activity_trend": activity.activity_trend,
            "commits_last_month": activity.commits_last_month,
            "active_contributors": activity.active_contributors_last_month,
            "total_contributors": activity.total_contributors,
            "last_commit_date": activity.last_commit_date,
        },
        "structure": {
            "top_files": dir_files,
        },
        "config_files": config_summary,
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"error": "用法: python fetch.py <github-url>"}, ensure_ascii=False))
        sys.exit(1)

    result = asyncio.run(fetch(sys.argv[1]))
    print(json.dumps(result, ensure_ascii=False, indent=2))
