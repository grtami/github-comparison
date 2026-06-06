"""最小化配置——只从环境变量读取 GitHub Token。"""
import os

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
GITHUB_API_BASE = "https://api.github.com"

# 速率限制相关
GITHUB_MAX_RETRIES = int(os.getenv("GITHUB_MAX_RETRIES", "2"))
GITHUB_MAX_RATE_LIMIT_WAIT = int(os.getenv("GITHUB_MAX_RATE_LIMIT_WAIT", "10"))
GITHUB_CACHE_TTL_SECONDS = int(os.getenv("GITHUB_CACHE_TTL_SECONDS", "3600"))
