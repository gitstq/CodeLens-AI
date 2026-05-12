"""
CodeLens-AI 工具函数模块
提供项目中通用的工具函数
"""

import os
import re
import sys
from pathlib import Path
from typing import Optional


# ==================== 终端颜色控制 ====================

class Colors:
    """终端颜色控制类，支持 ANSI 转义码"""
    # 前景色
    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"
    # 背景色
    BG_RED = "\033[41m"
    BG_GREEN = "\033[42m"
    BG_YELLOW = "\033[43m"
    BG_BLUE = "\033[44m"
    # 样式
    BOLD = "\033[1m"
    DIM = "\033[2m"
    UNDERLINE = "\033[4m"
    # 重置
    RESET = "\033[0m"

    @classmethod
    def disable(cls):
        """禁用所有颜色输出"""
        cls.RED = ""
        cls.GREEN = ""
        cls.YELLOW = ""
        cls.BLUE = ""
        cls.MAGENTA = ""
        cls.CYAN = ""
        cls.WHITE = ""
        cls.BG_RED = ""
        cls.BG_GREEN = ""
        cls.BG_YELLOW = ""
        cls.BG_BLUE = ""
        cls.BOLD = ""
        cls.DIM = ""
        cls.UNDERLINE = ""
        cls.RESET = ""

    @classmethod
    def is_supported(cls) -> bool:
        """检测终端是否支持颜色"""
        if sys.platform == "win32":
            return os.environ.get("ANSICON") is not None or \
                   os.environ.get("WT_SESSION") is not None or \
                   "256color" in os.environ.get("TERM", "")
        return hasattr(sys.stdout, "isatty") and sys.stdout.isatty()


# ==================== 文件工具 ====================

def read_file(filepath: str, encoding: str = "utf-8") -> str:
    """
    读取文件内容

    Args:
        filepath: 文件路径
        encoding: 文件编码，默认为 utf-8

    Returns:
        文件内容字符串

    Raises:
        FileNotFoundError_: 文件不存在时抛出
    """
    from .exceptions import FileNotFoundError_
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError_(f"文件不存在: {filepath}")
    try:
        return path.read_text(encoding=encoding)
    except UnicodeDecodeError:
        # 尝试其他常见编码
        for enc in ["gbk", "gb2312", "latin-1"]:
            try:
                return path.read_text(encoding=enc)
            except (UnicodeDecodeError, LookupError):
                continue
        raise FileNotFoundError_(f"无法解码文件: {filepath}")


def get_file_extension(filepath: str) -> str:
    """
    获取文件扩展名（小写，不含点号）

    Args:
        filepath: 文件路径

    Returns:
        扩展名字符串，如 "jsx", "vue"
    """
    return Path(filepath).suffix.lstrip(".").lower()


def count_lines(code: str) -> int:
    """统计代码行数"""
    return len(code.splitlines())


# ==================== 框架识别 ====================

# 文件扩展名到框架类型的映射
EXTENSION_FRAMEWORK_MAP = {
    "jsx": "react",
    "tsx": "react",
    "js": "generic",
    "ts": "generic",
    "vue": "vue",
    "svelte": "svelte",
    "html": "html",
    "htm": "html",
}

# 框架对应的文件扩展名
FRAMEWORK_EXTENSIONS = {
    "react": {".jsx", ".tsx"},
    "vue": {".vue"},
    "svelte": {".svelte"},
    "html": {".html", ".htm"},
    "generic": {".js", ".ts"},
}


def detect_framework(filepath: str, code: str = "") -> str:
    """
    根据文件扩展名和内容检测框架类型

    Args:
        filepath: 文件路径
        code: 文件内容（可选，用于更精确的检测）

    Returns:
        框架类型字符串: react/vue/svelte/html/generic
    """
    ext = get_file_extension(filepath)

    # 首先根据扩展名判断（generic 除外，需要进一步检测）
    if ext in EXTENSION_FRAMEWORK_MAP and EXTENSION_FRAMEWORK_MAP[ext] != "generic":
        return EXTENSION_FRAMEWORK_MAP[ext]

    # 如果扩展名不明确或是 generic，尝试通过内容判断
    if code:
        if re.search(r"import\s+.*\s+from\s+['\"]react['\"]", code):
            return "react"
        if re.search(r"<template>", code) and re.search(r"<script", code):
            return "vue"
        if re.search(r"<script\s+[^>]*lang=['\"]svelte['\"]", code):
            return "svelte"
        if re.search(r"<!DOCTYPE\s+html|<html", code, re.IGNORECASE):
            return "html"

    return "generic"


# ==================== 严重级别工具 ====================

SEVERITY_LEVELS = {
    "error": 4,
    "warning": 3,
    "info": 2,
    "hint": 1,
}

SEVERITY_ICONS = {
    "error": "X",
    "warning": "!",
    "info": "i",
    "hint": ">",
}

SEVERITY_COLORS = {
    "error": "RED",
    "warning": "YELLOW",
    "info": "BLUE",
    "hint": "DIM",
}


def severity_to_color(severity: str) -> str:
    """获取严重级别对应的颜色属性名"""
    return SEVERITY_COLORS.get(severity, "WHITE")


def severity_meets_threshold(severity: str, threshold: str) -> bool:
    """
    判断严重级别是否满足阈值

    Args:
        severity: 当前严重级别
        threshold: 最低报告级别

    Returns:
        True 如果当前级别 >= 阈值
    """
    return SEVERITY_LEVELS.get(severity, 0) >= SEVERITY_LEVELS.get(threshold, 0)


# ==================== 文本处理 ====================

def truncate(text: str, max_length: int = 80, suffix: str = "...") -> str:
    """
    截断文本到指定长度

    Args:
        text: 原始文本
        max_length: 最大长度
        suffix: 截断后缀

    Returns:
        截断后的文本
    """
    if len(text) <= max_length:
        return text
    return text[: max_length - len(suffix)] + suffix


def get_line_at(code: str, line_num: int) -> str:
    """
    获取指定行的内容

    Args:
        code: 完整代码字符串
        line_num: 行号（从1开始）

    Returns:
        该行的内容
    """
    lines = code.splitlines()
    if 1 <= line_num <= len(lines):
        return lines[line_num - 1]
    return ""


def find_column(code: str, line_num: int, pattern: str) -> int:
    """
    在指定行中查找模式的位置（列号，从1开始）

    Args:
        code: 完整代码字符串
        line_num: 行号
        pattern: 要查找的模式

    Returns:
        列号，未找到返回0
    """
    line = get_line_at(code, line_num)
    match = re.search(pattern, line)
    return match.start() + 1 if match else 0


# ==================== 路径工具 ====================

def is_ignored_path(filepath: str, ignore_patterns: list = None) -> bool:
    """
    检查文件路径是否匹配忽略模式

    Args:
        filepath: 文件路径
        ignore_patterns: 忽略模式列表（支持 glob 风格）

    Returns:
        True 如果路径应被忽略
    """
    if not ignore_patterns:
        return False

    path = Path(filepath)
    name = path.name

    for pattern in ignore_patterns:
        # 简单的 glob 模式匹配
        if pattern.startswith("*"):
            suffix = pattern[1:]
            if name.endswith(suffix):
                return True
        elif pattern in name:
            return True

    return False


def normalize_path(filepath: str) -> str:
    """规范化文件路径"""
    return str(Path(filepath).resolve())


# ==================== Git 忽略 ====================

DEFAULT_IGNORE_DIRS = {
    "node_modules", ".git", "__pycache__", ".next", ".nuxt",
    "dist", "build", ".cache", ".output", ".svelte-kit",
    "coverage", ".venv", "venv", ".env", ".idea", ".vscode",
}

DEFAULT_IGNORE_FILES = {
    "*.min.js", "*.min.css", "*.bundle.js", "*.map",
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml",
}


def should_ignore(filepath: str) -> bool:
    """
    检查文件是否在默认忽略列表中

    Args:
        filepath: 文件路径

    Returns:
        True 如果文件应被忽略
    """
    path = Path(filepath)
    parts = set(path.parts)

    # 检查目录
    for ignore_dir in DEFAULT_IGNORE_DIRS:
        if ignore_dir in parts:
            return True

    # 检查文件名模式
    name = path.name
    for pattern in DEFAULT_IGNORE_FILES:
        if pattern.startswith("*"):
            if name.endswith(pattern[1:]):
                return True
        elif name == pattern:
            return True

    return False
