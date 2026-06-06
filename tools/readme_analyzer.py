"""
README 结构分析器 —— 纯确定性代码。

分析 README 的完整度：提取章节、检查关键内容的有没有。
不做语义理解，只做结构解析和关键词匹配。
"""

import re
from tools.models import ReadmeAnalysis

# README 中常见的章节标题模式
SECTION_PATTERNS = [
    r"^#{1,3}\s+(.+)",          # Markdown 标题
    r"^={3,}\s*$",              # 替代标题语法（下划线）
    r"^<h[1-3][^>]*>(.+?)</h[1-3]>",  # HTML 标题
]

# 关键章节的关键词映射
KEY_SECTIONS = {
    "quickstart": ["quickstart", "quick start", "getting started", "快速开始", "快速入门", "quick start guide"],
    "installation": ["installation", "install", "安装", "setup", "环境搭建"],
    "examples": ["examples", "example", "usage", "示例", "用法", "使用示例", "demo"],
    "api_docs": ["api", "api reference", "api 文档", "接口文档", "reference", "documentation", "文档"],
    "contributing": ["contributing", "contribution", "贡献", "贡献指南", "how to contribute"],
    "license_section": ["license", "许可证", "开源协议"],
}


def _extract_headings(readme_text: str) -> list[str]:
    """从 README 文本中提取章节标题。"""
    headings = []
    lines = readme_text.split("\n")
    for line in lines:
        line = line.strip()
        # Markdown 标题 (#, ##, ###)
        match = re.match(r"^#{1,3}\s+(.+)", line)
        if match:
            title = match.group(1).strip()
            # 去掉 markdown 链接语法
            title = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", title)
            headings.append(title)
    return headings


def _check_key_section(headings: list[str], all_text: str, keywords: list[str]) -> bool:
    """检查 README 中是否存在某个关键章节。"""
    # 先检查标题
    for heading in headings:
        heading_lower = heading.lower()
        for kw in keywords:
            if kw in heading_lower:
                return True
    # 再检查全文（有些 README 没有标题但内容里有）
    text_lower = all_text.lower()
    for kw in keywords:
        if kw in text_lower:
            return True
    return False


def analyze_readme(readme_text: str | None) -> ReadmeAnalysis:
    """
    分析 README 完整度。

    Args:
        readme_text: README 原始文本，None 表示没有 README

    Returns:
        ReadmeAnalysis 模型
    """
    if not readme_text:
        return ReadmeAnalysis(exists=False, assessment="该仓库没有 README 文件。这是重大缺陷。")

    headings = _extract_headings(readme_text)
    all_text = readme_text
    file_size = len(readme_text.encode("utf-8"))

    # 检测各种关键章节
    has_quickstart = _check_key_section(headings, all_text, KEY_SECTIONS["quickstart"])
    has_installation = _check_key_section(headings, all_text, KEY_SECTIONS["installation"])
    has_examples = _check_key_section(headings, all_text, KEY_SECTIONS["examples"])
    has_api_docs = _check_key_section(headings, all_text, KEY_SECTIONS["api_docs"])
    has_contributing = _check_key_section(headings, all_text, KEY_SECTIONS["contributing"])
    has_license_section = _check_key_section(headings, all_text, KEY_SECTIONS["license_section"])

    # 检查是否有 badge
    has_badges = bool(re.search(r"!\[.*\]\(https://img\.shields\.io/", readme_text))

    # 检查是否有目录 (TOC)
    has_toc = bool(re.search(r"-\s+\[.+\]\(#", readme_text))

    # 计算完整度分数
    checks = [
        (1, True),                    # README 存在
        (has_quickstart, True),
        (has_installation, True),
        (has_examples, True),
        (has_api_docs, True),
        (has_contributing, True),
        (has_license_section, True),
        (file_size > 2000, True),     # README 足够长
        (len(headings) >= 3, True),   # 有合理的章节结构
        (has_badges, True),
    ]
    passed = sum(1 for check, weight in checks if check)
    total = len(checks)
    completeness_score = int((passed / total) * 100)

    # 生成评价
    if completeness_score >= 80:
        assessment = "README 非常完整，覆盖了所有关键内容。新用户可以快速上手。"
    elif completeness_score >= 60:
        assessment = "README 比较完整，但还有改进空间。"
    elif completeness_score >= 40:
        assessment = "README 内容偏少，缺少关键的快速开始和示例章节。"
    else:
        assessment = "README 严重不足，几乎无法帮助新用户理解项目。"

    return ReadmeAnalysis(
        exists=True,
        file_size_bytes=file_size,
        sections=headings,
        has_quickstart=has_quickstart,
        has_installation=has_installation,
        has_examples=has_examples,
        has_api_docs=has_api_docs,
        has_contributing=has_contributing,
        has_license_section=has_license_section,
        has_toc=has_toc,
        has_badges=has_badges,
        completeness_score=completeness_score,
        assessment=assessment,
    )
