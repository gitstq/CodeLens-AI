"""
CodeLens-AI - AI 生成代码智能诊断引擎

一个零依赖的 Python 代码诊断工具，专门用于检测 AI 生成代码中的质量问题。
支持 React、Vue、Svelte、HTML 等前端框架的代码分析。
"""

__version__ = "1.0.0"
__author__ = "CodeLens-AI Team"
__description__ = "AI 生成代码智能诊断引擎"

from .analyzer import CodeAnalyzer, AnalysisResult, ProjectAnalysisResult
from .config import Config
from .scanner import FileScanner, ScanResult
from .reporter import get_reporter, TerminalReporter, JSONReporter, HTMLReporter
from .rules.base import Diagnostic, DiagnosticRule, RuleRegistry
from .rules import create_registry
from .exceptions import (
    CodeLensError,
    ConfigError,
    RuleError,
    ScanError,
    AnalysisError,
    ReportError,
)

__all__ = [
    "__version__",
    "CodeAnalyzer",
    "AnalysisResult",
    "ProjectAnalysisResult",
    "Config",
    "FileScanner",
    "ScanResult",
    "get_reporter",
    "TerminalReporter",
    "JSONReporter",
    "HTMLReporter",
    "Diagnostic",
    "DiagnosticRule",
    "RuleRegistry",
    "create_registry",
    "CodeLensError",
    "ConfigError",
    "RuleError",
    "ScanError",
    "AnalysisError",
    "ReportError",
]
