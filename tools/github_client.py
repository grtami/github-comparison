"""GitHub REST API client with bounded retries, rate-limit handling and TTL cache."""

import asyncio
import base64
from datetime import datetime
from time import monotonic
from typing import Optional

import httpx

from tools import config


class GitHubClientError(RuntimeError):
    """GitHub upstream request failed."""


class GitHubRateLimitError(GitHubClientError):
    """GitHub API quota is exhausted."""


class GitHubClient:
    """Async GitHub REST API wrapper."""

    _PLACEHOLDER_PATTERNS = [
        "xxxxxxxxxxxx",
        "your_token",
        "your_token_here",
        "changeme",
    ]

    def __init__(self, token: str = ""):
        self.token = token or config.GITHUB_TOKEN
        if self.token:
            token_lower = self.token.lower()
            if any(pattern in token_lower for pattern in self._PLACEHOLDER_PATTERNS):
                print("[GitHubClient] 检测到占位符 token，将使用匿名访问")
                self.token = ""

        self.base_url = config.GITHUB_API_BASE
        self.max_retries = config.GITHUB_MAX_RETRIES
        self.max_rate_limit_wait = config.GITHUB_MAX_RATE_LIMIT_WAIT
        self.cache_ttl = config.GITHUB_CACHE_TTL_SECONDS
        self._headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "github-intelligence-agent/0.1",
        }
        if self.token:
            self._headers["Authorization"] = f"Bearer {self.token}"

        self._cache: dict[tuple, tuple[float, dict | list | None]] = {}

    @staticmethod
    def _cache_key(path: str, params: dict | None) -> tuple:
        return path, tuple(sorted((params or {}).items()))

    def _get_cached(self, key: tuple) -> tuple[bool, dict | list | None]:
        cached = self._cache.get(key)
        if not cached:
            return False, None
        expires_at, value = cached
        if monotonic() >= expires_at:
            self._cache.pop(key, None)
            return False, None
        return True, value

    def _set_cached(self, key: tuple, value: dict | list | None) -> None:
        if self.cache_ttl > 0:
            self._cache[key] = (monotonic() + self.cache_ttl, value)

    def clear_cache(self) -> None:
        self._cache.clear()

    async def _get(self, path: str, params: dict = None) -> dict | list | None:
        """Send a GET request with bounded retries and rate-limit handling."""
        url = f"{self.base_url}{path}"
        request_params = dict(params or {})
        cache_key = self._cache_key(path, request_params)
        found, cached = self._get_cached(cache_key)
        if found:
            return cached

        async with httpx.AsyncClient(timeout=30.0) as client:
            for attempt in range(self.max_retries + 1):
                try:
                    response = await client.get(
                        url,
                        headers=self._headers,
                        params=request_params,
                    )
                except httpx.RequestError as exc:
                    if attempt >= self.max_retries:
                        raise GitHubClientError(
                            f"GitHub API 网络请求失败: {exc}"
                        ) from exc
                    await asyncio.sleep(min(2 ** attempt, 4))
                    continue

                if response.status_code == 200:
                    result = response.json()
                    self._set_cached(cache_key, result)
                    return result

                if response.status_code == 404:
                    self._set_cached(cache_key, None)
                    return None

                if response.status_code in (403, 429):
                    remaining = int(
                        response.headers.get("X-RateLimit-Remaining", 1)
                    )
                    if remaining == 0 or response.status_code == 429:
                        reset_time = int(
                            response.headers.get("X-RateLimit-Reset", 0)
                        )
                        wait_seconds = max(
                            reset_time - int(datetime.now().timestamp()),
                            1,
                        )
                        if (
                            wait_seconds > self.max_rate_limit_wait
                            or attempt >= self.max_retries
                        ):
                            raise GitHubRateLimitError(
                                "GitHub API 配额已耗尽，请配置有效的 "
                                "GITHUB_TOKEN 或在配额恢复后重试"
                            )
                        print(
                            "[GitHubClient] Rate limit hit, "
                            f"waiting {wait_seconds}s..."
                        )
                        await asyncio.sleep(wait_seconds)
                        continue

                if response.status_code == 401 and self.token:
                    if attempt >= self.max_retries:
                        raise GitHubClientError("GITHUB_TOKEN 无效")
                    print("[GitHubClient] Token 无效 (401)，切换为匿名访问")
                    self.token = ""
                    self._headers.pop("Authorization", None)
                    continue

                if response.status_code >= 500 and attempt < self.max_retries:
                    await asyncio.sleep(min(2 ** attempt, 4))
                    continue

                raise GitHubClientError(
                    "GitHub API 请求失败 "
                    f"({response.status_code}): {response.text[:200]}"
                )

        raise GitHubClientError("GitHub API 请求超过最大重试次数")

    async def _get_paginated(
        self,
        path: str,
        params: dict = None,
        max_pages: int = 5,
    ) -> list:
        request_params = dict(params or {})
        request_params.setdefault("per_page", 100)
        all_items = []
        for page in range(1, max_pages + 1):
            page_params = {**request_params, "page": page}
            result = await self._get(path, page_params)
            if not result or not isinstance(result, list):
                break
            all_items.extend(result)
            if len(result) < page_params["per_page"]:
                break
        return all_items

    async def get_repo(self, owner: str, name: str) -> Optional[dict]:
        return await self._get(f"/repos/{owner}/{name}")

    async def get_readme(self, owner: str, name: str) -> Optional[str]:
        result = await self._get(f"/repos/{owner}/{name}/readme")
        if not result or "content" not in result:
            return None
        return base64.b64decode(result["content"]).decode(
            "utf-8",
            errors="replace",
        )

    async def get_contents(self, owner: str, name: str, path: str = ""):
        normalized_path = path.strip("/")
        suffix = f"/{normalized_path}" if normalized_path else ""
        return await self._get(f"/repos/{owner}/{name}/contents{suffix}")

    async def get_commits(
        self,
        owner: str,
        name: str,
        since: str = None,
        max_pages: int = 3,
    ) -> list:
        params = {}
        if since:
            params["since"] = since
        return await self._get_paginated(
            f"/repos/{owner}/{name}/commits",
            params,
            max_pages,
        )

    async def get_releases(
        self,
        owner: str,
        name: str,
        max_pages: int = 2,
    ) -> list:
        return await self._get_paginated(
            f"/repos/{owner}/{name}/releases",
            max_pages=max_pages,
        )

    async def get_contributors(
        self,
        owner: str,
        name: str,
        max_pages: int = 2,
    ) -> list:
        return await self._get_paginated(
            f"/repos/{owner}/{name}/contributors",
            max_pages=max_pages,
        )

    async def get_issues(
        self,
        owner: str,
        name: str,
        state: str = "all",
        since: str = None,
        max_pages: int = 5,
    ) -> list:
        params = {"state": state, "filter": "all"}
        if since:
            params["since"] = since
        return await self._get_paginated(
            f"/repos/{owner}/{name}/issues",
            params,
            max_pages,
        )

    async def get_pulls(
        self,
        owner: str,
        name: str,
        state: str = "all",
        max_pages: int = 5,
    ) -> list:
        return await self._get_paginated(
            f"/repos/{owner}/{name}/pulls",
            {"state": state},
            max_pages,
        )

    async def search_repos(
        self,
        query: str,
        sort: str = "stars",
        order: str = "desc",
        max_results: int = 10,
    ) -> list:
        result = await self._get(
            "/search/repositories",
            {
                "q": query,
                "sort": sort,
                "order": order,
                "per_page": min(max_results, 100),
            },
        )
        if not result or "items" not in result:
            return []
        return result["items"][:max_results]

    async def rate_limit(self) -> dict:
        result = await self._get("/rate_limit")
        return result or {}


github = GitHubClient()
