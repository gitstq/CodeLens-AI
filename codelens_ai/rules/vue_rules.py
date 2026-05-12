"""
CodeLens-AI Vue 诊断规则模块
包含 12+ 条 Vue 组件代码质量检测规则
"""

import re
from typing import List
from .base import DiagnosticRule, Diagnostic


class VueRule001_VIfWithVFor(DiagnosticRule):
    """vue-001: v-if 和 v-for 同时使用"""

    def __init__(self):
        self.id = "vue-001"
        self.name = "v-if和v-for同时使用"
        self.severity = "error"
        self.category = "best-practice"
        self.description = "v-if 和 v-for 不应在同一元素上同时使用，v-for 优先级高于 v-if 会导致性能问题"
        self.fix_suggestion = "使用计算属性过滤数据，或将 v-if 移到外层元素上"
        self.framework = "vue"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        for i, line in enumerate(lines):
            if "v-if" in line and "v-for" in line:
                results.append(self._create_diagnostic(
                    message="v-if 和 v-for 不应在同一元素上同时使用，v-for 优先级更高会导致性能问题",
                    line=i + 1,
                    code_snippet=line.strip(),
                    filepath=filepath,
                ))

        return results


class VueRule002_ComponentNaming(DiagnosticRule):
    """vue-002: 组件命名不规范"""

    def __init__(self):
        self.id = "vue-002"
        self.name = "组件命名不规范"
        self.severity = "warning"
        self.category = "best-practice"
        self.description = "Vue 组件应使用 PascalCase 或 kebab-case 命名，避免使用单个单词"
        self.fix_suggestion = "使用多单词 PascalCase 命名，如 MyButton 而非 Button"
        self.framework = "vue"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        # 匹配 Vue 组件定义
        component_pattern = re.compile(
            r"(?:export\s+)?default\s*\{"
        )

        for i, line in enumerate(lines):
            if component_pattern.search(line):
                # 检查 name 属性
                for j in range(i, min(i + 20, len(lines))):
                    name_match = re.search(r"name:\s*['\"](\w+)['\"]", lines[j])
                    if name_match:
                        comp_name = name_match.group(1)
                        if comp_name[0].islower():
                            results.append(self._create_diagnostic(
                                message=f"组件名 '{comp_name}' 应使用 PascalCase 命名",
                                line=j + 1,
                                code_snippet=lines[j].strip(),
                                filepath=filepath,
                            ))
                        elif "_" in comp_name:
                            results.append(self._create_diagnostic(
                                message=f"组件名 '{comp_name}' 不应使用下划线，应使用 PascalCase",
                                line=j + 1,
                                code_snippet=lines[j].strip(),
                                filepath=filepath,
                            ))
                        break

        return results


class VueRule003_MissingKey(DiagnosticRule):
    """vue-003: v-for 缺少 key 属性"""

    def __init__(self):
        self.id = "vue-003"
        self.name = "v-for缺少key属性"
        self.severity = "error"
        self.category = "best-practice"
        self.description = "v-for 指令缺少 key 属性，可能导致渲染性能问题和状态异常"
        self.fix_suggestion = "为 v-for 添加唯一的 :key 属性，优先使用数据 ID 而非索引"
        self.framework = "vue"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        for i, line in enumerate(lines):
            if "v-for" in line and ":key" not in line and "key=" not in line:
                results.append(self._create_diagnostic(
                    message="v-for 指令缺少 :key 属性",
                    line=i + 1,
                    code_snippet=line.strip(),
                    filepath=filepath,
                ))

        return results


class VueRule004_ComputedGetter(DiagnosticRule):
    """vue-004: computed 缺少 getter"""

    def __init__(self):
        self.id = "vue-004"
        self.name = "computed缺少getter"
        self.severity = "warning"
        self.category = "best-practice"
        self.description = "computed 属性缺少 getter，只有 setter 的 computed 无法读取值"
        self.fix_suggestion = "为 computed 属性添加 getter 函数"
        self.framework = "vue"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        in_computed = False
        computed_start = 0

        for i, line in enumerate(lines):
            if re.search(r"computed\s*[:{]", line):
                in_computed = True
                computed_start = i

            if in_computed:
                # 检查是否有 set 但没有 get
                if re.search(r"\bset\s*\(", line):
                    # 检查后续是否有 get
                    block = "\n".join(lines[computed_start:min(i + 15, len(lines))])
                    if "get(" not in block and "get :" not in block:
                        results.append(self._create_diagnostic(
                            message="computed 属性有 setter 但缺少 getter",
                            line=i + 1,
                            code_snippet=line.strip(),
                            filepath=filepath,
                        ))
                    in_computed = False

        return results


class VueRule005_WatchConfig(DiagnosticRule):
    """vue-005: watch 缺少 immediate 或 deep 配置"""

    def __init__(self):
        self.id = "vue-005"
        self.name = "watch缺少配置"
        self.severity = "hint"
        self.category = "best-practice"
        self.description = "监听对象或数组时可能需要 deep 选项，初始加载需要数据时可能需要 immediate 选项"
        self.fix_suggestion = "根据需求添加 immediate: true 或 deep: true 配置"
        self.framework = "vue"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        for i, line in enumerate(lines):
            if re.search(r"\bwatch\s*[:{]", line):
                # 检查 watch 的配置
                block_end = min(i + 30, len(lines))
                block = "\n".join(lines[i:block_end])

                # 查找监听对象/数组的 watch
                if re.search(r"watch\s*\(\s*\w+\s*,", block):
                    if "immediate" not in block and "deep" not in block:
                        results.append(self._create_diagnostic(
                            message="watch 监听器缺少 immediate 或 deep 配置，可能导致初始数据不触发",
                            line=i + 1,
                            code_snippet=line.strip(),
                            filepath=filepath,
                        ))

        return results


class VueRule006_ComplexTemplateExpression(DiagnosticRule):
    """vue-006: 模板中复杂表达式"""

    def __init__(self):
        self.id = "vue-006"
        self.name = "模板中复杂表达式"
        self.severity = "warning"
        self.category = "best-practice"
        self.description = "模板中包含过于复杂的表达式，应提取为 computed 属性或方法"
        self.fix_suggestion = "将复杂表达式提取为 computed 属性，保持模板简洁"
        self.framework = "vue"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        for i, line in enumerate(lines):
            # 检查模板中的插值表达式
            if "{{" in line and "}}" in line:
                expr = line[line.index("{{"):line.rindex("}}") + 2]
                # 计算表达式复杂度
                complexity = 0
                complexity += expr.count("?")
                complexity += expr.count("&&") + expr.count("||")
                complexity += expr.count("(")
                complexity += expr.count("+") + expr.count("-")
                complexity += expr.count(".")

                if complexity > 5:
                    results.append(self._create_diagnostic(
                        message="模板中表达式过于复杂，建议提取为 computed 属性",
                        line=i + 1,
                        code_snippet=line.strip(),
                        filepath=filepath,
                    ))

        return results


class VueRule007_UnusedImports(DiagnosticRule):
    """vue-007: 未使用的组件导入"""

    def __init__(self):
        self.id = "vue-007"
        self.name = "未使用的组件导入"
        self.severity = "hint"
        self.category = "best-practice"
        self.description = "导入了组件但未在模板或脚本中使用"
        self.fix_suggestion = "移除未使用的组件导入"
        self.framework = "vue"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        # 收集 import 语句
        imports = {}
        import_pattern = re.compile(
            r"import\s+(\w+)\s+from\s+['\"]([^'\"]+)['\"]"
        )

        for i, line in enumerate(lines):
            match = import_pattern.search(line)
            if match:
                name = match.group(1)
                imports[name] = i + 1

        # 检查是否在模板或脚本中使用
        for name, line_num in imports.items():
            # 排除 Vue 生态导入
            if name in ("Vue", "ref", "reactive", "computed", "watch",
                        "onMounted", "onUnmounted", "defineComponent",
                        "createApp", "nextTick", "toRef", "toRefs",
                        "provide", "inject", "emit"):
                continue

            usage_count = len(re.findall(rf"\b{name}\b", code))
            if usage_count <= 1:
                results.append(self._create_diagnostic(
                    message=f"导入的 '{name}' 未被使用",
                    line=line_num,
                    filepath=filepath,
                ))

        return results


class VueRule008_MissingPropTypes(DiagnosticRule):
    """vue-008: props 缺少类型验证"""

    def __init__(self):
        self.id = "vue-008"
        self.name = "props缺少类型验证"
        self.severity = "warning"
        self.category = "best-practice"
        self.description = "组件定义了 props 但缺少类型验证"
        self.fix_suggestion = "为 props 添加类型定义（TypeScript）或验证规则（validator）"
        self.framework = "vue"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        has_props = False
        has_type_check = False

        for i, line in enumerate(lines):
            if re.search(r"(?:defineProps|props\s*[:=])", line):
                has_props = True
                # 检查是否有类型定义
                if re.search(r"(?:String|Number|Boolean|Array|Object|Function|Symbol)\b", line):
                    has_type_check = True
                if re.search(r"as\s+PropType|:\s*\w+\[\]", line):
                    has_type_check = True
                if "<" in line and ">" in line:
                    # TypeScript 泛型类型
                    has_type_check = True

        if has_props and not has_type_check:
            results.append(self._create_diagnostic(
                message="组件定义了 props 但缺少类型验证，建议添加类型定义",
                line=1,
                filepath=filepath,
            ))

        return results


class VueRule009_DirectPropMutation(DiagnosticRule):
    """vue-009: 直接修改 props"""

    def __init__(self):
        self.id = "vue-009"
        self.name = "直接修改props"
        self.severity = "error"
        self.category = "best-practice"
        self.description = "直接修改 props 违反了单向数据流原则"
        self.fix_suggestion = "使用 emit 事件通知父组件修改，或使用 v-model 双向绑定"
        self.framework = "vue"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        # 收集 props 名称
        prop_names = set()
        for line in lines:
            match = re.search(r"(?:props\s*[:{]|defineProps<[^>]*>)", line)
            if match:
                # 简单提取 prop 名称
                for j in range(lines.index(line), min(lines.index(line) + 20, len(lines))):
                    prop_match = re.search(r"(\w+)\s*:\s*{", lines[j])
                    if prop_match:
                        prop_names.add(prop_match.group(1))

        # 检查是否直接修改 props
        for i, line in enumerate(lines):
            for prop in prop_names:
                if re.search(rf"(?:props\.)?{prop}\s*[+\-*/]?=", line):
                    # 排除比较操作
                    if not re.search(rf"{prop}\s*===|{prop}\s*!==|{prop}\s*[<>]", line):
                        results.append(self._create_diagnostic(
                            message=f"直接修改 prop '{prop}' 违反单向数据流原则",
                            line=i + 1,
                            code_snippet=line.strip(),
                            filepath=filepath,
                        ))

        return results


class VueRule010_VHtmlSecurity(DiagnosticRule):
    """vue-010: v-html 使用安全风险"""

    def __init__(self):
        self.id = "vue-010"
        self.name = "v-html安全风险"
        self.severity = "error"
        self.category = "security"
        self.description = "使用 v-html 渲染用户输入的内容可能导致 XSS 攻击"
        self.fix_suggestion = "避免渲染用户输入的 HTML，或使用 DOMPurify 等库进行消毒"
        self.framework = "vue"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        for i, line in enumerate(lines):
            if "v-html" in line:
                results.append(self._create_diagnostic(
                    message="使用 v-html 存在 XSS 攻击风险，请确保内容已消毒",
                    line=i + 1,
                    code_snippet=line.strip(),
                    filepath=filepath,
                ))

        return results


class VueRule011_LifecycleHookUsage(DiagnosticRule):
    """vue-011: 生命周期钩子使用不当"""

    def __init__(self):
        self.id = "vue-011"
        self.name = "生命周期钩子使用不当"
        self.severity = "warning"
        self.category = "best-practice"
        self.description = "在生命周期钩子中执行了不适当的操作"
        self.fix_suggestion = "将 DOM 操作放在 onMounted 中，将清理操作放在 onUnmounted 中"
        self.framework = "vue"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        for i, line in enumerate(lines):
            # 在 created/beforeMount 中操作 DOM
            if re.search(r"(created|beforeMount)\s*\(", line):
                block_end = min(i + 15, len(lines))
                block = "\n".join(lines[i:block_end])
                if re.search(r"(querySelector|getElementById|addEventListener)", block):
                    results.append(self._create_diagnostic(
                        message="在 created/beforeMount 中操作 DOM 可能失败，DOM 尚未就绪",
                        line=i + 1,
                        code_snippet=line.strip(),
                        filepath=filepath,
                    ))

            # 在 mounted 中执行耗时操作
            if re.search(r"(mounted|onMounted)\s*\(", line):
                block_end = min(i + 15, len(lines))
                block = "\n".join(lines[i:block_end])
                if re.search(r"(while\s*\(|for\s*\(.*;\s*.*;\s*.*)", block):
                    results.append(self._create_diagnostic(
                        message="在 mounted 中执行耗时操作可能阻塞页面渲染",
                        line=i + 1,
                        code_snippet=line.strip(),
                        filepath=filepath,
                    ))

        return results


class VueRule012_OversizedComponent(DiagnosticRule):
    """vue-012: 过大的组件"""

    def __init__(self):
        self.id = "vue-012"
        self.name = "过大的组件"
        self.severity = "warning"
        self.category = "best-practice"
        self.description = "组件代码超过 200 行，建议拆分为更小的子组件"
        self.fix_suggestion = "将组件拆分为多个职责单一的子组件，提取可复用的逻辑为 Composables"
        self.framework = "vue"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        line_count = len(code.splitlines())

        if line_count > 200:
            results.append(self._create_diagnostic(
                message=f"组件有 {line_count} 行代码，超过建议的 200 行上限，建议拆分",
                line=200,
                filepath=filepath,
            ))

        return results


class VueRule013_ReactiveLoss(DiagnosticRule):
    """vue-013: 响应式丢失"""

    def __init__(self):
        self.id = "vue-013"
        self.name = "响应式丢失"
        self.severity = "error"
        self.category = "best-practice"
        self.description = "解构 reactive 对象会导致响应式丢失"
        self.fix_suggestion = "使用 toRefs 解构 reactive 对象，或直接使用 ref"
        self.framework = "vue"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        for i, line in enumerate(lines):
            if re.search(r"const\s*\{[^}]+\}\s*=\s*(?:reactive|toRaw)", line):
                results.append(self._create_diagnostic(
                    message="直接解构 reactive 对象会导致响应式丢失，请使用 toRefs()",
                    line=i + 1,
                    code_snippet=line.strip(),
                    filepath=filepath,
                ))

        return results


class VueRules:
    """Vue 规则集合"""

    def get_rules(self) -> List[DiagnosticRule]:
        """获取所有 Vue 诊断规则"""
        return [
            VueRule001_VIfWithVFor(),
            VueRule002_ComponentNaming(),
            VueRule003_MissingKey(),
            VueRule004_ComputedGetter(),
            VueRule005_WatchConfig(),
            VueRule006_ComplexTemplateExpression(),
            VueRule007_UnusedImports(),
            VueRule008_MissingPropTypes(),
            VueRule009_DirectPropMutation(),
            VueRule010_VHtmlSecurity(),
            VueRule011_LifecycleHookUsage(),
            VueRule012_OversizedComponent(),
            VueRule013_ReactiveLoss(),
        ]
