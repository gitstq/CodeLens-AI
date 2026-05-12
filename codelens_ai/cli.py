"""
CodeLens-AI CLI 命令行解析模块
使用 argparse 实现命令行接口
"""

import argparse
import sys
from typing import List, Optional

from . import __version__
from .analyzer import CodeAnalyzer
from .config import Config
from .reporter import get_reporter
from .utils import Colors, severity_to_color, SEVERITY_ICONS, truncate


def create_parser() -> argparse.ArgumentParser:
    """
    创建 CLI 参数解析器

    Returns:
        ArgumentParser 实例
    """
    parser = argparse.ArgumentParser(
        prog="codelens",
        description="CodeLens-AI - AI 生成代码智能诊断引擎",
        epilog="示例: codelens scan ./src --framework react --output json",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "-v", "--version",
        action="version",
        version=f"CodeLens-AI v{__version__}",
    )

    subparsers = parser.add_subparsers(
        dest="command",
        title="可用命令",
        description="CodeLens-AI 提供以下命令",
    )

    # scan 命令
    scan_parser = subparsers.add_parser(
        "scan",
        help="扫描文件或目录，执行代码诊断",
        description="递归扫描指定路径下的文件，执行代码质量诊断",
    )
    scan_parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="要扫描的文件或目录路径（默认为当前目录）",
    )
    scan_parser.add_argument(
        "--framework", "-f",
        choices=["auto", "react", "vue", "svelte", "html", "generic"],
        default="auto",
        help="指定框架类型（默认: auto 自动检测）",
    )
    scan_parser.add_argument(
        "--severity", "-s",
        choices=["error", "warning", "info", "hint"],
        default="hint",
        help="最低报告级别（默认: hint）",
    )
    scan_parser.add_argument(
        "--output", "-o",
        choices=["terminal", "json", "html"],
        default="terminal",
        help="输出格式（默认: terminal）",
    )
    scan_parser.add_argument(
        "--config", "-c",
        default=None,
        help="自定义配置文件路径",
    )
    scan_parser.add_argument(
        "--ignore", "-i",
        nargs="*",
        default=[],
        help="忽略的规则ID列表",
    )
    scan_parser.add_argument(
        "--no-color",
        action="store_true",
        default=False,
        help="禁用彩色输出",
    )
    scan_parser.add_argument(
        "--output-file",
        default=None,
        help="将报告输出到指定文件（JSON/HTML 格式时有效）",
    )

    # check 命令
    check_parser = subparsers.add_parser(
        "check",
        help="检查单个文件",
        description="对单个文件执行详细的代码诊断",
    )
    check_parser.add_argument(
        "file",
        help="要检查的文件路径",
    )
    check_parser.add_argument(
        "--framework", "-f",
        choices=["auto", "react", "vue", "svelte", "html", "generic"],
        default="auto",
        help="指定框架类型（默认: auto 自动检测）",
    )
    check_parser.add_argument(
        "--severity", "-s",
        choices=["error", "warning", "info", "hint"],
        default="hint",
        help="最低报告级别（默认: hint）",
    )
    check_parser.add_argument(
        "--output", "-o",
        choices=["terminal", "json", "html"],
        default="terminal",
        help="输出格式（默认: terminal）",
    )
    check_parser.add_argument(
        "--config", "-c",
        default=None,
        help="自定义配置文件路径",
    )
    check_parser.add_argument(
        "--ignore", "-i",
        nargs="*",
        default=[],
        help="忽略的规则ID列表",
    )
    check_parser.add_argument(
        "--no-color",
        action="store_true",
        default=False,
        help="禁用彩色输出",
    )
    check_parser.add_argument(
        "--output-file",
        default=None,
        help="将报告输出到指定文件",
    )

    # tui 命令
    tui_parser = subparsers.add_parser(
        "tui",
        help="启动交互式 TUI 界面",
        description="启动基于终端的交互式诊断界面",
    )
    tui_parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="要扫描的目录路径（默认为当前目录）",
    )

    # rules 命令
    rules_parser = subparsers.add_parser(
        "rules",
        help="列出所有可用的诊断规则",
        description="显示所有内置的诊断规则及其详细信息",
    )
    rules_parser.add_argument(
        "--framework",
        choices=["react", "vue", "svelte", "html", "ai-pattern", "security", "all"],
        default="all",
        help="按框架筛选规则（默认: all）",
    )
    rules_parser.add_argument(
        "--no-color",
        action="store_true",
        default=False,
        help="禁用彩色输出",
    )

    return parser


def run_scan(args: argparse.Namespace) -> int:
    """
    执行 scan 命令

    Args:
        args: 命令行参数

    Returns:
        退出码
    """
    # 加载配置
    config = Config(args.config)
    config.set("framework", args.framework)
    config.set("severity", args.severity)
    config.set("output", args.output)
    config.set("no_color", args.no_color)

    # 合并忽略规则
    ignore_rules = config.ignore_rules + (args.ignore or [])
    config.set("ignore", ignore_rules)

    # 创建分析器
    analyzer = CodeAnalyzer(config)

    # 执行分析
    try:
        result = analyzer.analyze_path(args.path)
    except Exception as e:
        print(f"分析失败: {e}", file=sys.stderr)
        return 1

    # 生成报告
    reporter = get_reporter(args.output, args.no_color)
    report = reporter.report_project(result)

    # 输出报告
    if args.output_file:
        with open(args.output_file, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"报告已保存到: {args.output_file}")
    else:
        print(report)

    return result.exit_code


def run_check(args: argparse.Namespace) -> int:
    """
    执行 check 命令

    Args:
        args: 命令行参数

    Returns:
        退出码
    """
    # 加载配置
    config = Config(args.config)
    config.set("framework", args.framework)
    config.set("severity", args.severity)
    config.set("output", args.output)
    config.set("no_color", args.no_color)

    # 合并忽略规则
    ignore_rules = config.ignore_rules + (args.ignore or [])
    config.set("ignore", ignore_rules)

    # 创建分析器
    analyzer = CodeAnalyzer(config)

    # 执行分析
    try:
        result = analyzer.analyze_file(args.file)
    except Exception as e:
        print(f"分析失败: {e}", file=sys.stderr)
        return 1

    # 生成报告
    reporter = get_reporter(args.output, args.no_color)
    report = reporter.report_file(result)

    # 输出报告
    if args.output_file:
        with open(args.output_file, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"报告已保存到: {args.output_file}")
    else:
        print(report)

    # 返回退出码
    if result.error_count > 0:
        return 2
    if result.warning_count > 0:
        return 1
    return 0


def run_tui(args: argparse.Namespace) -> int:
    """
    执行 tui 命令

    Args:
        args: 命令行参数

    Returns:
        退出码
    """
    try:
        from .tui import run_tui_app
        return run_tui_app(args.path)
    except ImportError:
        print("TUI 模式需要 curses 库支持", file=sys.stderr)
        print("在大多数 Linux/macOS 系统上已内置", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"TUI 启动失败: {e}", file=sys.stderr)
        return 1


def run_rules(args: argparse.Namespace) -> int:
    """
    执行 rules 命令

    Args:
        args: 命令行参数

    Returns:
        退出码
    """
    if args.no_color:
        Colors.disable()

    config = Config()
    analyzer = CodeAnalyzer(config)
    rules = analyzer.get_rule_list()

    # 按框架筛选
    if args.framework != "all":
        rules = [r for r in rules if r["framework"] == args.framework or r["category"] == args.framework]

    c = Colors
    print(f"\n{c.BOLD}{c.CYAN}CodeLens-AI 内置诊断规则 ({len(rules)} 条){c.RESET}\n")

    # 按框架分组
    by_framework = {}
    for rule in rules:
        fw = rule["framework"]
        if fw not in by_framework:
            by_framework[fw] = []
        by_framework[fw].append(rule)

    for fw, fw_rules in sorted(by_framework.items()):
        print(f"{c.BOLD}{c.YELLOW}[{fw.upper()}]{c.RESET} ({len(fw_rules)} 条规则)")
        print(f"{c.DIM}{'-' * 70}{c.RESET}")

        for rule in fw_rules:
            severity_color = severity_to_color(rule["severity"])
            status = f"{c.GREEN}ON{c.RESET}" if rule["enabled"] else f"{c.RED}OFF{c.RESET}"
            print(f"  {getattr(c, severity_color)}{rule['id']:12s}{c.RESET} "
                  f"{c.BOLD}{rule['name']}{c.RESET} "
                  f"{c.DIM}[{rule['severity']:7s}]{c.RESET} "
                  f"{status}")
            print(f"  {c.DIM}  {rule['description']}{c.RESET}")
            print()

    return 0


def main(argv: Optional[List[str]] = None) -> int:
    """
    CLI 主入口

    Args:
        argv: 命令行参数列表，为 None 时使用 sys.argv

    Returns:
        退出码
    """
    parser = create_parser()
    args = parser.parse_args(argv)

    # 无命令时显示帮助
    if not args.command:
        parser.print_help()
        return 0

    # 分发命令
    if args.command == "scan":
        return run_scan(args)
    elif args.command == "check":
        return run_check(args)
    elif args.command == "tui":
        return run_tui(args)
    elif args.command == "rules":
        return run_rules(args)
    else:
        parser.print_help()
        return 0
