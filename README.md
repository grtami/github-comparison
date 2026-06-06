# GitHub Comparison

Claude Code skill — 找到与你的 GitHub 仓库功能相似的优质项目，获得具体改进建议。

## 安装

```bash
git clone https://github.com/grtami/github-comparison.git
cd github-comparison
pip install -r requirements.txt
```

将 `SKILL.md` 放入 Claude Code 的 `.claude/skills/github-comparison/` 目录中。

## 使用

在 Claude Code 中输入：

```
/github-comparison https://github.com/your-account/your-repo
```

## 环境变量

| 变量 | 说明 | 必填 |
|------|------|------|
| `GITHUB_TOKEN` | GitHub Personal Access Token | 推荐（提高 API 限额） |
