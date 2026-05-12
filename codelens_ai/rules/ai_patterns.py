"""
CodeLens-AI AI 代码特征识别规则模块
包含 10+ 条用于识别 AI 生成代码特征的规则
"""

import re
from typing import List
from .base import DiagnosticRule, Diagnostic


class AIRule001_ExcessiveComments(DiagnosticRule):
    """ai-001: 过度注释"""

    def __init__(self):
        self.id = "ai-001"
        self.name = "过度注释"
        self.severity = "info"
        self.category = "ai-pattern"
        self.description = "注释密度过高是 AI 生成代码的常见特征，过多的注释反而降低可读性"
        self.fix_suggestion = "保留关键注释，移除描述显而易见逻辑的冗余注释"
        self.framework = "generic"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        total_lines = len([l for l in lines if l.strip()])
        comment_lines = len([l for l in lines if l.strip().startswith(("//", "#", "*", "/*", "<!--"))])

        if total_lines > 0:
            ratio = comment_lines / total_lines
            if ratio > 0.3:
                results.append(self._create_diagnostic(
                    message=f"注释密度为 {ratio:.0%}（{comment_lines}/{total_lines}），AI 生成代码通常注释过多",
                    line=1,
                    filepath=filepath,
                ))

        return results


class AIRule002_RedundantWrapper(DiagnosticRule):
    """ai-002: 冗余包装函数"""

    def __init__(self):
        self.id = "ai-002"
        self.name = "冗余包装函数"
        self.severity = "info"
        self.category = "ai-pattern"
        self.description = "存在不必要的函数包装层，这是 AI 生成代码的常见模式"
        self.fix_suggestion = "简化函数调用链，移除不必要的包装层"
        self.framework = "generic"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        for i, line in enumerate(lines):
            # 匹配简单的包装函数模式
            if re.search(r"function\s+\w+\s*\([^)]*\)\s*\{\s*return\s+\w+\s*\([^)]*\)\s*;?\s*\}", line):
                results.append(self._create_diagnostic(
                    message="检测到冗余的包装函数，函数体仅包含一个 return 语句",
                    line=i + 1,
                    code_snippet=line.strip(),
                    filepath=filepath,
                ))

        return results


class AIRule003_UnnaturalErrorHandling(DiagnosticRule):
    """ai-003: 不自然的错误处理模式"""

    def __init__(self):
        self.id = "ai-003"
        self.name = "不自然的错误处理"
        self.severity = "info"
        self.category = "ai-pattern"
        self.description = "错误处理模式过于模板化，如每个函数都有 try-catch 且错误消息格式完全一致"
        self.fix_suggestion = "根据实际需求调整错误处理策略，避免机械式的 try-catch"
        self.framework = "generic"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        try_catch_count = sum(1 for line in lines if re.search(r"\btry\s*\{", line))
        catch_patterns = set()

        for line in lines:
            match = re.search(r"catch\s*\([^)]*\)\s*\{\s*(?:console\.error\(['\"]([^'\"]+)['\"])", line)
            if match:
                catch_patterns.add(match.group(1))

        # 如果有多个 try-catch 且错误消息格式一致
        if try_catch_count >= 3 and len(catch_patterns) >= 2:
            results.append(self._create_diagnostic(
                message=f"检测到 {try_catch_count} 个 try-catch 块，错误处理模式过于模板化",
                line=1,
                filepath=filepath,
            ))

        return results


class AIRule004_ExcessiveTryCatch(DiagnosticRule):
    """ai-004: 过度使用 try-catch"""

    def __init__(self):
        self.id = "ai-004"
        self.name = "过度使用try-catch"
        self.severity = "warning"
        self.category = "ai-pattern"
        self.description = "过度使用 try-catch 是 AI 生成代码的常见特征，过多的异常处理增加了代码复杂度"
        self.fix_suggestion = "只在可能出错的关键位置使用 try-catch，其他地方让错误自然传播"
        self.framework = "generic"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        try_catch_count = sum(1 for line in lines if re.search(r"\btry\s*\{", line))
        total_lines = len([l for l in lines if l.strip()])

        if total_lines > 0 and try_catch_count > total_lines * 0.1:
            results.append(self._create_diagnostic(
                message=f"try-catch 使用密度过高（{try_catch_count}/{total_lines}），AI 生成代码常过度使用异常处理",
                line=1,
                filepath=filepath,
            ))

        return results


class AIRule005_MechanicalConditionals(DiagnosticRule):
    """ai-005: 机械式的条件判断"""

    def __init__(self):
        self.id = "ai-005"
        self.name = "机械式条件判断"
        self.severity = "info"
        self.category = "ai-pattern"
        self.description = "检测到机械式的条件判断模式，如每个函数开头都有相同的参数验证逻辑"
        self.fix_suggestion = "使用参数验证库或中间件统一处理，避免重复的验证代码"
        self.framework = "generic"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        # 检测重复的参数验证模式
        validation_patterns = []
        for line in lines:
            match = re.search(r"if\s*\(!\w+\s*(?:===?\s*null|===?\s*undefined|===?\s*''|\|\|)", line)
            if match:
                validation_patterns.append(match.group(0))

        # 如果有多个相同的验证模式
        if len(validation_patterns) >= 3:
            unique_patterns = set(validation_patterns)
            if len(unique_patterns) < len(validation_patterns) * 0.5:
                results.append(self._create_diagnostic(
                    message=f"检测到 {len(validation_patterns)} 个相似的参数验证模式，建议统一处理",
                    line=1,
                    filepath=filepath,
                ))

        return results


class AIRule006_UnnecessaryIntermediateVars(DiagnosticRule):
    """ai-006: 不必要的中间变量"""

    def __init__(self):
        self.id = "ai-006"
        self.name = "不必要的中间变量"
        self.severity = "hint"
        self.category = "ai-pattern"
        self.description = "存在只使用一次的中间变量，这是 AI 生成代码的常见特征"
        self.fix_suggestion = "内联只使用一次的中间变量，简化代码"
        self.framework = "generic"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        for i, line in enumerate(lines):
            # 匹配 const/let/var 声明
            match = re.search(r"(?:const|let|var)\s+(\w+)\s*=\s*(.+?)(?:;|$)", line)
            if match:
                var_name = match.group(1)
                var_value = match.group(2).strip()

                # 统计变量使用次数
                usage_count = len(re.findall(rf"\b{var_name}\b", code))
                # 减去声明本身
                if usage_count <= 2 and var_name not in ("i", "j", "k", "e", "err", "error", "result", "data"):
                    # 排除复杂表达式
                    if len(var_value) < 50:
                        results.append(self._create_diagnostic(
                            message=f"变量 '{var_name}' 只使用了一次，可以考虑内联",
                            line=i + 1,
                            code_snippet=line.strip(),
                            filepath=filepath,
                        ))

        return results[:5]  # 限制报告数量

        return results


class AIRule007_OverAbstraction(DiagnosticRule):
    """ai-007: 过度抽象"""

    def __init__(self):
        self.id = "ai-007"
        self.name = "过度抽象"
        self.severity = "info"
        self.category = "ai-pattern"
        self.description = "代码过度抽象，创建了过多的辅助函数和工具类，增加了理解难度"
        self.fix_suggestion = "减少不必要的抽象层，保持代码简单直接"
        self.framework = "generic"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        # 统计函数/方法数量
        func_count = sum(1 for line in lines if re.search(
            r"(?:function\s+\w+|(?:const|let|var)\s+\w+\s*=\s*(?:\([^)]*\)|\w+)\s*=>)", line
        ))
        total_lines = len([l for l in lines if l.strip()])

        if total_lines > 0 and func_count > 0:
            ratio = func_count / total_lines
            if ratio > 0.15 and func_count > 5:
                results.append(self._create_diagnostic(
                    message=f"函数密度过高（{func_count} 个函数/{total_lines} 行），可能存在过度抽象",
                    line=1,
                    filepath=filepath,
                ))

        return results


class AIRule008_MagicNumbers(DiagnosticRule):
    """ai-008: 硬编码的魔法数字"""

    def __init__(self):
        self.id = "ai-008"
        self.name = "硬编码魔法数字"
        self.severity = "hint"
        self.category = "ai-pattern"
        self.description = "代码中存在硬编码的数字常量，缺乏语义化命名"
        self.fix_suggestion = "将魔法数字提取为命名常量，提高代码可读性"
        self.framework = "generic"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        # 常见的不需要提取的数字
        common_numbers = {0, 1, -1, 2, 10, 100, 1000, 60, 24, 365, 0.5}

        for i, line in enumerate(lines):
            # 跳过注释和字符串
            stripped = line.strip()
            if stripped.startswith(("//", "#", "*", "/*", "<!--")):
                continue

            # 查找数字
            numbers = re.findall(r"(?<![.\w])(\d+\.?\d*)(?![.\w])", line)
            for num_str in numbers:
                try:
                    num = float(num_str)
                    if num not in common_numbers and num != int(num) if "." in num_str else num not in common_numbers:
                        # 排除 CSS 属性中的数字
                        if not re.search(r"(?:px|em|rem|%|vh|vw|deg|s|ms)\s*[;,{]", line):
                            results.append(self._create_diagnostic(
                                message=f"硬编码数字 '{num_str}' 建议提取为命名常量",
                                line=i + 1,
                                code_snippet=line.strip(),
                                filepath=filepath,
                            ))
                            break  # 每行只报告一个
                except ValueError:
                    pass

        return results[:5]  # 限制报告数量

        return results


class AIRule009_RepetitivePatterns(DiagnosticRule):
    """ai-009: 重复的代码模式"""

    def __init__(self):
        self.id = "ai-009"
        self.name = "重复代码模式"
        self.severity = "warning"
        self.category = "ai-pattern"
        self.description = "检测到高度重复的代码模式，AI 生成代码常出现机械式的重复结构"
        self.fix_suggestion = "提取重复代码为函数或组件，遵循 DRY 原则"
        self.framework = "generic"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        # 简单的重复行检测
        line_patterns = {}
        for line in lines:
            stripped = line.strip()
            if len(stripped) > 20:  # 只检查有意义的行
                # 标准化：替换变量名
                normalized = re.sub(r"\b\w{3,}\b", "X", stripped)
                if normalized in line_patterns:
                    line_patterns[normalized].append(stripped)
                else:
                    line_patterns[normalized] = [stripped]

        for pattern, occurrences in line_patterns.items():
            if len(occurrences) >= 3:
                results.append(self._create_diagnostic(
                    message=f"检测到 {len(occurrences)} 处相似的代码模式，建议提取为函数或组件",
                    line=1,
                    filepath=filepath,
                ))
                break  # 只报告一次

        return results


class AIRule010_UnnaturalStructure(DiagnosticRule):
    """ai-010: 不自然的代码结构"""

    def __init__(self):
        self.id = "ai-010"
        self.name = "不自然的代码结构"
        self.severity = "info"
        self.category = "ai-pattern"
        self.description = "代码结构过于工整和对称，缺乏人类编码的自然变化特征"
        self.fix_suggestion = "根据实际需求调整代码结构，使其更自然"
        self.framework = "generic"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        # 检查代码行长度是否过于一致
        code_lines = [len(l) for l in lines if l.strip() and not l.strip().startswith(("//", "#", "*"))]
        if len(code_lines) >= 10:
            avg_len = sum(code_lines) / len(code_lines)
            variance = sum((l - avg_len) ** 2 for l in code_lines) / len(code_lines)
            std_dev = variance ** 0.5

            # 如果标准差很小，说明行长度过于一致
            if std_dev < avg_len * 0.2:
                results.append(self._create_diagnostic(
                    message="代码行长度过于一致，这是 AI 生成代码的常见特征",
                    line=1,
                    filepath=filepath,
                ))

        # 检查是否每个函数都有注释
        func_count = 0
        commented_func_count = 0
        for i, line in enumerate(lines):
            if re.search(r"(?:function\s+\w+|(?:const|let|var)\s+\w+\s*=\s*(?:\([^)]*\)|\w+)\s*=>)", line):
                func_count += 1
                # 检查前一行是否有注释
                if i > 0 and lines[i - 1].strip().startswith(("//", "#", "*", "/*")):
                    commented_func_count += 1

        if func_count >= 3 and commented_func_count == func_count:
            results.append(self._create_diagnostic(
                message="每个函数都有注释，这种过于工整的注释模式是 AI 生成代码的常见特征",
                line=1,
                filepath=filepath,
            ))

        return results


class AIRule011_TemplateLiteralComments(DiagnosticRule):
    """ai-011: 模板化的注释风格"""

    def __init__(self):
        self.id = "ai-011"
        self.name = "模板化注释风格"
        self.severity = "hint"
        self.category = "ai-pattern"
        self.description = "注释风格过于模板化，如每个函数都有相同格式的 JSDoc 注释"
        self.fix_suggestion = "只在需要时添加注释，避免机械式的文档注释"
        self.framework = "generic"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        # 检测 JSDoc 风格注释
        jsdoc_pattern = re.compile(r"/\*\*\s*\n\s*\*\s*@\w+\s+\w+")
        jsdoc_matches = jsdoc_pattern.findall(code)

        if len(jsdoc_matches) >= 3:
            results.append(self._create_diagnostic(
                message=f"检测到 {len(jsdoc_matches)} 个 JSDoc 注释块，AI 生成代码常过度使用文档注释",
                line=1,
                filepath=filepath,
            ))

        return results


class AIPatternRules:
    """AI 代码特征识别规则集合"""

    def get_rules(self) -> List[DiagnosticRule]:
        """获取所有 AI 代码特征识别规则"""
        return [
            AIRule001_ExcessiveComments(),
            AIRule002_RedundantWrapper(),
            AIRule003_UnnaturalErrorHandling(),
            AIRule004_ExcessiveTryCatch(),
            AIRule005_MechanicalConditionals(),
            AIRule006_UnnecessaryIntermediateVars(),
            AIRule007_OverAbstraction(),
            AIRule008_MagicNumbers(),
            AIRule009_RepetitivePatterns(),
            AIRule010_UnnaturalStructure(),
            AIRule011_TemplateLiteralComments(),
        ]
