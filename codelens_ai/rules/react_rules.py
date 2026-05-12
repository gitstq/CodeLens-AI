"""
CodeLens-AI React 诊断规则模块
包含 15+ 条 React 组件代码质量检测规则
"""

import re
from typing import List
from .base import DiagnosticRule, Diagnostic


class ReactRule001_MissingDeps(DiagnosticRule):
    """react-001: useEffect 缺少依赖项"""

    def __init__(self):
        self.id = "react-001"
        self.name = "useEffect缺少依赖项"
        self.severity = "warning"
        self.category = "best-practice"
        self.description = "useEffect 钩子中引用了外部变量但未在依赖数组中声明"
        self.fix_suggestion = "将所有在 useEffect 中使用的外部变量添加到依赖数组中，或使用 eslint-plugin-react-hooks 自动修复"
        self.framework = "react"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        # 匹配 useEffect 模式
        useEffect_pattern = re.compile(
            r"useEffect\s*\(\s*\(\s*\)\s*=>\s*\{", re.MULTILINE
        )
        dep_array_pattern = re.compile(
            r"useEffect\s*\([^)]+\)\s*,\s*\[([^\]]*)\]", re.MULTILINE
        )

        for i, line in enumerate(lines):
            if "useEffect" in line:
                # 查找 useEffect 块
                block_start = i
                block_end = min(i + 20, len(lines))
                block = "\n".join(lines[block_start:block_end])

                # 检查是否有依赖数组
                dep_match = dep_array_pattern.search(block)
                if dep_match:
                    deps = dep_match.group(1).strip()
                    if deps == "":
                        # 空依赖数组，检查是否引用了外部变量
                        for j in range(block_start, block_end):
                            for var in re.findall(r"[a-zA-Z_]\w*", lines[j]):
                                if var not in ("useEffect", "return", "const", "let", "var",
                                               "if", "else", "for", "while", "function", "async",
                                               "await", "true", "false", "null", "undefined",
                                               "console", "log", "set", "get", "new", "this"):
                                    # 简单启发式：如果变量在 useEffect 之前定义
                                    for k in range(0, block_start):
                                        if re.search(rf"\b{var}\b", lines[k]):
                                            results.append(self._create_diagnostic(
                                                message=f"useEffect 可能缺少依赖项 '{var}'",
                                                line=block_start + 1,
                                                code_snippet=lines[block_start].strip(),
                                                filepath=filepath,
                                            ))
                                    break
                elif re.search(r"useEffect\s*\(", line) and not re.search(r"\]\s*[,;]", block[:200]):
                    # 没有依赖数组
                    results.append(self._create_diagnostic(
                        message="useEffect 缺少依赖数组，可能导致意外的闭包行为",
                        line=i + 1,
                        code_snippet=line.strip(),
                        filepath=filepath,
                    ))

        return results


class ReactRule002_DirectStateSetter(DiagnosticRule):
    """react-002: 在渲染中直接调用 useState setter"""

    def __init__(self):
        self.id = "react-002"
        self.name = "渲染中直接调用setState"
        self.severity = "error"
        self.category = "best-practice"
        self.description = "在组件渲染过程中直接调用 useState 的 setter 函数会导致无限循环"
        self.fix_suggestion = "将状态更新移到 useEffect 中，或使用条件判断避免无限循环"
        self.framework = "react"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        # 匹配 setXxx(...) 在函数组件体中直接调用（不在 useEffect/handler 中）
        setter_pattern = re.compile(r"\b(set\w+)\s*\(")
        in_use_effect = False
        in_handler = False
        brace_depth = 0

        for i, line in enumerate(lines):
            if "useEffect" in line:
                in_use_effect = True
            if re.search(r"(onClick|onChange|onSubmit|onKeyDown|onKeyUp|handle\w+)\s*=", line):
                in_handler = True

            if "}" in line and in_use_effect:
                in_use_effect = False
            if "}" in line and in_handler and not in_use_effect:
                # 简化处理
                pass

            # 检查是否在 return 之前的渲染体中
            if not in_use_effect and "return" not in line:
                match = setter_pattern.search(line)
                if match:
                    setter_name = match.group(1)
                    # 排除常见的非 setter 模式
                    if not re.search(r"(useEffect|useCallback|useMemo|function|const\s+\w+\s*=)", line):
                        if not re.search(rf"{setter_name}\s*\(\s*(prev|prevState)", line):
                            results.append(self._create_diagnostic(
                                message=f"可能存在渲染中直接调用 {setter_name}()，会导致无限渲染循环",
                                line=i + 1,
                                code_snippet=line.strip(),
                                filepath=filepath,
                            ))

        return results


class ReactRule003_MissingKey(DiagnosticRule):
    """react-003: 列表渲染缺少 key 属性"""

    def __init__(self):
        self.id = "react-003"
        self.name = "列表渲染缺少key属性"
        self.severity = "error"
        self.category = "best-practice"
        self.description = "使用 map 渲染列表时缺少 key 属性，可能导致渲染性能问题和状态异常"
        self.fix_suggestion = "为每个列表项添加唯一的 key 属性，优先使用稳定的 ID 而非数组索引"
        self.framework = "react"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        # 匹配 .map( 模式
        map_pattern = re.compile(r"\.map\s*\(")

        for i, line in enumerate(lines):
            if map_pattern.search(line):
                # 检查后续几行是否有 key 属性
                found_key = False
                search_range = min(i + 5, len(lines))
                for j in range(i, search_range):
                    if re.search(r"\bkey\s*=", lines[j]):
                        found_key = True
                        break
                    if re.search(r"\)\s*[,;]", lines[j]) and j > i:
                        break

                if not found_key:
                    results.append(self._create_diagnostic(
                        message="列表渲染缺少 key 属性",
                        line=i + 1,
                        code_snippet=line.strip(),
                        filepath=filepath,
                    ))

        return results


class ReactRule004_InlineFunction(DiagnosticRule):
    """react-004: JSX 中内联函数定义"""

    def __init__(self):
        self.id = "react-004"
        self.name = "JSX中内联函数定义"
        self.severity = "warning"
        self.category = "performance"
        self.description = "在 JSX 属性中定义内联函数会在每次渲染时创建新的函数实例，影响性能"
        self.fix_suggestion = "将内联函数提取为 useCallback 包裹的函数或组件方法"
        self.framework = "react"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        # 匹配 JSX 中的内联箭头函数
        inline_func_pattern = re.compile(
            r"(onClick|onChange|onSubmit|onFocus|onBlur|onKeyDown|onKeyUp|onKeyPress"
            r"|onMouseEnter|onMouseLeave|onMouseMove)\s*=\s*\{"
        )

        for i, line in enumerate(lines):
            if inline_func_pattern.search(line):
                # 检查是否是内联函数（以 => 或 function 开头）
                if re.search(r"\}\s*=>", line) or re.search(r"\{\s*function", line):
                    results.append(self._create_diagnostic(
                        message="JSX 中使用了内联函数，建议使用 useCallback 优化",
                        line=i + 1,
                        code_snippet=line.strip(),
                        filepath=filepath,
                    ))

        return results


class ReactRule005_UnoptimizedRerender(DiagnosticRule):
    """react-005: 未优化的重渲染"""

    def __init__(self):
        self.id = "react-005"
        self.name = "未优化的重渲染"
        self.severity = "info"
        self.category = "performance"
        self.description = "组件可能存在不必要的重渲染，建议使用 React.memo、useMemo 或 useCallback 优化"
        self.fix_suggestion = "对纯展示组件使用 React.memo，对复杂计算使用 useMemo，对回调函数使用 useCallback"
        self.framework = "react"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        has_use_state = False
        has_use_effect = False
        has_memo = False
        has_use_memo = False
        has_use_callback = False
        has_props = False

        for line in lines:
            if "useState" in line:
                has_use_state = True
            if "useEffect" in line:
                has_use_effect = True
            if "React.memo" in line or re.search(r"memo\s*\(", line):
                has_memo = True
            if "useMemo" in line:
                has_use_memo = True
            if "useCallback" in line:
                has_use_callback = True
            if re.search(r"\bprops\b", line):
                has_props = True

        # 如果组件使用了多个 state 和 props 但没有优化
        state_count = sum(1 for line in lines if "useState" in line)
        if state_count >= 3 and not has_memo and has_props:
            results.append(self._create_diagnostic(
                message=f"组件使用了 {state_count} 个 state，建议使用 React.memo 或 useMemo 优化重渲染",
                line=1,
                filepath=filepath,
            ))

        # 如果有多个 useEffect 但没有 useCallback
        effect_count = sum(1 for line in lines if "useEffect" in line)
        if effect_count >= 2 and not has_use_callback:
            results.append(self._create_diagnostic(
                message=f"组件有 {effect_count} 个 useEffect，建议使用 useCallback 避免不必要的副作用触发",
                line=1,
                filepath=filepath,
            ))

        return results


class ReactRule006_DangerouslySetInnerHTML(DiagnosticRule):
    """react-006: dangerouslySetInnerHTML 使用"""

    def __init__(self):
        self.id = "react-006"
        self.name = "dangerouslySetInnerHTML使用"
        self.severity = "error"
        self.category = "security"
        self.description = "使用 dangerouslySetInnerHTML 可能导致 XSS 攻击"
        self.fix_suggestion = "使用 DOMPurify 等库对 HTML 内容进行消毒，或使用文本插值替代"
        self.framework = "react"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        for i, line in enumerate(lines):
            if "dangerouslySetInnerHTML" in line:
                results.append(self._create_diagnostic(
                    message="使用 dangerouslySetInnerHTML 存在 XSS 攻击风险",
                    line=i + 1,
                    code_snippet=line.strip(),
                    filepath=filepath,
                ))

        return results


class ReactRule007_ComponentNaming(DiagnosticRule):
    """react-007: 组件命名不规范"""

    def __init__(self):
        self.id = "react-007"
        self.name = "组件命名不规范"
        self.severity = "warning"
        self.category = "best-practice"
        self.description = "React 组件应以大写字母开头（PascalCase），函数组件和变量应以小写字母开头（camelCase）"
        self.fix_suggestion = "将组件名改为 PascalCase 命名，如 MyComponent"
        self.framework = "react"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        # 匹配函数组件定义
        func_component_pattern = re.compile(
            r"(?:export\s+)?(?:default\s+)?function\s+([a-z]\w*)\s*\("
        )
        # 匹配箭头函数组件
        arrow_component_pattern = re.compile(
            r"(?:export\s+)?(?:const|let|var)\s+([a-z]\w*)\s*=\s*(?:\([^)]*\)|[a-zA-Z_]\w*)\s*=>"
        )

        for i, line in enumerate(lines):
            # 检查函数组件
            match = func_component_pattern.search(line)
            if match:
                name = match.group(1)
                # 排除普通函数（如事件处理函数）
                if not any(kw in line for kw in ("handle", "on", "fetch", "load", "save")):
                    if "return" in code[max(0, code.find(line)):code.find(line) + 500]:
                        results.append(self._create_diagnostic(
                            message=f"组件 '{name}' 应使用 PascalCase 命名",
                            line=i + 1,
                            code_snippet=line.strip(),
                            filepath=filepath,
                        ))

            # 检查箭头函数组件
            match = arrow_component_pattern.search(line)
            if match:
                name = match.group(1)
                if not any(kw in name for kw in ("handle", "on", "fetch", "load", "save", "set")):
                    # 检查是否返回 JSX
                    block_end = min(i + 10, len(lines))
                    block = "\n".join(lines[i:block_end])
                    if re.search(r"return\s*<", block):
                        results.append(self._create_diagnostic(
                            message=f"组件 '{name}' 应使用 PascalCase 命名",
                            line=i + 1,
                            code_snippet=line.strip(),
                            filepath=filepath,
                        ))

        return results


class ReactRule008_MissingPropTypes(DiagnosticRule):
    """react-008: PropTypes 或 TypeScript 类型缺失"""

    def __init__(self):
        self.id = "react-008"
        self.name = "PropTypes缺失"
        self.severity = "info"
        self.category = "best-practice"
        self.description = "组件接收 props 但未定义类型检查（PropTypes 或 TypeScript 接口）"
        self.fix_suggestion = "添加 PropTypes 定义或使用 TypeScript 定义 props 接口"
        self.framework = "react"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        # 检查是否是 TypeScript 文件
        if filepath.endswith(".tsx"):
            return results  # TS 文件跳过此检查

        has_props = False
        has_prop_types = False

        for line in lines:
            if re.search(r"\bprops\b", line) or re.search(r"\.\w+\s*=", line):
                has_props = True
            if "PropTypes" in line or "propTypes" in line:
                has_prop_types = True

        if has_props and not has_prop_types:
            # 检查是否使用了 props 参数
            for line in lines:
                if re.search(r"\(\s*\{[^}]*\}\s*\)", line) or re.search(r"\(\s*props\s*\)", line):
                    if "function" in line or "=>" in line or "const" in line:
                        results.append(self._create_diagnostic(
                            message="组件使用了 props 但未定义 PropTypes，建议添加类型检查",
                            line=1,
                            filepath=filepath,
                        ))
                        break

        return results


class ReactRule009_UnnecessaryArrowWrapper(DiagnosticRule):
    """react-009: 不必要的匿名箭头函数包装"""

    def __init__(self):
        self.id = "react-009"
        self.name = "不必要的箭头函数包装"
        self.severity = "hint"
        self.category = "best-practice"
        self.description = "使用不必要的箭头函数包装已有函数，增加了代码复杂度"
        self.fix_suggestion = "直接传递函数引用而非包装，如 onClick={handleClick} 而非 onClick={() => handleClick()}"
        self.framework = "react"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        # 匹配 () => funcName() 模式
        wrapper_pattern = re.compile(
            r"\{?\s*\(\s*\)\s*=>\s*(\w+)\s*\(\s*\)\s*\}?"
        )

        for i, line in enumerate(lines):
            match = wrapper_pattern.search(line)
            if match:
                func_name = match.group(1)
                # 排除有参数传递的情况
                if not re.search(r"=>\s*\w+\s*\([^)]*\)", line):
                    results.append(self._create_diagnostic(
                        message=f"不必要的箭头函数包装，可直接传递 {func_name} 引用",
                        line=i + 1,
                        code_snippet=line.strip(),
                        filepath=filepath,
                    ))

        return results


class ReactRule010_ExcessiveDivNesting(DiagnosticRule):
    """react-010: 过度使用 div 嵌套"""

    def __init__(self):
        self.id = "react-010"
        self.name = "过度div嵌套"
        self.severity = "info"
        self.category = "best-practice"
        self.description = "组件中存在过多的 div 嵌套，应考虑使用 Fragment 或重构组件结构"
        self.fix_suggestion = "使用 React.Fragment (<></>) 替代不必要的 div，或将嵌套部分提取为子组件"
        self.framework = "react"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        # 统计 div 标签数量
        div_open_count = 0
        max_depth = 0
        current_depth = 0

        for line in lines:
            opens = len(re.findall(r"<div[\s>]", line))
            closes = len(re.findall(r"</div>", line))
            current_depth += opens - closes
            max_depth = max(max_depth, current_depth)
            div_open_count += opens

        if max_depth >= 5:
            results.append(self._create_diagnostic(
                message=f"div 嵌套深度达到 {max_depth} 层，建议使用 Fragment 或提取子组件",
                line=1,
                filepath=filepath,
            ))

        if div_open_count >= 10:
            results.append(self._create_diagnostic(
                message=f"组件中使用了 {div_open_count} 个 div 标签，建议精简 DOM 结构",
                line=1,
                filepath=filepath,
            ))

        return results


class ReactRule011_AsyncUseEffect(DiagnosticRule):
    """react-011: useEffect 中直接使用 async"""

    def __init__(self):
        self.id = "react-011"
        self.name = "useEffect中直接使用async"
        self.severity = "error"
        self.category = "best-practice"
        self.description = "useEffect 的回调函数不能直接标记为 async，因为清理函数无法正确工作"
        self.fix_suggestion = "在 useEffect 内部定义一个 async 函数并调用它，如 useEffect(() => { async function fetchData() {...} fetchData(); }, [])"
        self.framework = "react"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        async_effect_pattern = re.compile(
            r"useEffect\s*\(\s*async\s*\("
        )

        for i, line in enumerate(lines):
            if async_effect_pattern.search(line):
                results.append(self._create_diagnostic(
                    message="useEffect 回调不应直接使用 async，请在内部定义 async 函数",
                    line=i + 1,
                    code_snippet=line.strip(),
                    filepath=filepath,
                ))

        return results


class ReactRule012_ConditionalAndRendering(DiagnosticRule):
    """react-012: 条件渲染中使用 && 可能导致意外行为"""

    def __init__(self):
        self.id = "react-012"
        self.name = "条件渲染&&意外行为"
        self.severity = "warning"
        self.category = "best-practice"
        self.description = "使用 && 进行条件渲染时，如果左侧为 0 或空字符串，会意外渲染该值"
        self.fix_suggestion = "使用三元运算符 (condition ? <A /> : null) 替代 &&，或确保条件始终为布尔值"
        self.framework = "react"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        # 匹配可能有问题的情况：变量 && <JSX>
        risky_and_pattern = re.compile(
            r"\b\w+\s*&&\s*<"
        )

        for i, line in enumerate(lines):
            if risky_and_pattern.search(line):
                # 排除明确的布尔检查
                if not re.search(r"(===|!==|>|<|\s>true\s|\s>false\s)", line):
                    results.append(self._create_diagnostic(
                        message="使用 && 条件渲染时，左侧可能为 falsy 值（如 0），建议使用三元运算符",
                        line=i + 1,
                        code_snippet=line.strip(),
                        filepath=filepath,
                    ))

        return results


class ReactRule013_MissingErrorBoundary(DiagnosticRule):
    """react-013: 缺少 Error Boundary"""

    def __init__(self):
        self.id = "react-013"
        self.name = "缺少ErrorBoundary"
        self.severity = "info"
        self.category = "best-practice"
        self.description = "大型应用中缺少 Error Boundary，子组件渲染错误可能导致整个应用崩溃"
        self.fix_suggestion = "在关键组件层级添加 Error Boundary，可使用 react-error-boundary 库简化实现"
        self.framework = "react"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []

        # 检查文件中是否有 ErrorBoundary
        has_error_boundary = bool(re.search(
            r"(ErrorBoundary|errorBoundary|error.boundary|componentDidCatch)",
            code, re.IGNORECASE
        ))

        # 如果是应用入口文件（App.jsx, index.jsx 等）
        filename = filepath.split("/")[-1].lower() if filepath else ""
        if filename in ("app.jsx", "app.tsx", "index.jsx", "index.tsx", "main.jsx", "main.tsx"):
            if not has_error_boundary:
                results.append(self._create_diagnostic(
                    message="应用入口组件缺少 Error Boundary，建议添加以防止子组件错误导致白屏",
                    line=1,
                    filepath=filepath,
                ))

        return results


class ReactRule014_OversizedComponent(DiagnosticRule):
    """react-014: 过大的组件"""

    def __init__(self):
        self.id = "react-014"
        self.name = "过大的组件"
        self.severity = "warning"
        self.category = "best-practice"
        self.description = "组件代码超过 200 行，建议拆分为更小的子组件"
        self.fix_suggestion = "将组件拆分为多个职责单一的子组件，提取自定义 Hook 处理复杂逻辑"
        self.framework = "react"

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


class ReactRule015_PropsDrilling(DiagnosticRule):
    """react-015: Props Drilling 检测"""

    def __init__(self):
        self.id = "react-015"
        self.name = "Props Drilling检测"
        self.severity = "info"
        self.category = "best-practice"
        self.description = "检测到 props drilling 模式（props 层层传递），建议使用 Context API 或状态管理库"
        self.fix_suggestion = "使用 React.createContext 或状态管理库（如 Zustand、Redux）避免 props 层层传递"
        self.framework = "react"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        # 统计 props 传递的层数
        prop_names = set()
        for line in lines:
            # 查找 props 传递模式
            matches = re.findall(r"(\w+)=\{(\w+)\}", line)
            for prop_name, value in matches:
                if value in prop_names:
                    results.append(self._create_diagnostic(
                        message=f"检测到 props drilling: '{prop_name}' 被层层传递，建议使用 Context API",
                        line=lines.index(line) + 1,
                        code_snippet=line.strip(),
                        filepath=filepath,
                    ))
                prop_names.add(value)

        return results


class ReactRule016_UnusedImports(DiagnosticRule):
    """react-016: 未使用的导入"""

    def __init__(self):
        self.id = "react-016"
        self.name = "未使用的导入"
        self.severity = "hint"
        self.category = "best-practice"
        self.description = "导入了模块但未在代码中使用"
        self.fix_suggestion = "移除未使用的导入语句"
        self.framework = "react"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        # 收集所有 import 语句中的名称
        imports = {}
        import_pattern = re.compile(
            r"import\s+(?:\{([^}]+)\}|(\w+))\s+from\s+['\"]([^'\"]+)['\"]"
        )

        for i, line in enumerate(lines):
            match = import_pattern.search(line)
            if match:
                named = match.group(1)
                default = match.group(2)
                if named:
                    for name in named.split(","):
                        name = name.strip().split(" as ")[-1].strip()
                        if name:
                            imports[name] = i + 1
                if default:
                    imports[default] = i + 1

        # 检查每个导入是否被使用
        for name, line_num in imports.items():
            # 排除 React 默认导入（JSX 需要它）
            if name in ("React", "__"):
                continue
            # 在代码中搜索使用
            usage_count = len(re.findall(rf"\b{name}\b", code))
            # 减去 import 语句本身的出现次数
            if usage_count <= 1:
                results.append(self._create_diagnostic(
                    message=f"导入的 '{name}' 未被使用",
                    line=line_num,
                    filepath=filepath,
                ))

        return results


class ReactRule017_UnnecessaryFragment(DiagnosticRule):
    """react-017: 不必要的 Fragment 包裹"""

    def __init__(self):
        self.id = "react-017"
        self.name = "不必要的Fragment包裹"
        self.severity = "hint"
        self.category = "best-practice"
        self.description = "单个子元素被 Fragment 包裹是多余的"
        self.fix_suggestion = "移除不必要的 Fragment 包裹，直接返回子元素"
        self.framework = "react"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        for i, line in enumerate(lines):
            if re.search(r"<(Fragment|>)\s*>", line) or re.search(r"React\.Fragment", line):
                # 检查 Fragment 内是否只有一个子元素
                block = "\n".join(lines[i:min(i + 10, len(lines))])
                if re.search(r"<(?:Fragment|>)\s*>\s*<\w+", block):
                    # 简单启发式：如果 Fragment 内只有一个顶层元素
                    children = re.findall(r"<(\w+)[\s>]", block[20:100])
                    if len(children) <= 1:
                        results.append(self._create_diagnostic(
                            message="Fragment 内只有一个子元素，包裹是多余的",
                            line=i + 1,
                            code_snippet=line.strip(),
                            filepath=filepath,
                        ))

        return results


class ReactRules:
    """React 规则集合，提供获取所有 React 规则的方法"""

    def get_rules(self) -> List[DiagnosticRule]:
        """获取所有 React 诊断规则"""
        return [
            ReactRule001_MissingDeps(),
            ReactRule002_DirectStateSetter(),
            ReactRule003_MissingKey(),
            ReactRule004_InlineFunction(),
            ReactRule005_UnoptimizedRerender(),
            ReactRule006_DangerouslySetInnerHTML(),
            ReactRule007_ComponentNaming(),
            ReactRule008_MissingPropTypes(),
            ReactRule009_UnnecessaryArrowWrapper(),
            ReactRule010_ExcessiveDivNesting(),
            ReactRule011_AsyncUseEffect(),
            ReactRule012_ConditionalAndRendering(),
            ReactRule013_MissingErrorBoundary(),
            ReactRule014_OversizedComponent(),
            ReactRule015_PropsDrilling(),
            ReactRule016_UnusedImports(),
            ReactRule017_UnnecessaryFragment(),
        ]
