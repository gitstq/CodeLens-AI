"""
CodeLens-AI HTML 诊断规则模块
包含 8+ 条 HTML 代码质量检测规则
"""

import re
from typing import List
from .base import DiagnosticRule, Diagnostic


class HTMLRule001_MissingAltAttribute(DiagnosticRule):
    """html-001: img 标签缺少 alt 属性"""

    def __init__(self):
        self.id = "html-001"
        self.name = "img缺少alt属性"
        self.severity = "error"
        self.category = "accessibility"
        self.description = "img 标签缺少 alt 属性，影响可访问性和 SEO"
        self.fix_suggestion = "为所有 img 标签添加描述性的 alt 属性"
        self.framework = "html"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        for i, line in enumerate(lines):
            if re.search(r"<img\s", line, re.IGNORECASE):
                if "alt=" not in line:
                    results.append(self._create_diagnostic(
                        message="img 标签缺少 alt 属性，影响可访问性",
                        line=i + 1,
                        code_snippet=line.strip(),
                        filepath=filepath,
                    ))

        return results


class HTMLRule002_MissingLangAttribute(DiagnosticRule):
    """html-002: html 标签缺少 lang 属性"""

    def __init__(self):
        self.id = "html-002"
        self.name = "html缺少lang属性"
        self.severity = "error"
        self.category = "accessibility"
        self.description = "html 标签缺少 lang 属性，影响屏幕阅读器的语言识别"
        self.fix_suggestion = "为 html 标签添加 lang 属性，如 lang=\"zh-CN\""
        self.framework = "html"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        for i, line in enumerate(lines):
            if re.search(r"<html\s", line, re.IGNORECASE):
                if "lang=" not in line:
                    results.append(self._create_diagnostic(
                        message="html 标签缺少 lang 属性",
                        line=i + 1,
                        code_snippet=line.strip(),
                        filepath=filepath,
                    ))

        return results


class HTMLRule003_NonSemanticHTML(DiagnosticRule):
    """html-003: 使用非语义化标签"""

    def __init__(self):
        self.id = "html-003"
        self.name = "非语义化标签"
        self.severity = "info"
        self.category = "accessibility"
        self.description = "过度使用 div/span 等非语义化标签，应使用 header/nav/main/section/article/footer 等"
        self.fix_suggestion = "使用语义化 HTML5 标签替代 div，提高可访问性和 SEO"
        self.framework = "html"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        div_count = sum(1 for line in lines if re.search(r"<div[\s>]", line, re.IGNORECASE))
        semantic_count = sum(
            1 for line in lines
            if re.search(r"<(header|nav|main|section|article|aside|footer|figure|figcaption)[\s>]", line, re.IGNORECASE)
        )

        if div_count > 5 and semantic_count == 0:
            results.append(self._create_diagnostic(
                message=f"使用了 {div_count} 个 div 但没有语义化标签，建议使用 header/nav/main/section 等标签",
                line=1,
                filepath=filepath,
            ))

        return results


class HTMLRule004_MissingViewportMeta(DiagnosticRule):
    """html-004: 缺少 viewport meta 标签"""

    def __init__(self):
        self.id = "html-004"
        self.name = "缺少viewport meta标签"
        self.severity = "warning"
        self.category = "best-practice"
        self.description = "缺少 viewport meta 标签，页面在移动设备上可能无法正确缩放"
        self.fix_suggestion = "添加 <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">"
        self.framework = "html"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []

        if "viewport" not in code:
            results.append(self._create_diagnostic(
                message="缺少 viewport meta 标签，移动端显示可能异常",
                line=1,
                filepath=filepath,
            ))

        return results


class HTMLRule005_InlineStyleUsage(DiagnosticRule):
    """html-005: 使用内联样式"""

    def __init__(self):
        self.id = "html-005"
        self.name = "使用内联样式"
        self.severity = "info"
        self.category = "best-practice"
        self.description = "使用内联 style 属性增加了维护难度，应使用外部 CSS"
        self.fix_suggestion = "将内联样式提取到外部 CSS 文件或 CSS 类中"
        self.framework = "html"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        inline_style_count = 0
        for i, line in enumerate(lines):
            if re.search(r'style\s*=\s*["\']', line, re.IGNORECASE):
                inline_style_count += 1
                if inline_style_count <= 3:  # 只报告前3个
                    results.append(self._create_diagnostic(
                        message="使用内联样式降低了可维护性，建议使用 CSS 类",
                        line=i + 1,
                        code_snippet=line.strip(),
                        filepath=filepath,
                    ))

        if inline_style_count > 3:
            results.append(self._create_diagnostic(
                message=f"共发现 {inline_style_count} 处内联样式，建议统一使用 CSS 类",
                line=1,
                filepath=filepath,
            ))

        return results


class HTMLRule006_MissingTitleTag(DiagnosticRule):
    """html-006: 缺少 title 标签"""

    def __init__(self):
        self.id = "html-006"
        self.name = "缺少title标签"
        self.severity = "error"
        self.category = "accessibility"
        self.description = "HTML 文档缺少 title 标签，影响 SEO 和可访问性"
        self.fix_suggestion = "在 head 中添加 <title>页面标题</title>"
        self.framework = "html"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []

        if "<title>" not in code.lower():
            results.append(self._create_diagnostic(
                message="HTML 文档缺少 <title> 标签",
                line=1,
                filepath=filepath,
            ))

        return results


class HTMLRule007_DeprecatedTags(DiagnosticRule):
    """html-007: 使用已废弃的 HTML 标签"""

    def __init__(self):
        self.id = "html-007"
        self.name = "使用废弃HTML标签"
        self.severity = "warning"
        self.category = "best-practice"
        self.description = "使用了已废弃的 HTML 标签，应使用现代替代方案"
        self.fix_suggestion = "使用 CSS 替代 <font>/<center>/<b>/<i> 等废弃标签"
        self.framework = "html"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        deprecated_tags = {
            "font": "CSS font 属性",
            "center": "CSS text-align: center",
            "b": "CSS font-weight: bold 或 <strong>",
            "i": "CSS font-style: italic 或 <em>",
            "marquee": "CSS animation",
            "blink": "CSS animation",
            "frame": "iframe 或现代布局方案",
            "frameset": "现代布局方案",
            "big": "CSS font-size",
            "strike": "CSS text-decoration: line-through",
        }

        for i, line in enumerate(lines):
            for tag, alternative in deprecated_tags.items():
                if re.search(rf"<{tag}[\s>]", line, re.IGNORECASE):
                    results.append(self._create_diagnostic(
                        message=f"使用了废弃标签 <{tag}>，建议使用 {alternative}",
                        line=i + 1,
                        code_snippet=line.strip(),
                        filepath=filepath,
                    ))

        return results


class HTMLRule008_MissingFormLabel(DiagnosticRule):
    """html-008: 表单元素缺少 label"""

    def __init__(self):
        self.id = "html-008"
        self.name = "表单元素缺少label"
        self.severity = "warning"
        self.category = "accessibility"
        self.description = "input/textarea/select 等表单元素缺少关联的 label 标签"
        self.fix_suggestion = "为每个表单元素添加 <label> 标签，或使用 aria-label 属性"
        self.framework = "html"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        form_elements = []
        labeled_ids = set()

        for i, line in enumerate(lines):
            # 查找表单元素
            if re.search(r"<(input|textarea|select)\s", line, re.IGNORECASE):
                # 检查是否有关联的 label
                has_label = False
                has_aria_label = "aria-label" in line
                has_id = re.search(r"id\s*=\s*['\"](\w+)['\"]", line)

                if has_id:
                    elem_id = has_id.group(1)
                    labeled_ids.add(elem_id)

                if has_aria_label:
                    has_label = True

                # 检查前一行是否有 label
                if i > 0 and re.search(r"<label", lines[i - 1], re.IGNORECASE):
                    has_label = True

                # 检查 type="hidden" 或 type="submit" 等不需要 label 的类型
                if re.search(r'type\s*=\s*["\'](?:hidden|submit|reset|button)["\']', line, re.IGNORECASE):
                    has_label = True

                if not has_label:
                    form_elements.append((i + 1, line.strip()))

        # 检查 label 的 for 属性
        for line in lines:
            match = re.search(r'<label\s+for\s*=\s*["\'](\w+)["\']', line, re.IGNORECASE)
            if match:
                labeled_ids.add(match.group(1))

        # 报告没有 label 的表单元素
        for line_num, snippet in form_elements:
            id_match = re.search(r'id\s*=\s*["\'](\w+)["\']', snippet)
            if id_match and id_match.group(1) in labeled_ids:
                continue
            results.append(self._create_diagnostic(
                message="表单元素缺少关联的 label 标签",
                line=line_num,
                code_snippet=snippet,
                filepath=filepath,
            ))

        return results


class HTMLRule009_MissingCharset(DiagnosticRule):
    """html-009: 缺少字符编码声明"""

    def __init__(self):
        self.id = "html-009"
        self.name = "缺少字符编码声明"
        self.severity = "warning"
        self.category = "best-practice"
        self.description = "HTML 文档缺少字符编码声明，可能导致乱码"
        self.fix_suggestion = "在 head 中添加 <meta charset=\"UTF-8\">"
        self.framework = "html"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []

        if "charset" not in code:
            results.append(self._create_diagnostic(
                message="HTML 文档缺少字符编码声明，建议添加 <meta charset=\"UTF-8\">",
                line=1,
                filepath=filepath,
            ))

        return results


class HTMLRule010_ScriptPosition(DiagnosticRule):
    """html-010: script 标签位置不当"""

    def __init__(self):
        self.id = "html-010"
        self.name = "script标签位置不当"
        self.severity = "info"
        self.category = "performance"
        self.description = "script 标签应放在 body 末尾或使用 defer/async 属性"
        self.fix_suggestion = "将 script 标签移到 </body> 前，或添加 defer/async 属性"
        self.framework = "html"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        for i, line in enumerate(lines):
            if re.search(r"<script\s", line, re.IGNORECASE):
                if "defer" not in line and "async" not in line and "type=\"module\"" not in line:
                    # 检查是否在 head 中
                    in_head = False
                    for j in range(max(0, i - 10), i):
                        if "<head" in lines[j].lower():
                            in_head = True
                        if "</head>" in lines[j].lower():
                            in_head = False

                    if in_head:
                        results.append(self._create_diagnostic(
                            message="head 中的 script 标签缺少 defer/async 属性，会阻塞页面渲染",
                            line=i + 1,
                            code_snippet=line.strip(),
                            filepath=filepath,
                        ))

        return results


class HTMLRules:
    """HTML 规则集合"""

    def get_rules(self) -> List[DiagnosticRule]:
        """获取所有 HTML 诊断规则"""
        return [
            HTMLRule001_MissingAltAttribute(),
            HTMLRule002_MissingLangAttribute(),
            HTMLRule003_NonSemanticHTML(),
            HTMLRule004_MissingViewportMeta(),
            HTMLRule005_InlineStyleUsage(),
            HTMLRule006_MissingTitleTag(),
            HTMLRule007_DeprecatedTags(),
            HTMLRule008_MissingFormLabel(),
            HTMLRule009_MissingCharset(),
            HTMLRule010_ScriptPosition(),
        ]
