"""
CodeLens-AI 代码分析引擎核心模块
负责协调文件扫描和规则检查，生成分析结果
"""

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from .config import Config
from .exceptions import AnalysisError
from .rules.base import Diagnostic, DiagnosticRule, RuleRegistry
from .rules import create_registry
from .scanner import FileScanner, ScanResult
from .utils import (
    read_file,
    detect_framework,
    severity_meets_threshold,
    SEVERITY_LEVELS,
)


@dataclass
class AnalysisResult:
    """
    分析结果数据类
    包含单个文件的分析结果
    """
    filepath: str = ""                    # 文件路径
    framework: str = ""                   # 检测到的框架类型
    total_lines: int = 0                  # 总行数
    diagnostics: List[Diagnostic] = field(default_factory=list)  # 诊断结果列表
    error_count: int = 0                  # 错误数量
    warning_count: int = 0                # 警告数量
    info_count: int = 0                   # 信息数量
    hint_count: int = 0                   # 提示数量
    scan_time: float = 0.0                # 分析耗时（秒）

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "filepath": self.filepath,
            "framework": self.framework,
            "total_lines": self.total_lines,
            "diagnostics": [d.to_dict() for d in self.diagnostics],
            "summary": {
                "errors": self.error_count,
                "warnings": self.warning_count,
                "info": self.info_count,
                "hints": self.hint_count,
                "total": len(self.diagnostics),
            },
            "scan_time": self.scan_time,
        }


@dataclass
class ProjectAnalysisResult:
    """
    项目分析结果数据类
    包含整个项目/目录的分析结果
    """
    files: List[AnalysisResult] = field(default_factory=list)
    total_files: int = 0
    total_diagnostics: int = 0
    total_errors: int = 0
    total_warnings: int = 0
    total_info: int = 0
    total_hints: int = 0
    scan_time: float = 0.0

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "total_files": self.total_files,
            "total_diagnostics": self.total_diagnostics,
            "summary": {
                "errors": self.total_errors,
                "warnings": self.total_warnings,
                "info": self.total_info,
                "hints": self.total_hints,
                "total": self.total_diagnostics,
            },
            "files": [f.to_dict() for f in self.files],
            "scan_time": self.scan_time,
        }

    @property
    def has_errors(self) -> bool:
        """是否存在错误级别的问题"""
        return self.total_errors > 0

    @property
    def exit_code(self) -> int:
        """
        获取 CI/CD 退出码
        0: 无问题
        1: 有警告
        2: 有错误
        """
        if self.total_errors > 0:
            return 2
        if self.total_warnings > 0:
            return 1
        return 0


class CodeAnalyzer:
    """
    代码分析引擎
    协调文件扫描和规则检查
    """

    def __init__(self, config: Optional[Config] = None):
        """
        初始化代码分析引擎

        Args:
            config: 配置对象，为 None 时使用默认配置
        """
        self.config = config or Config()
        self.registry = create_registry()
        self.scanner = FileScanner(
            max_file_size=self.config.max_file_size,
            exclude_dirs=self.config.exclude_dirs,
            exclude_files=self.config.exclude_files,
            framework_filter=self.config.framework if self.config.framework != "auto" else None,
        )

        # 应用配置：禁用/启用规则
        self._apply_config()

    def _apply_config(self) -> None:
        """应用配置中的规则启用/禁用设置"""
        for rule_id in self.config.disabled_rules:
            rule = self.registry.get_rule(rule_id)
            if rule:
                rule.enabled = False

        # 应用严重级别覆盖
        for rule_id, severity in self.config.severity_overrides.items():
            rule = self.registry.get_rule(rule_id)
            if rule:
                rule.severity = severity

    def analyze_file(self, filepath: str) -> AnalysisResult:
        """
        分析单个文件

        Args:
            filepath: 文件路径

        Returns:
            AnalysisResult 分析结果
        """
        import time
        start_time = time.time()

        # 读取文件
        try:
            code = read_file(filepath)
        except Exception as e:
            raise AnalysisError(f"无法读取文件 {filepath}: {e}")

        # 检测框架
        framework = detect_framework(filepath, code)

        # 获取适用的规则
        rules = self._get_applicable_rules(framework)

        # 执行规则检查
        diagnostics = []
        for rule in rules:
            if not self.config.is_rule_enabled(rule.id):
                continue

            try:
                results = rule.check(code, filepath)
                for diag in results:
                    # 应用严重级别覆盖
                    effective_severity = self.config.get_rule_severity(
                        rule.id, diag.severity
                    )
                    diag.severity = effective_severity
                    diag.filepath = filepath

                    # 检查是否满足严重级别阈值
                    if severity_meets_threshold(diag.severity, self.config.severity):
                        # 添加代码片段
                        if not diag.code_snippet and diag.line > 0:
                            lines = code.splitlines()
                            if 1 <= diag.line <= len(lines):
                                diag.code_snippet = lines[diag.line - 1].strip()

                        diagnostics.append(diag)
            except Exception:
                # 规则执行出错时跳过，不影响其他规则
                continue

        # 统计
        elapsed = time.time() - start_time
        result = AnalysisResult(
            filepath=filepath,
            framework=framework,
            total_lines=len(code.splitlines()),
            diagnostics=diagnostics,
            error_count=sum(1 for d in diagnostics if d.severity == "error"),
            warning_count=sum(1 for d in diagnostics if d.severity == "warning"),
            info_count=sum(1 for d in diagnostics if d.severity == "info"),
            hint_count=sum(1 for d in diagnostics if d.severity == "hint"),
            scan_time=elapsed,
        )

        return result

    def analyze_code(self, code: str, filepath: str = "<string>", framework: str = "auto") -> AnalysisResult:
        """
        分析代码字符串

        Args:
            code: 代码字符串
            filepath: 虚拟文件路径（用于规则检测）
            framework: 指定框架类型

        Returns:
            AnalysisResult 分析结果
        """
        import time
        start_time = time.time()

        # 检测框架
        if framework == "auto":
            framework = detect_framework(filepath, code)

        # 获取适用的规则
        rules = self._get_applicable_rules(framework)

        # 执行规则检查
        diagnostics = []
        for rule in rules:
            if not self.config.is_rule_enabled(rule.id):
                continue

            try:
                results = rule.check(code, filepath)
                for diag in results:
                    effective_severity = self.config.get_rule_severity(
                        rule.id, diag.severity
                    )
                    diag.severity = effective_severity
                    diag.filepath = filepath

                    if severity_meets_threshold(diag.severity, self.config.severity):
                        if not diag.code_snippet and diag.line > 0:
                            lines = code.splitlines()
                            if 1 <= diag.line <= len(lines):
                                diag.code_snippet = lines[diag.line - 1].strip()
                        diagnostics.append(diag)
            except Exception:
                continue

        elapsed = time.time() - start_time
        result = AnalysisResult(
            filepath=filepath,
            framework=framework,
            total_lines=len(code.splitlines()),
            diagnostics=diagnostics,
            error_count=sum(1 for d in diagnostics if d.severity == "error"),
            warning_count=sum(1 for d in diagnostics if d.severity == "warning"),
            info_count=sum(1 for d in diagnostics if d.severity == "info"),
            hint_count=sum(1 for d in diagnostics if d.severity == "hint"),
            scan_time=elapsed,
        )

        return result

    def analyze_path(self, path: str) -> ProjectAnalysisResult:
        """
        分析文件或目录

        Args:
            path: 文件或目录路径

        Returns:
            ProjectAnalysisResult 项目分析结果
        """
        import time
        start_time = time.time()

        target = Path(path)
        results = []

        if target.is_file():
            result = self.analyze_file(str(target))
            results.append(result)
        elif target.is_dir():
            # 扫描目录
            scan_results = self.scanner.scan(str(target))
            for sr in scan_results:
                try:
                    result = self.analyze_file(sr.filepath)
                    results.append(result)
                except Exception:
                    continue
        else:
            raise AnalysisError(f"路径不存在: {path}")

        # 汇总
        elapsed = time.time() - start_time
        project_result = ProjectAnalysisResult(
            files=results,
            total_files=len(results),
            total_diagnostics=sum(len(r.diagnostics) for r in results),
            total_errors=sum(r.error_count for r in results),
            total_warnings=sum(r.warning_count for r in results),
            total_info=sum(r.info_count for r in results),
            total_hints=sum(r.hint_count for r in results),
            scan_time=elapsed,
        )

        return project_result

    def _get_applicable_rules(self, framework: str) -> List[DiagnosticRule]:
        """
        获取适用于指定框架的规则

        Args:
            framework: 框架类型

        Returns:
            适用的规则列表
        """
        rules = self.registry.get_rules_by_framework(framework)
        # 也包含 generic 规则
        generic_rules = self.registry.get_rules_by_framework("generic")
        # 去重
        existing_ids = {r.id for r in rules}
        for rule in generic_rules:
            if rule.id not in existing_ids:
                rules.append(rule)
        return rules

    def get_rule_list(self) -> List[dict]:
        """
        获取所有可用规则的列表

        Returns:
            规则信息字典列表
        """
        rules = []
        for rule in self.registry.get_all_rules():
            rules.append({
                "id": rule.id,
                "name": rule.name,
                "severity": rule.severity,
                "category": rule.category,
                "framework": rule.framework,
                "description": rule.description,
                "enabled": self.config.is_rule_enabled(rule.id),
            })
        return rules

    def get_rule_count(self) -> int:
        """获取启用的规则总数"""
        return sum(
            1 for rule in self.registry.get_all_rules()
            if self.config.is_rule_enabled(rule.id)
        )
