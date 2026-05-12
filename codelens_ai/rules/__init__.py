"""
CodeLens-AI 规则包初始化
导出所有规则模块和规则注册表
"""

from .base import Diagnostic, DiagnosticRule, RuleRegistry


def create_registry() -> RuleRegistry:
    """
    创建并填充规则注册表
    注册所有内置规则

    Returns:
        填充好的规则注册表
    """
    from .react_rules import ReactRules
    from .vue_rules import VueRules
    from .svelte_rules import SvelteRules
    from .html_rules import HTMLRules
    from .ai_patterns import AIPatternRules
    from .security import SecurityRules

    registry = RuleRegistry()

    # 注册所有规则模块
    rule_modules = [
        ReactRules(),
        VueRules(),
        SvelteRules(),
        HTMLRules(),
        AIPatternRules(),
        SecurityRules(),
    ]

    for module in rule_modules:
        for rule in module.get_rules():
            registry.register(rule)

    return registry


__all__ = [
    "Diagnostic",
    "DiagnosticRule",
    "RuleRegistry",
    "create_registry",
]
