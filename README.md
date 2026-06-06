# GitHub Comparison

> Claude Code Skill — 找到与你的仓库**功能相似**的优质项目，获得具体可执行的改进建议。

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)

---

## 这是什么

这是一个 Claude Code Skill。你在 Claude Code 中运行 `/github-comparison <你的仓库URL>`，它会：

1. 拉取你项目的功能指纹（定位、核心功能、技术栈、README、配置文件）
2. 在 GitHub 上搜索**功能相似**（而非技术栈相同）的优质项目
3. 选出 5 个最值得参考的项目，逐个分析可借鉴之处
4. 输出具体改进建议（README 怎么写、Demo 怎么包装、简历怎么描述、什么不该做）

## 与"竞品分析"的区别

竞品分析告诉你"市场上有什么"，这个 Skill 告诉你**"你的项目缺什么、怎么改、从谁那里学"**。

搜索时按**功能相似度**匹配，不要求技术栈一致——做同样事情的项目，不管用什么语言和框架，都会被找到。

## 安装

```bash
git clone https://github.com/grtami/github-comparison.git
cd github-comparison
pip install -r requirements.txt
```

将 `SKILL.md` 复制到 Claude Code 项目的 `.claude/skills/github-comparison/` 目录中。

## 使用

在 Claude Code 中：

```
/github-comparison https://github.com/your-account/your-repo
```

## 报告包含

### 你的项目功能指纹
- 一句话定位、核心功能、目标用户、技术栈
- 入口形态、完成度、差异化特点

### Top 5 参考项目（逐个分析）
- **为什么和我的项目相似**（功能层面，不是技术层面）
- **它比我强的地方**
- **可借鉴的功能**（具体到什么功能、为什么值得学）
- **README / Demo / 产品包装可借鉴的点**
- **哪些不建议照搬**
- **参考优先级**（P0 / P1 / P2）

### 综合改进建议
- README 改进建议
- Demo 包装建议
- 简历描述建议（STAR 格式）
- 不要做的事情
- 下一步行动路线（本周 / 本月 / 本季度）

## 执行流程

```
输入你的项目 URL
    ↓
fetch.py 拉取功能指纹（README + 配置 + 目录结构）
    ↓
Claude Code 生成多维度搜索意图
    ↓
WebSearch 在 GitHub 广召回 30+ 候选
    ↓
按功能相似度 + 项目质量重排序 → Top 5
    ↓
逐个项目深度分析 + 综合改进方案
```

## 技术栈

| 层 | 选型 |
|----|------|
| 数据获取 | GitHub REST API（httpx 异步） |
| 项目解析 | README 解析 + 配置文件提取 + 目录结构分析 |
| 搜索 | Claude Code WebSearch（不写死关键词，动态生成搜索意图） |
| 分析 | Claude Code（理解功能语义、做判断、生成建议） |

**核心设计**：代码只做数据拉取（可复现的确定性工作），Claude Code 做搜索、排序、分析（需要理解和判断的工作）。

## 环境变量

| 变量 | 说明 | 必填 |
|------|------|------|
| `GITHUB_TOKEN` | GitHub Personal Access Token（`public_repo` 权限） | 推荐 |

## 项目结构

```
github-comparison/
├── SKILL.md              # Claude Code skill 定义
├── fetch.py              # 功能指纹提取脚本（输入 URL → 输出 JSON）
├── tools/
│   ├── github_client.py  # GitHub API 异步客户端
│   ├── repo_analyzer.py  # URL 解析 + 元数据提取
│   ├── readme_analyzer.py    # README 结构分析
│   ├── activity_analyzer.py  # 活跃度分析
│   ├── config.py             # 环境变量配置
│   └── models.py             # 数据结构定义（dataclass）
└── requirements.txt      # 仅依赖 httpx
```

## License

MIT
