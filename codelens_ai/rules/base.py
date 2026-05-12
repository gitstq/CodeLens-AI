"""
CodeLens-AI 规则基类模块
定义诊断规则的数据结构和基类
"""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Diagnostic:
    """
    诊断结果数据类
    表示代码中发现的一个问题
    """
    rule_id: str                    # 规则ID，如 "react-001"
    rule_name: str                  # 规则名称
    severity: str                   # 严重级别: error/warning/info/hint
    category: str                   # 分类: performance/security/accessibility/best-practice/ai-pattern
    message: str                    # 问题描述
    line: int = 0                   # 行号（从1开始）
    column: int = 0                 # 列号（从1开始）
    end_line: int = 0               # 结束行号
    end_column: int = 0             # 结束列号
    fix_suggestion: str = ""        # 修复建议
    filepath: str = ""              # 文件路径
    code_snippet: str = ""          # 相关代码片段

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "rule_id": self.rule_id,
            "rule_name": self.rule_name,
            "severity": self.severity,
            "category": self.category,
            "message": self.message,
            "line": self.line,
            "column": self.column,
            "end_line": self.end_line,
            "end_column": self.end_column,
            "fix_suggestion": self.fix_suggestion,
            "filepath": self.filepath,
            "code_snippet": self.code_snippet,
        }


class DiagnosticRule:
    """
    诊断规则基类
    所有具体的诊断规则都应继承此类
    """

    # 规则标识符
    id: str = ""
    # 规则名称
    name: str = ""
    # 严重级别: error/warning/info/hint
    severity: str = "warning"
    # 分类: performance/security/accessibility/best-practice/ai-pattern
    category: str = "best-practice"
    # 问题描述
    description: str = ""
    # 修复建议
    fix_suggestion: str = ""
    # 适用框架: react/vue/svelte/html/generic
    framework: str = "generic"
    # 是否启用
    enabled: bool = True

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        """
        检查代码，返回诊断结果列表

        Args:
            code: 要检查的代码字符串
            filepath: 文件路径（可选，用于更精确的诊断）

        Returns:
            诊断结果列表
        """
        raise NotImplementedError("子类必须实现 check 方法")

    def _create_diagnostic(
        self,
        message: str = "",
        line: int = 0,
        column: int = 0,
        end_line: int = 0,
        end_column: int = 0,
        code_snippet: str = "",
        filepath: str = "",
    ) -> Diagnostic:
        """
        创建诊断结果的便捷方法

        Args:
            message: 问题描述（可选，默认使用规则描述）
            line: 行号
            column: 列号
            end_line: 结束行号
            end_column: 结束列号
            code_snippet: 代码片段
            filepath: 文件路径

        Returns:
            Diagnostic 实例
        """
        return Diagnostic(
            rule_id=self.id,
            rule_name=self.name,
            severity=self.severity,
            category=self.category,
            message=message or self.description,
            line=line,
            column=column,
            end_line=end_line or line,
            end_column=end_column or column,
            fix_suggestion=self.fix_suggestion,
            filepath=filepath,
            code_snippet=code_snippet,
        )


class RuleRegistry:
    """
    规则注册表
    管理所有可用的诊断规则
    """

    def __init__(self):
        self._rules: dict = {}  # {rule_id: rule_instance}

    def register(self, rule: DiagnosticRule) -> None:
        """
        注册一条规则

        Args:
            rule: 诊断规则实例
        """
        if rule.id:
            self._rules[rule.id] = rule

    def unregister(self, rule_id: str) -> None:
        """
        注销一条规则

        Args:
            rule_id: 规则ID
        """
        self._rules.pop(rule_id, None)

    def get_rule(self, rule_id: str) -> Optional[DiagnosticRule]:
        """
        获取指定规则

        Args:
            rule_id: 规则ID

        Returns:
            规则实例，未找到返回 None
        """
        return self._rules.get(rule_id)

    def get_rules_by_framework(self, framework: str) -> List[DiagnosticRule]:
        """
        获取指定框架的所有规则

        Args:
            framework: 框架类型

        Returns:
            规则列表
        """
        return [
            rule for rule in self._rules.values()
            if rule.framework in (framework, "generic") and rule.enabled
        ]

    def get_all_rules(self) -> List[DiagnosticRule]:
        """获取所有已注册的规则"""
        return list(self._rules.values())

    def get_rules_by_category(self, category: str) -> List[DiagnosticRule]:
        """
        获取指定分类的所有规则

        Args:
            category: 分类名称

        Returns:
            规则列表
        """
        return [
            rule for rule in self._rules.values()
            if rule.category == category and rule.enabled
        ]

    def get_rules_by_severity(self, severity: str) -> List[DiagnosticRule]:
        """
        获取指定严重级别的所有规则

        Args:
            severity: 严重级别

        Returns:
            规则列表
        """
        return [
            rule for rule in self._rules.values()
            if rule.severity == severity and rule.enabled
        ]

    @property
    def rule_count(self) -> int:
        """已注册的规则总数"""
        return len(self._rules)

    def __len__(self) -> int:
        return self.rule_count

    def __contains__(self, rule_id: str) -> bool:
        return rule_id in self._rules

    def __iter__(self):
        return iter(self._rules.values())
