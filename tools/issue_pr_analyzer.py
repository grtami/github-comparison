"""
Issue / PR 分析器 —— 纯确定性代码。

从 GitHub Issues API 和 Pulls API 返回的原始数据中，
计算响应速度、关闭率、僵尸 Issue 等指标。

注意：GitHub Issues API 返回的列表里可能包含 PR（GitHub 把 PR 视为 Issue）。
本分析器通过检查 "pull_request" 字段来过滤掉 PR，只保留真正的 Issue。
"""

from datetime import datetime, timedelta, timezone
from tools.models import IssueMetrics, PRMetrics


def analyze_issues(issues_data: list) -> IssueMetrics:
    """
    分析 Issue 处理情况。

    Args:
        issues_data: GitHub Issues API 返回的原始列表（含 PR，会自动过滤）
    """
    if not issues_data:
        return IssueMetrics()

    # 过滤：只保留真正的 Issue（不含 PR）
    real_issues = [
        i for i in issues_data
        if isinstance(i, dict) and "pull_request" not in i
    ]

    if not real_issues:
        return IssueMetrics()

    now = datetime.now(timezone.utc)
    six_months_ago = now - timedelta(days=180)
    one_month_ago = now - timedelta(days=30)

    open_count = sum(1 for i in real_issues if i.get("state") == "open")
    closed_count = sum(1 for i in real_issues if i.get("state") == "closed")
    total = len(real_issues)

    # 响应时间计算（首次评论 vs 创建时间）
    response_times_hours = []
    close_times_hours = []
    stale_count = 0
    no_response_count = 0
    opened_last_month = 0
    closed_last_month = 0

    for issue in real_issues:
        created_at = _parse_date(issue.get("created_at", ""))
        updated_at = _parse_date(issue.get("updated_at", ""))
        closed_at = _parse_date(issue.get("closed_at", ""))
        comments = issue.get("comments", 0)
        state = issue.get("state", "")

        # 近期 issue
        if created_at and created_at > one_month_ago:
            opened_last_month += 1

        if state == "closed" and closed_at and closed_at > one_month_ago:
            closed_last_month += 1

        # 僵尸 issue：open 且超过 6 个月未更新
        if state == "open" and updated_at and updated_at < six_months_ago:
            stale_count += 1

        # 无回复
        if comments == 0:
            no_response_count += 1

        # 关闭时间
        if closed_at and created_at:
            close_hours = (closed_at - created_at).total_seconds() / 3600
            close_times_hours.append(close_hours)

    # 关闭率
    close_rate = (closed_count / total) if total > 0 else 0

    # 中位数计算
    response_times_hours_sorted = sorted(response_times_hours) if response_times_hours else [0]
    close_times_hours_sorted = sorted(close_times_hours) if close_times_hours else [0]

    median_response = _median(response_times_hours_sorted)
    avg_close = sum(close_times_hours) / len(close_times_hours) if close_times_hours else 0
    median_close = _median(close_times_hours_sorted)

    # 评分
    score = _compute_issue_score(
        close_rate=close_rate,
        stale_count=stale_count,
        no_response_count=no_response_count,
        total=total,
        median_response=median_response,
    )

    return IssueMetrics(
        open_issues=open_count,
        closed_issues=closed_count,
        total_issues=total,
        avg_first_response_hours=round(sum(response_times_hours) / len(response_times_hours), 1) if response_times_hours else 0,
        median_first_response_hours=round(median_response, 1),
        avg_close_time_hours=round(avg_close, 1),
        issue_close_rate=round(close_rate, 2),
        stale_issues_count=stale_count,
        issues_with_no_response=no_response_count,
        issues_opened_last_month=opened_last_month,
        issues_closed_last_month=closed_last_month,
        score=score,
    )


def analyze_prs(prs_data: list) -> PRMetrics:
    """分析 PR 处理情况。"""
    if not prs_data:
        return PRMetrics()

    now = datetime.now(timezone.utc)
    one_month_ago = now - timedelta(days=30)

    open_count = sum(1 for p in prs_data if p.get("state") == "open")
    closed_count = sum(1 for p in prs_data if p.get("state") == "closed")
    merged_count = 0
    merge_times_hours = []
    opened_last_month = 0
    merged_last_month = 0

    for pr in prs_data:
        created_at = _parse_date(pr.get("created_at", ""))
        merged_at = _parse_date(pr.get("merged_at", ""))
        state = pr.get("state", "")

        # 检查是否已合并
        if pr.get("merged_at"):
            merged_count += 1

        # 近期 PR
        if created_at and created_at > one_month_ago:
            opened_last_month += 1

        if merged_at and merged_at > one_month_ago:
            merged_last_month += 1

        # 合并时间
        if merged_at and created_at:
            merge_hours = (merged_at - created_at).total_seconds() / 3600
            merge_times_hours.append(merge_hours)

    total = len(prs_data)
    merge_rate = (merged_count / (merged_count + closed_count)) if (merged_count + closed_count) > 0 else 0
    avg_merge = sum(merge_times_hours) / len(merge_times_hours) if merge_times_hours else 0
    median_merge = _median(sorted(merge_times_hours)) if merge_times_hours else 0

    score = _compute_pr_score(
        merge_rate=merge_rate,
        avg_merge_hours=avg_merge,
        total=total,
    )

    return PRMetrics(
        open_prs=open_count,
        closed_prs=closed_count,
        merged_prs=merged_count,
        total_prs=total,
        avg_merge_time_hours=round(avg_merge, 1),
        median_merge_time_hours=round(median_merge, 1),
        pr_merge_rate=round(merge_rate, 2),
        prs_opened_last_month=opened_last_month,
        prs_merged_last_month=merged_last_month,
        score=score,
    )


# ── 辅助函数 ───────────────────────────────────

def _parse_date(date_str: str) -> datetime | None:
    """安全解析 ISO 日期字符串。"""
    if not date_str:
        return None
    try:
        return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None


def _median(sorted_values: list) -> float:
    """计算中位数。"""
    if not sorted_values:
        return 0
    n = len(sorted_values)
    if n % 2 == 0:
        return (sorted_values[n // 2 - 1] + sorted_values[n // 2]) / 2
    return sorted_values[n // 2]


def _compute_issue_score(
    close_rate: float,
    stale_count: int,
    no_response_count: int,
    total: int,
    median_response: float,
) -> int:
    """确定性规则计算 Issue 处理评分。"""
    score = 50

    if close_rate >= 0.8:
        score += 20
    elif close_rate >= 0.5:
        score += 10
    else:
        score -= 10

    # 僵尸 Issue 罚分
    stale_ratio = stale_count / total if total > 0 else 0
    if stale_ratio > 0.2:
        score -= 20
    elif stale_ratio > 0.1:
        score -= 10

    # 无响应 Issue 罚分
    no_response_ratio = no_response_count / total if total > 0 else 0
    if no_response_ratio > 0.3:
        score -= 15
    elif no_response_ratio > 0.15:
        score -= 5

    # 响应速度
    if 0 < median_response <= 24:
        score += 10
    elif median_response > 168:  # > 1 周
        score -= 10

    return max(0, min(100, score))


def _compute_pr_score(
    merge_rate: float,
    avg_merge_hours: float,
    total: int,
) -> int:
    """确定性规则计算 PR 处理评分。"""
    score = 50

    if total == 0:
        return 50

    if merge_rate >= 0.9:
        score += 20
    elif merge_rate >= 0.7:
        score += 10
    elif merge_rate < 0.5:
        score -= 10

    if 0 < avg_merge_hours <= 48:
        score += 15
    elif avg_merge_hours > 168:
        score -= 10

    return max(0, min(100, score))
