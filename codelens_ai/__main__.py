"""
CodeLens-AI 模块入口
支持 python -m codelens_ai 方式运行
"""

import sys


def main():
    """主入口函数"""
    from .cli import main as cli_main
    return cli_main()


if __name__ == "__main__":
    sys.exit(main())
