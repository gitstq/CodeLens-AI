"""
CodeLens-AI Svelte 诊断规则模块
包含 10+ 条 Svelte 组件代码质量检测规则
"""

import re
from typing import List
from .base import DiagnosticRule, Diagnostic


class SvelteRule001_MissingKey(DiagnosticRule):
    """svelte-001: each 块缺少 key"""

    def __init__(self):
        self.id = "svelte-001"
        self.name = "each块缺少key"
        self.severity = "warning"
        self.category = "best-practice"
        self.description = "{#each} 块缺少 key 表达式，可能导致 DOM 操作异常"
        self.fix_suggestion = "为 {#each} 添加 (item) 形式的 key 表达式"
        self.framework = "svelte"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        for i, line in enumerate(lines):
            if "{#each" in line and ")" not in line.split("as")[0] if "as" in line else ")" not in line:
                # 检查是否有 key
                if "(" not in line or line.count("(") < 2:
                    results.append(self._create_diagnostic(
                        message="{#each} 块缺少 key 表达式，可能导致 DOM 操作异常",
                        line=i + 1,
                        code_snippet=line.strip(),
                        filepath=filepath,
                    ))

        return results


class SvelteRule002_UnreactiveAssignment(DiagnosticRule):
    """svelte-002: 未使用 $: 的响应式声明"""

    def __init__(self):
        self.id = "svelte-002"
        self.name = "未使用响应式声明"
        self.severity = "warning"
        self.category = "best-practice"
        self.description = "依赖响应式变量的派生值未使用 $: 声明，不会自动更新"
        self.fix_suggestion = "使用 $: 声明派生值，如 $: doubled = count * 2"
        self.framework = "svelte"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        # 查找 let/const 声明中引用了其他变量的情况
        reactive_vars = set()
        for line in lines:
            if re.search(r"\$\w+\s*=", line) or re.search(r"\$\:\s*\w+\s*=", line):
                match = re.search(r"\$?\:?\s*(\w+)\s*=", line)
                if match:
                    reactive_vars.add(match.group(1))

        for i, line in enumerate(lines):
            if re.match(r"\s*(let|const)\s+\w+\s*=", line):
                # 检查是否引用了响应式变量
                for var in reactive_vars:
                    if re.search(rf"\b{var}\b", line) and "$:" not in line:
                        results.append(self._create_diagnostic(
                            message=f"变量引用了响应式变量 '{var}' 但未使用 $: 声明，不会自动更新",
                            line=i + 1,
                            code_snippet=line.strip(),
                            filepath=filepath,
                        ))
                        break

        return results


class SvelteRule003_OversizedComponent(DiagnosticRule):
    """svelte-003: 过大的组件"""

    def __init__(self):
        self.id = "svelte-003"
        self.name = "过大的组件"
        self.severity = "warning"
        self.category = "best-practice"
        self.description = "组件代码超过 200 行，建议拆分"
        self.fix_suggestion = "将组件拆分为更小的子组件，提取可复用逻辑到独立模块"
        self.framework = "svelte"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        line_count = len(code.splitlines())

        if line_count > 200:
            results.append(self._create_diagnostic(
                message=f"组件有 {line_count} 行代码，超过建议的 200 行上限",
                line=200,
                filepath=filepath,
            ))

        return results


class SvelteRule004_UnusedReactiveStatement(DiagnosticRule):
    """svelte-004: 未使用的响应式语句"""

    def __init__(self):
        self.id = "svelte-004"
        self.name = "未使用的响应式语句"
        self.severity = "hint"
        self.category = "best-practice"
        self.description = "$: 声明的响应式变量未被使用"
        self.fix_suggestion = "移除未使用的响应式声明"
        self.framework = "svelte"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        reactive_vars = {}
        for i, line in enumerate(lines):
            match = re.search(r"\$:\s*(\w+)\s*=", line)
            if match:
                var_name = match.group(1)
                reactive_vars[var_name] = i + 1

        for var_name, line_num in reactive_vars.items():
            usage_count = len(re.findall(rf"\b{var_name}\b", code))
            if usage_count <= 1:
                results.append(self._create_diagnostic(
                    message=f"响应式变量 '{var_name}' 已声明但未使用",
                    line=line_num,
                    filepath=filepath,
                ))

        return results


class SvelteRule005_DirectDOMManipulation(DiagnosticRule):
    """svelte-005: 直接 DOM 操作"""

    def __init__(self):
        self.id = "svelte-005"
        self.name = "直接DOM操作"
        self.severity = "warning"
        self.category = "best-practice"
        self.description = "在 Svelte 中直接操作 DOM 通常是不必要的，应使用绑定和指令"
        self.fix_suggestion = "使用 Svelte 的 bind: 指令或 use:action 替代直接 DOM 操作"
        self.framework = "svelte"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        dom_methods = [
            "querySelector", "getElementById", "getElementsByClassName",
            "createElement", "appendChild", "removeChild", "innerHTML",
            "addEventListener", "removeEventListener",
        ]

        for i, line in enumerate(lines):
            for method in dom_methods:
                if method in line and "bind:" not in line:
                    results.append(self._create_diagnostic(
                        message=f"检测到直接 DOM 操作 '{method}'，建议使用 Svelte 绑定或指令替代",
                        line=i + 1,
                        code_snippet=line.strip(),
                        filepath=filepath,
                    ))
                    break

        return results


class SvelteRule006_MissingActionCleanup(DiagnosticRule):
    """svelte-006: use:action 缺少清理函数"""

    def __init__(self):
        self.id = "svelte-006"
        self.name = "action缺少清理函数"
        self.severity = "warning"
        self.category = "best-practice"
        self.description = "use:action 指令的函数未返回清理函数，可能导致内存泄漏"
        self.fix_suggestion = "在 action 函数中返回一个清理函数，用于在元素销毁时执行清理"
        self.framework = "svelte"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        for i, line in enumerate(lines):
            if re.search(r"use:\w+", line):
                # 查找 action 函数定义
                action_name = re.search(r"use:(\w+)", line).group(1)
                for j, l in enumerate(lines):
                    if re.search(rf"function\s+{action_name}\s*\(", l):
                        # 检查是否有 return 语句
                        block_end = min(j + 20, len(lines))
                        block = "\n".join(lines[j:block_end])
                        if "return" not in block:
                            results.append(self._create_diagnostic(
                                message=f"action '{action_name}' 缺少返回清理函数，可能导致内存泄漏",
                                line=j + 1,
                                code_snippet=l.strip(),
                                filepath=filepath,
                            ))
                        break

        return results


class SvelteRule007_UnnecessaryStoreSubscription(DiagnosticRule):
    """svelte-007: 不必要的 store 订阅"""

    def __init__(self):
        self.id = "svelte-007"
        self.name = "不必要的store订阅"
        self.severity = "hint"
        self.category = "best-practice"
        self.description = "在 Svelte 中可以直接使用 $store 语法自动订阅，无需手动 subscribe"
        self.fix_suggestion = "使用 $store 语法替代 store.subscribe()"
        self.framework = "svelte"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        for i, line in enumerate(lines):
            if ".subscribe(" in line:
                results.append(self._create_diagnostic(
                    message="建议使用 $store 语法替代手动 subscribe()",
                    line=i + 1,
                    code_snippet=line.strip(),
                    filepath=filepath,
                ))

        return results


class SvelteRule008_EventHandlerNaming(DiagnosticRule):
    """svelte-008: 事件处理器命名不规范"""

    def __init__(self):
        self.id = "svelte-008"
        self.name = "事件处理器命名不规范"
        self.severity = "hint"
        self.category = "best-practice"
        self.description = "事件处理器应以 on 前缀命名，如 handleClick"
        self.fix_suggestion = "将事件处理器命名为 on + 事件名，如 on:click={handleClick}"
        self.framework = "svelte"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        for i, line in enumerate(lines):
            if re.search(r"on:\w+\s*=\s*\{(\w+)\}", line):
                match = re.search(r"on:\w+\s*=\s*\{(\w+)\}", line)
                handler_name = match.group(1)
                if not handler_name.startswith("handle") and not handler_name.startswith("on"):
                    results.append(self._create_diagnostic(
                        message=f"事件处理器 '{handler_name}' 建议以 'handle' 前缀命名",
                        line=i + 1,
                        code_snippet=line.strip(),
                        filepath=filepath,
                    ))

        return results


class SvelteRule009_SlotWithoutFallback(DiagnosticRule):
    """svelte-009: slot 缺少默认内容"""

    def __init__(self):
        self.id = "svelte-009"
        self.name = "slot缺少默认内容"
        self.severity = "hint"
        self.category = "best-practice"
        self.description = "slot 未提供默认内容，使用该组件时不传入内容会显示空白"
        self.fix_suggestion = "为 slot 提供默认内容，如 <slot>默认内容</slot>"
        self.framework = "svelte"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        for i, line in enumerate(lines):
            if re.search(r"<slot\s*/>", line) or re.search(r"<slot\s*>", line):
                # 检查是否有默认内容
                if re.search(r"<slot\s*/>", line):
                    results.append(self._create_diagnostic(
                        message="slot 未提供默认内容",
                        line=i + 1,
                        code_snippet=line.strip(),
                        filepath=filepath,
                    ))
                else:
                    # 检查 slot 标签之间是否有内容
                    for j in range(i + 1, min(i + 3, len(lines))):
                        if "</slot>" in lines[j] and not lines[j].strip().startswith("</slot>"):
                            break
                        if "</slot>" in lines[j]:
                            results.append(self._create_diagnostic(
                                message="slot 未提供默认内容",
                                line=i + 1,
                                code_snippet=line.strip(),
                                filepath=filepath,
                            ))
                            break

        return results


class SvelteRule010_AwaitWithoutError(DiagnosticRule):
    """svelte-010: {#await} 缺少错误处理"""

    def __init__(self):
        self.id = "svelte-010"
        self.name = "await缺少错误处理"
        self.severity = "warning"
        self.category = "best-practice"
        self.description = "{#await} 块缺少 {:catch} 错误处理分支"
        self.fix_suggestion = "为 {#await} 添加 {:catch} 分支处理可能的错误"
        self.framework = "svelte"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        for i, line in enumerate(lines):
            if "{#await" in line:
                # 检查后续是否有 :catch
                block_end = min(i + 30, len(lines))
                block = "\n".join(lines[i:block_end])
                if ":catch" not in block:
                    results.append(self._create_diagnostic(
                        message="{#await} 块缺少 {:catch} 错误处理分支",
                        line=i + 1,
                        code_snippet=line.strip(),
                        filepath=filepath,
                    ))

        return results


class SvelteRule011_ComponentNaming(DiagnosticRule):
    """svelte-011: 组件命名不规范"""

    def __init__(self):
        self.id = "svelte-011"
        self.name = "组件命名不规范"
        self.severity = "warning"
        self.category = "best-practice"
        self.description = "Svelte 组件文件应使用 PascalCase 命名"
        self.fix_suggestion = "将组件文件重命名为 PascalCase，如 MyComponent.svelte"
        self.framework = "svelte"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []

        if filepath:
            filename = filepath.split("/")[-1]
            name = filename.replace(".svelte", "")
            if name and name[0].islower() and name not in ("index", "app", "main", "_layout"):
                results.append(self._create_diagnostic(
                    message=f"组件文件 '{filename}' 建议使用 PascalCase 命名",
                    line=1,
                    filepath=filepath,
                ))

        return results


class SvelteRules:
    """Svelte 规则集合"""

    def get_rules(self) -> List[DiagnosticRule]:
        """获取所有 Svelte 诊断规则"""
        return [
            SvelteRule001_MissingKey(),
            SvelteRule002_UnreactiveAssignment(),
            SvelteRule003_OversizedComponent(),
            SvelteRule004_UnusedReactiveStatement(),
            SvelteRule005_DirectDOMManipulation(),
            SvelteRule006_MissingActionCleanup(),
            SvelteRule007_UnnecessaryStoreSubscription(),
            SvelteRule008_EventHandlerNaming(),
            SvelteRule009_SlotWithoutFallback(),
            SvelteRule010_AwaitWithoutError(),
            SvelteRule011_ComponentNaming(),
        ]
