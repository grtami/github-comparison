"""数据结构定义——不用 Pydantic，用纯 dataclass，零额外依赖。"""
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class RepoMetadata:
    owner: str = ""
    name: str = ""
    full_name: str = ""
    description: str = ""
    stars: int = 0
    forks: int = 0
    watchers: int = 0
    open_issues_count: int = 0
    language: str = ""
    license: str = ""
    topics: list = field(default_factory=list)
    homepage: str = ""
    created_at: str = ""
    updated_at: str = ""
    pushed_at: str = ""
    default_branch: str = "main"
    html_url: str = ""


@dataclass
class ReadmeAnalysis:
    exists: bool = False
    file_size_bytes: int = 0
    sections: list = field(default_factory=list)
    has_quickstart: bool = False
    has_installation: bool = False
    has_examples: bool = False
    has_api_docs: bool = False
    has_contributing: bool = False
    has_license_section: bool = False
    has_toc: bool = False
    has_badges: bool = False
    completeness_score: int = 0
    assessment: str = ""


@dataclass
class ActivityMetrics:
    last_commit_date: str = ""
    last_release_date: str = ""
    created_at: str = ""
    repo_age_days: int = 0
    commits_last_month: int = 0
    commits_last_3_months: int = 0
    commits_last_6_months: int = 0
    total_contributors: int = 0
    active_contributors_last_month: int = 0
    total_releases: int = 0
    releases_last_year: int = 0
    activity_trend: str = "unknown"
    activity_score: int = 0


@dataclass
class IssueMetrics:
    open_issues: int = 0
    closed_issues: int = 0
    total_issues: int = 0
    avg_first_response_hours: float = 0.0
    median_first_response_hours: float = 0.0
    avg_close_time_hours: float = 0.0
    issue_close_rate: float = 0.0
    stale_issues_count: int = 0
    issues_with_no_response: int = 0
    issues_opened_last_month: int = 0
    issues_closed_last_month: int = 0
    score: int = 0


@dataclass
class PRMetrics:
    open_prs: int = 0
    closed_prs: int = 0
    merged_prs: int = 0
    total_prs: int = 0
    avg_merge_time_hours: float = 0.0
    median_merge_time_hours: float = 0.0
    pr_merge_rate: float = 0.0
    prs_opened_last_month: int = 0
    prs_merged_last_month: int = 0
    score: int = 0
