"""
活跃度分析器 —— 纯确定性代码。

从 commit / release / contributor 数据中计算活跃度指标和趋势。
不做 LLM 调用。
"""

from datetime import datetime, timedelta, timezone
from tools.models import ActivityMetrics


def analyze_activity(
    repo_data: dict,
    commits: list,
    releases: list,
    contributors: list,
) -> ActivityMetrics:
    """综合分析仓库活跃度。"""
    now = datetime.now(timezone.utc)

    # 时间信息
    created_at = repo_data.get("created_at", "")
    pushed_at = repo_data.get("pushed_at", "")
    last_commit_date = ""
    repo_age_days = 0

    if created_at:
        created_dt = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        repo_age_days = (now - created_dt).days

    if pushed_at:
        pushed_dt = datetime.fromisoformat(pushed_at.replace("Z", "+00:00"))
        last_commit_date = pushed_dt.strftime("%Y-%m-%d")

    # Commit 统计（按月分段）
    commits_last_month = 0
    commits_last_3_months = 0
    commits_last_6_months = 0

    one_month_ago = now - timedelta(days=30)
    three_months_ago = now - timedelta(days=90)
    six_months_ago = now - timedelta(days=180)

    for commit in commits:
        date_str = ""
        if isinstance(commit, dict):
            commit_data = commit.get("commit") or {}
            author_data = commit_data.get("author") or {}
            date_str = author_data.get("date", "")
            if not date_str:
                committer_data = commit_data.get("committer") or {}
                date_str = committer_data.get("date", "")

        if date_str:
            try:
                commit_date = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
                if commit_date > one_month_ago:
                    commits_last_month += 1
                if commit_date > three_months_ago:
                    commits_last_3_months += 1
                if commit_date > six_months_ago:
                    commits_last_6_months += 1
            except (ValueError, TypeError):
                pass

    # 贡献者分析
    total_contributors = len(contributors)
    active_contributors_last_month = 0
    # 通过 commits 数据估算近期活跃贡献者
    recent_authors = set()
    for commit in commits:
        if isinstance(commit, dict):
            author_login = (commit.get("author") or {}).get("login", "")
            if not author_login:
                commit_data = commit.get("commit") or {}
                author_name = (commit_data.get("author") or {}).get("name", "")
                author_login = author_name
            # 只统计近30天的
            date_str = ""
            commit_data = commit.get("commit") or {}
            author_data = commit_data.get("author") or {}
            date_str = author_data.get("date", "")
            if date_str:
                try:
                    commit_date = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
                    if commit_date > one_month_ago and author_login:
                        recent_authors.add(author_login)
                except (ValueError, TypeError):
                    pass
    active_contributors_last_month = len(recent_authors) if recent_authors else 0

    # Release 统计
    total_releases = len(releases)
    releases_last_year = 0
    one_year_ago = now - timedelta(days=365)
    last_release_date = ""

    for release in releases:
        published_at = release.get("published_at", "")
        if published_at:
            try:
                pub_date = datetime.fromisoformat(published_at.replace("Z", "+00:00"))
                if pub_date > one_year_ago:
                    releases_last_year += 1
                if not last_release_date or published_at > last_release_date:
                    last_release_date = published_at[:10]
            except (ValueError, TypeError):
                pass

    # 趋势判断（确定性逻辑）
    activity_trend = _determine_trend(
        repo_age_days=repo_age_days,
        commits_last_month=commits_last_month,
        commits_last_3_months=commits_last_3_months,
        commits_last_6_months=commits_last_6_months,
        releases_last_year=releases_last_year,
        active_contributors=active_contributors_last_month,
    )

    # 活跃度评分
    activity_score = _compute_activity_score(
        repo_age_days=repo_age_days,
        commits_last_month=commits_last_month,
        commits_last_6_months=commits_last_6_months,
        total_contributors=total_contributors,
        active_contributors=active_contributors_last_month,
        releases_last_year=releases_last_year,
        activity_trend=activity_trend,
    )

    return ActivityMetrics(
        last_commit_date=last_commit_date,
        last_release_date=last_release_date,
        created_at=created_at,
        repo_age_days=repo_age_days,
        commits_last_month=commits_last_month,
        commits_last_3_months=commits_last_3_months,
        commits_last_6_months=commits_last_6_months,
        total_contributors=total_contributors,
        active_contributors_last_month=active_contributors_last_month,
        total_releases=total_releases,
        releases_last_year=releases_last_year,
        activity_trend=activity_trend,
        activity_score=activity_score,
    )


def _determine_trend(
    repo_age_days: int,
    commits_last_month: int,
    commits_last_3_months: int,
    commits_last_6_months: int,
    releases_last_year: int,
    active_contributors: int,
) -> str:
    """确定性规则判断活跃趋势。"""
    # 新项目（< 3个月）
    if repo_age_days < 90 and commits_last_month > 0:
        return "new_project"

    # 完全不活跃（6个月无 commit）
    if commits_last_6_months == 0:
        return "inactive"

    # 近1个月无 commit 但近3个月有
    if commits_last_month == 0 and commits_last_3_months > 0:
        return "declining"

    # 比较近1月 vs 近3月平均
    if commits_last_3_months > 0:
        monthly_avg = commits_last_3_months / 3
        if commits_last_month >= monthly_avg * 1.2:
            return "rising"
        elif commits_last_month <= monthly_avg * 0.5:
            return "declining"

    return "stable"


def _compute_activity_score(
    repo_age_days: int,
    commits_last_month: int,
    commits_last_6_months: int,
    total_contributors: int,
    active_contributors: int,
    releases_last_year: int,
    activity_trend: str,
) -> int:
    """确定性规则计算活跃度评分 (0-100)。"""
    score = 50  # 基准分

    # Commit 频率加分
    if commits_last_month >= 20:
        score += 20
    elif commits_last_month >= 10:
        score += 15
    elif commits_last_month >= 5:
        score += 10
    elif commits_last_month >= 1:
        score += 5
    else:
        score -= 10

    # 贡献者多样性
    if active_contributors >= 5:
        score += 15
    elif active_contributors >= 2:
        score += 10
    elif active_contributors >= 1:
        score += 5

    # Release 频率
    if releases_last_year >= 6:
        score += 10
    elif releases_last_year >= 2:
        score += 5

    # 趋势调整
    if activity_trend == "rising":
        score += 5
    elif activity_trend in ("declining", "inactive"):
        score -= 15

    return max(0, min(100, score))
