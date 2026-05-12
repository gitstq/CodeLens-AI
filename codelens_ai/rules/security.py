"""
CodeLens-AI 安全漏洞检测规则模块
包含 8+ 条安全漏洞检测规则
"""

import re
from typing import List
from .base import DiagnosticRule, Diagnostic


class SecRule001_XSSRisk(DiagnosticRule):
    """sec-001: XSS 漏洞风险"""

    def __init__(self):
        self.id = "sec-001"
        self.name = "XSS漏洞风险"
        self.severity = "error"
        self.category = "security"
        self.description = "代码中存在跨站脚本攻击（XSS）风险，用户输入未经转义直接插入到 DOM 中"
        self.fix_suggestion = "对所有用户输入进行 HTML 转义，使用 textContent 替代 innerHTML"
        self.framework = "generic"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        # 检测危险的 DOM 操作
        dangerous_patterns = [
            (r"\.innerHTML\s*=", "innerHTML 赋值可能导致 XSS 攻击"),
            (r"\.outerHTML\s*=", "outerHTML 赋值可能导致 XSS 攻击"),
            (r"document\.write\s*\(", "document.write 可能导致 XSS 攻击"),
            (r"\.insertAdjacentHTML\s*\(", "insertAdjacentHTML 可能导致 XSS 攻击"),
        ]

        for i, line in enumerate(lines):
            for pattern, message in dangerous_patterns:
                if re.search(pattern, line):
                    # 检查是否使用了消毒
                    if not re.search(r"(sanitize|escape|DOMPurify|purify|encode)", line):
                        results.append(self._create_diagnostic(
                            message=message,
                            line=i + 1,
                            code_snippet=line.strip(),
                            filepath=filepath,
                        ))

        return results


class SecRule002_EvalUsage(DiagnosticRule):
    """sec-002: eval 使用"""

    def __init__(self):
        self.id = "sec-002"
        self.name = "eval使用"
        self.severity = "error"
        self.category = "security"
        self.description = "使用 eval() 执行任意代码存在严重安全风险"
        self.fix_suggestion = "避免使用 eval()，使用 JSON.parse() 解析 JSON，或使用 Function 构造函数替代"
        self.framework = "generic"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        for i, line in enumerate(lines):
            if re.search(r"\beval\s*\(", line):
                results.append(self._create_diagnostic(
                    message="eval() 可以执行任意代码，存在严重安全风险",
                    line=i + 1,
                    code_snippet=line.strip(),
                    filepath=filepath,
                ))

        return results


class SecRule003_InnerHTML(DiagnosticRule):
    """sec-003: innerHTML 赋值"""

    def __init__(self):
        self.id = "sec-003"
        self.name = "innerHTML赋值"
        self.severity = "error"
        self.category = "security"
        self.description = "直接使用 innerHTML 赋值可能导致 XSS 攻击"
        self.fix_suggestion = "使用 textContent 或 DOM API 创建元素"
        self.framework = "generic"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        for i, line in enumerate(lines):
            if re.search(r"\.innerHTML\s*=\s*", line):
                # 检查是否赋值了变量（可能是用户输入）
                if re.search(r"\.innerHTML\s*=\s*\w+", line):
                    if not re.search(r"(sanitize|escape|DOMPurify|purify)", line):
                        results.append(self._create_diagnostic(
                            message="innerHTML 赋值未经过消毒处理，可能存在 XSS 风险",
                            line=i + 1,
                            code_snippet=line.strip(),
                            filepath=filepath,
                        ))

        return results


class SecRule004_HardcodedSecrets(DiagnosticRule):
    """sec-004: 硬编码密钥/Token"""

    def __init__(self):
        self.id = "sec-004"
        self.name = "硬编码密钥/Token"
        self.severity = "error"
        self.category = "security"
        self.description = "代码中硬编码了密钥、Token 或其他敏感信息"
        self.fix_suggestion = "使用环境变量或密钥管理服务存储敏感信息"
        self.framework = "generic"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        secret_patterns = [
            (r"(?:api[_-]?key|apikey)\s*[:=]\s*['\"]([^'\"]{8,})['\"]", "API Key"),
            (r"(?:secret|password|passwd|pwd)\s*[:=]\s*['\"]([^'\"]{6,})['\"]", "密码/密钥"),
            (r"(?:token|auth|access[_-]?token)\s*[:=]\s*['\"]([^'\"]{8,})['\"]", "Token"),
            (r"(?:private[_-]?key|encryption[_-]?key)\s*[:=]\s*['\"]([^'\"]{8,})['\"]", "私钥"),
            (r"(?:Bearer|Basic)\s+['\"]([^'\"]{10,})['\"]", "认证凭证"),
        ]

        for i, line in enumerate(lines):
            # 跳过注释行
            stripped = line.strip()
            if stripped.startswith(("//", "#", "*", "/*", "<!--")):
                continue

            for pattern, secret_type in secret_patterns:
                match = re.search(pattern, line, re.IGNORECASE)
                if match:
                    # 排除占位符
                    value = match.group(1)
                    if not re.match(r"^(?:your|xxx|placeholder|example|test|demo|changeme|TODO)", value, re.IGNORECASE):
                        results.append(self._create_diagnostic(
                            message=f"检测到硬编码的{secret_type}，请使用环境变量替代",
                            line=i + 1,
                            code_snippet=line.strip()[:80] + "...",
                            filepath=filepath,
                        ))

        return results


class SecRule005_RedoS(DiagnosticRule):
    """sec-005: 不安全的正则表达式（ReDoS）"""

    def __init__(self):
        self.id = "sec-005"
        self.name = "不安全的正则表达式"
        self.severity = "warning"
        self.category = "security"
        self.description = "正则表达式可能存在回溯爆炸风险（ReDoS），导致拒绝服务"
        self.fix_suggestion = "避免使用嵌套量词，使用原子分组或占有量词限制回溯"
        self.framework = "generic"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        for i, line in enumerate(lines):
            # 检测嵌套量词模式
            if re.search(r"\([^)]*[+*][^)]*[+*][^)]*\)", line):
                results.append(self._create_diagnostic(
                    message="正则表达式包含嵌套量词，可能存在 ReDoS 风险",
                    line=i + 1,
                    code_snippet=line.strip(),
                    filepath=filepath,
                ))

            # 检测重叠的交替分支
            if re.search(r"\([^)]*\|[^)]*\)\{", line):
                if re.search(r"\([^)]*\|[^)]*\)\{[^}]*[+*]", line):
                    results.append(self._create_diagnostic(
                        message="正则表达式交替分支与量词组合可能存在 ReDoS 风险",
                        line=i + 1,
                        code_snippet=line.strip(),
                        filepath=filepath,
                    ))

        return results


class SecRule006_UnescapedUserInput(DiagnosticRule):
    """sec-006: 未转义的用户输入"""

    def __init__(self):
        self.id = "sec-006"
        self.name = "未转义的用户输入"
        self.severity = "error"
        self.category = "security"
        self.description = "用户输入未经转义直接用于 DOM 操作或 URL 构建"
        self.fix_suggestion = "对所有用户输入进行适当的转义和验证"
        self.framework = "generic"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        # 检测可能包含用户输入的变量名
        user_input_vars = [
            "userInput", "user_input", "input", "params", "query",
            "search", "formData", "req.body", "req.query", "req.params",
        ]

        for i, line in enumerate(lines):
            for var in user_input_vars:
                if re.search(rf"\b{re.escape(var)}\b", line, re.IGNORECASE):
                    # 检查是否在危险的上下文中使用
                    if re.search(r"\.innerHTML", line) or re.search(r"document\.write", line):
                        if not re.search(r"(escape|sanitize|encode|DOMPurify)", line):
                            results.append(self._create_diagnostic(
                                message=f"变量 '{var}' 可能包含用户输入，在 DOM 操作中未转义",
                                line=i + 1,
                                code_snippet=line.strip(),
                                filepath=filepath,
                            ))

        return results


class SecRule007_InsecureHTTP(DiagnosticRule):
    """sec-007: 不安全的 HTTP 请求"""

    def __init__(self):
        self.id = "sec-007"
        self.name = "不安全的HTTP请求"
        self.severity = "warning"
        self.category = "security"
        self.description = "使用 HTTP 而非 HTTPS 发送请求，数据可能被窃听"
        self.fix_suggestion = "使用 HTTPS 替代 HTTP，确保数据传输加密"
        self.framework = "generic"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        for i, line in enumerate(lines):
            # 检测 HTTP URL（排除注释和 localhost）
            if re.search(r'http://(?!localhost|127\.0\.0\.1|0\.0\.0\.0)', line):
                stripped = line.strip()
                if not stripped.startswith(("//", "#", "*", "/*", "<!--")):
                    results.append(self._create_diagnostic(
                        message="使用不安全的 HTTP 协议，建议使用 HTTPS",
                        line=i + 1,
                        code_snippet=line.strip(),
                        filepath=filepath,
                    ))

        return results


class SecRule008_SensitiveInfoLeak(DiagnosticRule):
    """sec-008: 敏感信息泄露"""

    def __init__(self):
        self.id = "sec-008"
        self.name = "敏感信息泄露"
        self.severity = "warning"
        self.category = "security"
        self.description = "代码中可能泄露敏感信息，如将错误详情暴露给用户"
        self.fix_suggestion = "在生产环境中过滤错误详情，不要将堆栈信息返回给客户端"
        self.framework = "generic"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        # 检测可能泄露敏感信息的模式
        leak_patterns = [
            (r"console\.log\s*\(\s*(?:error|err|exception|stack)\b", "console.log 输出错误信息可能泄露敏感数据"),
            (r"res\.json\s*\(\s*\{[^}]*error[^}]*\}", "错误信息直接返回给客户端"),
            (r"res\.send\s*\(\s*(?:error|err|stack)", "错误对象直接发送给客户端"),
        ]

        for i, line in enumerate(lines):
            for pattern, message in leak_patterns:
                if re.search(pattern, line, re.IGNORECASE):
                    results.append(self._create_diagnostic(
                        message=message,
                        line=i + 1,
                        code_snippet=line.strip(),
                        filepath=filepath,
                    ))

        return results


class SecRule009_PostMessageOrigin(DiagnosticRule):
    """sec-009: postMessage 缺少 origin 验证"""

    def __init__(self):
        self.id = "sec-009"
        self.name = "postMessage缺少origin验证"
        self.severity = "error"
        self.category = "security"
        self.description = "postMessage 的 message 事件监听器未验证 origin，可能接收恶意消息"
        self.fix_suggestion = "在 message 事件处理中验证 event.origin"
        self.framework = "generic"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        for i, line in enumerate(lines):
            if re.search(r"onmessage|addEventListener\s*\(\s*['\"]message['\"]", line):
                # 检查后续是否有 origin 验证
                block_end = min(i + 15, len(lines))
                block = "\n".join(lines[i:block_end])
                if "origin" not in block:
                    results.append(self._create_diagnostic(
                        message="postMessage 事件监听器缺少 origin 验证",
                        line=i + 1,
                        code_snippet=line.strip(),
                        filepath=filepath,
                    ))

        return results


class SecRule010_WeakCrypto(DiagnosticRule):
    """sec-010: 使用弱加密算法"""

    def __init__(self):
        self.id = "sec-010"
        self.name = "使用弱加密算法"
        self.severity = "error"
        self.category = "security"
        self.description = "使用了不安全的加密或哈希算法（如 MD5、SHA1）"
        self.fix_suggestion = "使用 SHA-256 或更强的算法替代 MD5/SHA1"
        self.framework = "generic"

    def check(self, code: str, filepath: str = "") -> List[Diagnostic]:
        results = []
        lines = code.splitlines()

        weak_algos = {
            "md5": "MD5",
            "sha1": "SHA-1",
            "des": "DES",
            "rc4": "RC4",
            "ecb": "ECB 模式",
        }

        for i, line in enumerate(lines):
            stripped = line.strip()
            if stripped.startswith(("//", "#", "*", "/*", "<!--")):
                continue

            for algo_key, algo_name in weak_algos.items():
                if re.search(rf"\b{algo_key}\b", line, re.IGNORECASE):
                    results.append(self._create_diagnostic(
                        message=f"使用了不安全的 {algo_name} 算法，建议使用更安全的替代方案",
                        line=i + 1,
                        code_snippet=line.strip(),
                        filepath=filepath,
                    ))

        return results


class SecurityRules:
    """安全漏洞检测规则集合"""

    def get_rules(self) -> List[DiagnosticRule]:
        """获取所有安全检测规则"""
        return [
            SecRule001_XSSRisk(),
            SecRule002_EvalUsage(),
            SecRule003_InnerHTML(),
            SecRule004_HardcodedSecrets(),
            SecRule005_RedoS(),
            SecRule006_UnescapedUserInput(),
            SecRule007_InsecureHTTP(),
            SecRule008_SensitiveInfoLeak(),
            SecRule009_PostMessageOrigin(),
            SecRule010_WeakCrypto(),
        ]
