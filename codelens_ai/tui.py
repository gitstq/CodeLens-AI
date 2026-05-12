"""
CodeLens-AI TUI 交互式界面模块
使用 curses 库实现终端交互式诊断界面
"""

import curses
import os
import sys
from pathlib import Path
from typing import List, Optional, Tuple

from .analyzer import CodeAnalyzer, AnalysisResult, ProjectAnalysisResult
from .config import Config
from .scanner import FileScanner
from .utils import Colors


class TUIApp:
    """
    TUI 交互式应用
    提供文件浏览、实时诊断和规则筛选功能
    """

    def __init__(self, stdscr):
        """
        初始化 TUI 应用

        Args:
            stdscr: curses 标准屏幕
        """
        self.stdscr = stdscr
        self.config = Config()
        self.analyzer = CodeAnalyzer(self.config)
        self.scanner = FileScanner()

        # 状态
        self.current_dir = "."
        self.scan_results = []           # ScanResult 列表
        self.analysis_results = []       # AnalysisResult 列表
        self.selected_index = 0
        self.scroll_offset = 0
        self.current_view = "files"      # files / diagnostics / detail
        self.selected_file_result = None
        self.selected_diagnostic = None
        self.filter_severity = "hint"    # 最低显示级别
        self.running = True
        self.status_message = "按 q 退出 | Enter 查看详情 | r 重新扫描 | f 切换筛选"

        # 初始化界面
        self._init_colors()
        self._init_screen()

    def _init_colors(self):
        """初始化 curses 颜色"""
        curses.start_color()
        curses.use_default_colors()

        # 定义颜色对
        curses.init_pair(1, curses.COLOR_RED, -1)       # 错误
        curses.init_pair(2, curses.COLOR_YELLOW, -1)     # 警告
        curses.init_pair(3, curses.COLOR_BLUE, -1)       # 信息
        curses.init_pair(4, curses.COLOR_WHITE, -1)      # 提示
        curses.init_pair(5, curses.COLOR_GREEN, -1)      # 成功
        curses.init_pair(6, curses.COLOR_CYAN, -1)       # 标题
        curses.init_pair(7, curses.COLOR_MAGENTA, -1)    # 高亮

    def _init_screen(self):
        """初始化屏幕设置"""
        self.stdscr.clear()
        self.stdscr.keypad(True)
        curses.curs_set(0)  # 隐藏光标
        self.stdscr.timeout(100)

    def run(self, path: str = ".") -> int:
        """
        运行 TUI 应用

        Args:
            path: 起始目录路径

        Returns:
            退出码
        """
        self.current_dir = path
        self._scan_directory()

        while self.running:
            self._draw()
            self._handle_input()

        # 恢复终端
        curses.curs_set(1)
        self.stdscr.keypad(False)
        curses.endwin()

        return 0

    def _scan_directory(self):
        """扫描当前目录"""
        self.scan_results = self.scanner.scan(self.current_dir)
        self.analysis_results = []
        self.selected_index = 0
        self.scroll_offset = 0
        self.current_view = "files"
        self.status_message = f"扫描完成: 发现 {len(self.scan_results)} 个文件"

    def _analyze_file(self, filepath: str) -> Optional[AnalysisResult]:
        """分析单个文件"""
        try:
            return self.analyzer.analyze_file(filepath)
        except Exception:
            return None

    def _draw(self):
        """绘制界面"""
        self.stdscr.clear()
        height, width = self.stdscr.getmaxyx()

        # 标题栏
        self._draw_header(width)

        # 内容区域
        if self.current_view == "files":
            self._draw_file_list(height, width)
        elif self.current_view == "diagnostics":
            self._draw_diagnostic_list(height, width)
        elif self.current_view == "detail":
            self._draw_detail(height, width)

        # 状态栏
        self._draw_status(width)

        self.stdscr.refresh()

    def _draw_header(self, width: int):
        """绘制标题栏"""
        title = " CodeLens-AI - 交互式诊断 "
        try:
            self.stdscr.addstr(0, 0, title, curses.color_pair(6) | curses.A_BOLD)
        except curses.error:
            pass

        # 右侧信息
        info = f" 目录: {self.current_dir} "
        try:
            self.stdscr.addstr(0, width - len(info) - 1, info, curses.A_DIM)
        except curses.error:
            pass

        # 分隔线
        try:
            self.stdscr.addstr(1, 0, "-" * width, curses.A_DIM)
        except curses.error:
            pass

    def _draw_file_list(self, height: int, width: int):
        """绘制文件列表"""
        max_visible = height - 4  # 标题 + 状态栏

        for i in range(max_visible):
            idx = i + self.scroll_offset
            if idx >= len(self.scan_results):
                break

            sr = self.scan_results[idx]
            y = i + 2

            # 检查是否已分析
            is_analyzed = idx < len(self.analysis_results)
            result = self.analysis_results[idx] if is_analyzed else None

            # 选中高亮
            if idx == self.selected_index:
                try:
                    self.stdscr.addstr(y, 0, " " * width, curses.A_REVERSE)
                except curses.error:
                    pass

            # 文件名
            filename = os.path.basename(sr.filepath)
            if len(filename) > 40:
                filename = "..." + filename[-37:]

            # 框架标签
            fw_tag = f"[{sr.framework:6s}]"

            # 诊断计数
            if result:
                count_str = f"E:{result.error_count} W:{result.warning_count} I:{result.info_count}"
            else:
                count_str = "未分析"

            line = f"  {fw_tag}  {filename:<42s}  {count_str}"

            # 颜色
            color = curses.A_NORMAL
            if idx == self.selected_index:
                color = curses.A_REVERSE
            elif result and result.error_count > 0:
                color = curses.color_pair(1)
            elif result and result.warning_count > 0:
                color = curses.color_pair(2)

            try:
                self.stdscr.addstr(y, 1, line, color)
            except curses.error:
                pass

    def _draw_diagnostic_list(self, height: int, width: int):
        """绘制诊断结果列表"""
        if not self.selected_file_result:
            return

        result = self.selected_file_result
        filtered = [
            d for d in result.diagnostics
            if d.severity in self._get_visible_severities()
        ]

        max_visible = height - 4

        # 文件信息
        info = f" 文件: {result.filepath} | 框架: {result.framework} | 行数: {result.total_lines} "
        try:
            self.stdscr.addstr(2, 0, info, curses.color_pair(6))
        except curses.error:
            pass

        for i in range(max_visible):
            idx = i + self.scroll_offset
            if idx >= len(filtered):
                break

            diag = filtered[idx]
            y = i + 3

            # 严重级别颜色
            if diag.severity == "error":
                color = curses.color_pair(1)
                icon = "[X]"
            elif diag.severity == "warning":
                color = curses.color_pair(2)
                icon = "[!]"
            elif diag.severity == "info":
                color = curses.color_pair(3)
                icon = "[i]"
            else:
                color = curses.color_pair(4)
                icon = "[>]"

            # 选中高亮
            if idx == self.selected_index:
                color = color | curses.A_REVERSE

            loc = f"L{diag.line}" if diag.line > 0 else ""
            line = f"  {icon} {diag.rule_id:12s} {loc:>5s}  {diag.message}"

            # 截断
            if len(line) > width - 2:
                line = line[: width - 5] + "..."

            try:
                self.stdscr.addstr(y, 1, line, color)
            except curses.error:
                pass

    def _draw_detail(self, height: int, width: int):
        """绘制诊断详情"""
        if not self.selected_diagnostic:
            return

        diag = self.selected_diagnostic
        y = 2

        lines = [
            f" 规则ID:   {diag.rule_id}",
            f" 规则名:   {diag.rule_name}",
            f" 严重级别: {diag.severity}",
            f" 分类:     {diag.category}",
            f" 位置:     行 {diag.line}, 列 {diag.column}" if diag.line > 0 else "",
            f"",
            f" 描述:",
            f"   {diag.message}",
            f"",
            f" 修复建议:",
            f"   {diag.fix_suggestion}",
        ]

        if diag.code_snippet:
            lines.extend([
                "",
                " 代码片段:",
                f"   {diag.code_snippet}",
            ])

        for line in lines:
            if y >= height - 2:
                break
            if not line:
                y += 1
                continue

            # 截断长行
            if len(line) > width - 2:
                line = line[: width - 5] + "..."

            try:
                self.stdscr.addstr(y, 0, line, curses.A_NORMAL)
            except curses.error:
                pass
            y += 1

    def _draw_status(self, width: int):
        """绘制状态栏"""
        height, _ = self.stdscr.getmaxyx()
        y = height - 1

        # 分隔线
        try:
            self.stdscr.addstr(y - 1, 0, "-" * width, curses.A_DIM)
        except curses.error:
            pass

        # 状态信息
        status = f" {self.status_message} "
        try:
            self.stdscr.addstr(y, 0, status, curses.A_DIM)
        except curses.error:
            pass

    def _handle_input(self):
        """处理键盘输入"""
        try:
            key = self.stdscr.getch()
        except Exception:
            return

        if key == ord("q") or key == 27:  # q 或 ESC
            self.running = False

        elif key == ord("r"):
            # 重新扫描
            self._scan_directory()

        elif key == ord("f"):
            # 切换严重级别筛选
            levels = ["error", "warning", "info", "hint"]
            idx = levels.index(self.filter_severity)
            self.filter_severity = levels[(idx + 1) % len(levels)]
            self.status_message = f"筛选级别: {self.filter_severity}"

        elif key == curses.KEY_UP:
            if self.selected_index > 0:
                self.selected_index -= 1
                if self.selected_index < self.scroll_offset:
                    self.scroll_offset = self.selected_index

        elif key == curses.KEY_DOWN:
            max_items = self._get_max_items()
            if self.selected_index < max_items - 1:
                self.selected_index += 1
                height, _ = self.stdscr.getmaxyx()
                max_visible = height - 4
                if self.selected_index >= self.scroll_offset + max_visible:
                    self.scroll_offset = self.selected_index - max_visible + 1

        elif key == curses.KEY_PPAGE:  # Page Up
            self.scroll_offset = max(0, self.scroll_offset - 10)
            self.selected_index = max(0, self.selected_index - 10)

        elif key == curses.KEY_NPAGE:  # Page Down
            max_items = self._get_max_items()
            self.scroll_offset = min(max_items, self.scroll_offset + 10)
            self.selected_index = min(max_items - 1, self.selected_index + 10)

        elif key == ord("\n") or key == curses.KEY_RIGHT:
            # Enter 或右箭头：进入详情
            self._handle_enter()

        elif key == curses.KEY_LEFT or key == curses.KEY_BACKSPACE:
            # 返回上一级
            if self.current_view == "detail":
                self.current_view = "diagnostics"
                self.scroll_offset = 0
                self.selected_index = 0
            elif self.current_view == "diagnostics":
                self.current_view = "files"
                self.scroll_offset = 0
                self.selected_index = 0

        elif key == ord("a"):
            # 分析所有文件
            self._analyze_all()

    def _handle_enter(self):
        """处理 Enter 键"""
        if self.current_view == "files":
            # 分析选中的文件
            idx = self.selected_index
            if idx < len(self.scan_results):
                sr = self.scan_results[idx]
                result = self._analyze_file(sr.filepath)
                if result:
                    # 确保列表足够长
                    while len(self.analysis_results) <= idx:
                        self.analysis_results.append(None)
                    self.analysis_results[idx] = result
                    self.selected_file_result = result
                    self.current_view = "diagnostics"
                    self.scroll_offset = 0
                    self.selected_index = 0
                    self.status_message = f"分析完成: {len(result.diagnostics)} 个问题"

        elif self.current_view == "diagnostics" and self.selected_file_result:
            filtered = [
                d for d in self.selected_file_result.diagnostics
                if d.severity in self._get_visible_severities()
            ]
            if self.selected_index < len(filtered):
                self.selected_diagnostic = filtered[self.selected_index]
                self.current_view = "detail"

    def _analyze_all(self):
        """分析所有扫描到的文件"""
        self.status_message = "正在分析所有文件..."
        self._draw()

        self.analysis_results = []
        for i, sr in enumerate(self.scan_results):
            result = self._analyze_file(sr.filepath)
            self.analysis_results.append(result)
            self.status_message = f"分析中... ({i + 1}/{len(self.scan_results)})"
            self._draw()

        total = sum(len(r.diagnostics) for r in self.analysis_results if r)
        self.status_message = f"分析完成: 共发现 {total} 个问题"

    def _get_max_items(self) -> int:
        """获取当前视图的最大项目数"""
        if self.current_view == "files":
            return len(self.scan_results)
        elif self.current_view == "diagnostics" and self.selected_file_result:
            return len([
                d for d in self.selected_file_result.diagnostics
                if d.severity in self._get_visible_severities()
            ])
        return 0

    def _get_visible_severities(self) -> list:
        """获取当前可见的严重级别"""
        levels = ["error", "warning", "info", "hint"]
        idx = levels.index(self.filter_severity)
        return levels[idx:]


def run_tui_app(path: str = ".") -> int:
    """
    启动 TUI 应用

    Args:
        path: 起始目录路径

    Returns:
        退出码
    """
    try:
        stdscr = curses.initscr()
        app = TUIApp(stdscr)
        return app.run(path)
    except KeyboardInterrupt:
        curses.endwin()
        return 0
    except Exception as e:
        curses.endwin()
        print(f"TUI 错误: {e}", file=sys.stderr)
        return 1
