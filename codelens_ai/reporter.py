"""
CodeLens-AI 报告生成器模块
支持终端彩色输出、JSON 结构化输出和 HTML 报告
"""

import json
import os
import sys
from datetime import datetime
from typing import List, Optional

from .analyzer import AnalysisResult, ProjectAnalysisResult
from .utils import Colors, severity_to_color, SEVERITY_ICONS, truncate


class BaseReporter:
    """报告生成器基类"""

    def __init__(self, no_color: bool = False):
        """
        初始化报告生成器

        Args:
            no_color: 是否禁用颜色输出
        """
        self.no_color = no_color
        if no_color:
            Colors.disable()

    def report_project(self, result: ProjectAnalysisResult) -> str:
        """生成项目分析报告"""
        raise NotImplementedError

    def report_file(self, result: AnalysisResult) -> str:
        """生成单文件分析报告"""
        raise NotImplementedError


class TerminalReporter(BaseReporter):
    """
    终端报告生成器
    使用 ANSI 颜色代码在终端中显示诊断结果
    """

    def report_project(self, result: ProjectAnalysisResult) -> str:
        """
        生成项目分析报告（终端格式）

        Args:
            result: 项目分析结果

        Returns:
            格式化的报告字符串
        """
        lines = []
        c = Colors

        # 标题
        lines.append("")
        lines.append(f"{c.BOLD}{c.CYAN}{'=' * 60}{c.RESET}")
        lines.append(f"{c.BOLD}{c.CYAN}  CodeLens-AI 代码诊断报告{c.RESET}")
        lines.append(f"{c.BOLD}{c.CYAN}{'=' * 60}{c.RESET}")
        lines.append("")

        # 摘要
        lines.append(f"  扫描文件: {c.BOLD}{result.total_files}{c.RESET}  |  "
                     f"耗时: {c.BOLD}{result.scan_time:.2f}s{c.RESET}")
        lines.append("")

        # 统计
        summary = result.to_dict()["summary"]
        lines.append(f"  {c.RED}[X] 错误: {summary['errors']}{c.RESET}  "
                     f"{c.YELLOW}[!] 警告: {summary['warnings']}{c.RESET}  "
                     f"{c.BLUE}[i] 信息: {summary['info']}{c.RESET}  "
                     f"{c.DIM}[>] 提示: {summary['hints']}{c.RESET}")
        lines.append(f"  {c.BOLD}总计: {summary['total']}{c.RESET}")
        lines.append("")

        # 分隔线
        lines.append(f"{c.DIM}{'-' * 60}{c.RESET}")

        # 各文件详情
        for file_result in result.files:
            if file_result.diagnostics:
                lines.append("")
                lines.append(self.report_file(file_result))

        # 无问题
        if result.total_diagnostics == 0:
            lines.append("")
            lines.append(f"  {c.GREEN}{c.BOLD}未发现代码质量问题！{c.RESET}")
            lines.append("")

        lines.append(f"{c.DIM}{'-' * 60}{c.RESET}")
        lines.append("")

        return "\n".join(lines)

    def report_file(self, result: AnalysisResult) -> str:
        """
        生成单文件分析报告（终端格式）

        Args:
            result: 单文件分析结果

        Returns:
            格式化的报告字符串
        """
        lines = []
        c = Colors

        # 文件标题
        lines.append(f"  {c.BOLD}{result.filepath}{c.RESET} "
                     f"{c.DIM}({result.framework}, {result.total_lines} 行){c.RESET}")
        lines.append("")

        # 诊断结果
        for diag in result.diagnostics:
            color = severity_to_color(diag.severity)
            icon = SEVERITY_ICONS.get(diag.severity, "?")

            # 位置信息
            loc = f"{diag.line}"
            if diag.column > 0:
                loc += f":{diag.column}"

            # 问题描述
            msg_line = (f"    {c.BOLD}[{icon}]{c.RESET} "
                        f"{getattr(c, color)}{diag.rule_id}{c.RESET} "
                        f"{c.DIM}{loc}{c.RESET}  "
                        f"{getattr(c, color)}{diag.message}{c.RESET}")
            lines.append(msg_line)

            # 代码片段
            if diag.code_snippet:
                snippet = truncate(diag.code_snippet, 100)
                lines.append(f"    {c.DIM}    > {snippet}{c.RESET}")

            # 修复建议
            if diag.fix_suggestion:
                fix = truncate(diag.fix_suggestion, 90)
                lines.append(f"    {c.GREEN}    修复: {fix}{c.RESET}")

            lines.append("")

        return "\n".join(lines)


class JSONReporter(BaseReporter):
    """
    JSON 报告生成器
    输出结构化的 JSON 格式报告
    """

    def report_project(self, result: ProjectAnalysisResult) -> str:
        """
        生成项目分析报告（JSON 格式）

        Args:
            result: 项目分析结果

        Returns:
            JSON 字符串
        """
        data = result.to_dict()
        data["timestamp"] = datetime.now().isoformat()
        data["version"] = "1.0.0"

        return json.dumps(data, ensure_ascii=False, indent=2)

    def report_file(self, result: AnalysisResult) -> str:
        """
        生成单文件分析报告（JSON 格式）

        Args:
            result: 单文件分析结果

        Returns:
            JSON 字符串
        """
        data = result.to_dict()
        data["timestamp"] = datetime.now().isoformat()

        return json.dumps(data, ensure_ascii=False, indent=2)


class HTMLReporter(BaseReporter):
    """
    HTML 报告生成器
    生成可独立打开的 HTML 报告文件
    """

    def report_project(self, result: ProjectAnalysisResult) -> str:
        """
        生成项目分析报告（HTML 格式）

        Args:
            result: 项目分析结果

        Returns:
            HTML 字符串
        """
        summary = result.to_dict()["summary"]
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # 生成文件详情 HTML
        files_html = ""
        for file_result in result.files:
            if not file_result.diagnostics:
                continue

            files_html += f"""
            <div class="file-section">
                <h3 class="file-header">
                    <span class="icon">📄</span>
                    {self._escape_html(file_result.filepath)}
                    <span class="badge">{file_result.framework}</span>
                    <span class="badge">{file_result.total_lines} 行</span>
                </h3>
                <table class="diagnostics-table">
                    <thead>
                        <tr>
                            <th>严重级别</th>
                            <th>规则</th>
                            <th>位置</th>
                            <th>描述</th>
                            <th>修复建议</th>
                        </tr>
                    </thead>
                    <tbody>"""

            for diag in file_result.diagnostics:
                severity_class = f"severity-{diag.severity}"
                loc = f"行 {diag.line}"
                if diag.column > 0:
                    loc += f", 列 {diag.column}"

                files_html += f"""
                        <tr class="{severity_class}">
                            <td><span class="severity-badge {severity_class}">{diag.severity}</span></td>
                            <td><code>{self._escape_html(diag.rule_id)}</code></td>
                            <td>{loc}</td>
                            <td>{self._escape_html(diag.message)}</td>
                            <td>{self._escape_html(diag.fix_suggestion)}</td>
                        </tr>"""

            files_html += """
                    </tbody>
                </table>
            </div>"""

        # 无问题时的提示
        if result.total_diagnostics == 0:
            files_html = """
            <div class="no-issues">
                <span class="icon">✅</span>
                <p>未发现代码质量问题！</p>
            </div>"""

        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>CodeLens-AI 诊断报告</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #0d1117;
            color: #c9d1d9;
            line-height: 1.6;
            padding: 20px;
        }}
        .container {{ max-width: 1200px; margin: 0 auto; }}
        .header {{
            background: linear-gradient(135deg, #1a1e2e, #161b22);
            border: 1px solid #30363d;
            border-radius: 12px;
            padding: 30px;
            margin-bottom: 24px;
        }}
        .header h1 {{
            color: #58a6ff;
            font-size: 28px;
            margin-bottom: 8px;
        }}
        .header .timestamp {{ color: #8b949e; font-size: 14px; }}
        .summary {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 16px;
            margin-bottom: 24px;
        }}
        .summary-card {{
            background: #161b22;
            border: 1px solid #30363d;
            border-radius: 8px;
            padding: 20px;
            text-align: center;
        }}
        .summary-card .number {{
            font-size: 32px;
            font-weight: bold;
        }}
        .summary-card .label {{ color: #8b949e; font-size: 14px; }}
        .card-errors .number {{ color: #f85149; }}
        .card-warnings .number {{ color: #d29922; }}
        .card-info .number {{ color: #58a6ff; }}
        .card-hints .number {{ color: #8b949e; }}
        .card-total .number {{ color: #c9d1d9; }}
        .card-files .number {{ color: #7ee787; }}
        .file-section {{
            background: #161b22;
            border: 1px solid #30363d;
            border-radius: 8px;
            margin-bottom: 16px;
            overflow: hidden;
        }}
        .file-header {{
            padding: 16px 20px;
            background: #1c2128;
            border-bottom: 1px solid #30363d;
            font-size: 15px;
            display: flex;
            align-items: center;
            gap: 8px;
            flex-wrap: wrap;
        }}
        .badge {{
            background: #30363d;
            color: #8b949e;
            padding: 2px 8px;
            border-radius: 12px;
            font-size: 12px;
        }}
        .diagnostics-table {{
            width: 100%;
            border-collapse: collapse;
        }}
        .diagnostics-table th {{
            background: #1c2128;
            padding: 10px 16px;
            text-align: left;
            font-size: 13px;
            color: #8b949e;
            border-bottom: 1px solid #30363d;
        }}
        .diagnostics-table td {{
            padding: 10px 16px;
            border-bottom: 1px solid #21262d;
            font-size: 14px;
        }}
        .diagnostics-table tr:hover {{ background: #1c2128; }}
        .severity-badge {{
            padding: 2px 8px;
            border-radius: 4px;
            font-size: 12px;
            font-weight: bold;
        }}
        .severity-error {{ background: #3d1214; color: #f85149; }}
        .severity-warning {{ background: #3d2e00; color: #d29922; }}
        .severity-info {{ background: #0c2d6b; color: #58a6ff; }}
        .severity-hint {{ background: #21262d; color: #8b949e; }}
        .severity-error {{ background: rgba(248,81,73,0.15); color: #f85149; }}
        .severity-warning {{ background: rgba(210,153,34,0.15); color: #d29922; }}
        .severity-info {{ background: rgba(88,166,255,0.15); color: #58a6ff; }}
        .severity-hint {{ background: rgba(139,148,158,0.15); color: #8b949e; }}
        code {{ background: #30363d; padding: 2px 6px; border-radius: 4px; font-size: 13px; }}
        .no-issues {{
            text-align: center;
            padding: 60px 20px;
            color: #7ee787;
            font-size: 18px;
        }}
        .no-issues .icon {{ font-size: 48px; display: block; margin-bottom: 16px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>CodeLens-AI 诊断报告</h1>
            <div class="timestamp">生成时间: {timestamp}</div>
        </div>

        <div class="summary">
            <div class="summary-card card-files">
                <div class="number">{result.total_files}</div>
                <div class="label">扫描文件</div>
            </div>
            <div class="summary-card card-errors">
                <div class="number">{summary['errors']}</div>
                <div class="label">错误</div>
            </div>
            <div class="summary-card card-warnings">
                <div class="number">{summary['warnings']}</div>
                <div class="label">警告</div>
            </div>
            <div class="summary-card card-info">
                <div class="number">{summary['info']}</div>
                <div class="label">信息</div>
            </div>
            <div class="summary-card card-hints">
                <div class="number">{summary['hints']}</div>
                <div class="label">提示</div>
            </div>
            <div class="summary-card card-total">
                <div class="number">{summary['total']}</div>
                <div class="label">总计</div>
            </div>
        </div>

        {files_html}
    </div>
</body>
</html>"""

        return html

    def report_file(self, result: AnalysisResult) -> str:
        """生成单文件 HTML 报告"""
        project_result = ProjectAnalysisResult(files=[result], total_files=1)
        return self.report_project(project_result)

    @staticmethod
    def _escape_html(text: str) -> str:
        """转义 HTML 特殊字符"""
        text = text.replace("&", "&amp;")
        text = text.replace("<", "&lt;")
        text = text.replace(">", "&gt;")
        text = text.replace('"', "&quot;")
        text = text.replace("'", "&#39;")
        return text


def get_reporter(output_format: str, no_color: bool = False) -> BaseReporter:
    """
    工厂函数：根据输出格式创建对应的报告生成器

    Args:
        output_format: 输出格式 (terminal/json/html)
        no_color: 是否禁用颜色

    Returns:
        报告生成器实例
    """
    reporters = {
        "terminal": TerminalReporter,
        "json": JSONReporter,
        "html": HTMLReporter,
    }

    reporter_class = reporters.get(output_format, TerminalReporter)
    return reporter_class(no_color=no_color)
