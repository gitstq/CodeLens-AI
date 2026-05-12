"""
CodeLens-AI 文件扫描器模块
负责递归扫描目录、识别文件框架类型
"""

import os
import sys
from pathlib import Path
from typing import Generator, List, Optional, Tuple

from .utils import (
    detect_framework,
    get_file_extension,
    should_ignore,
    FRAMEWORK_EXTENSIONS,
)


class ScanResult:
    """
    扫描结果数据类
    表示一个待分析的文件
    """

    def __init__(self, filepath: str, framework: str, size: int = 0):
        """
        初始化扫描结果

        Args:
            filepath: 文件绝对路径
            framework: 检测到的框架类型
            size: 文件大小（字节）
        """
        self.filepath = filepath
        self.framework = framework
        self.size = size

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "filepath": self.filepath,
            "framework": self.framework,
            "size": self.size,
        }


class FileScanner:
    """
    文件扫描器
    递归扫描目录，识别框架类型，过滤不需要的文件
    """

    # 支持的文件扩展名（不带点号）
    SUPPORTED_EXTENSIONS = {
        "jsx", "tsx", "vue", "svelte", "html", "htm", "js", "ts",
    }

    def __init__(
        self,
        max_file_size: int = 1048576,
        exclude_dirs: Optional[List[str]] = None,
        exclude_files: Optional[List[str]] = None,
        framework_filter: Optional[str] = None,
    ):
        """
        初始化文件扫描器

        Args:
            max_file_size: 最大文件大小（字节），默认 1MB
            exclude_dirs: 额外排除的目录列表
            exclude_files: 额外排除的文件列表
            framework_filter: 框架过滤器，只扫描指定框架的文件
        """
        self.max_file_size = max_file_size
        self.exclude_dirs = set(exclude_dirs or [])
        self.exclude_files = set(exclude_files or [])
        self.framework_filter = framework_filter

    def scan(self, path: str) -> List[ScanResult]:
        """
        扫描指定路径

        Args:
            path: 文件或目录路径

        Returns:
            扫描结果列表
        """
        target = Path(path)

        if not target.exists():
            print(f"错误: 路径不存在: {path}", file=sys.stderr)
            return []

        if target.is_file():
            return self._scan_file(target)

        if target.is_dir():
            return list(self._scan_directory(target))

        return []

    def scan_generator(self, path: str) -> Generator[ScanResult, None, None]:
        """
        生成器模式扫描，节省内存

        Args:
            path: 文件或目录路径

        Yields:
            ScanResult 实例
        """
        target = Path(path)

        if not target.exists():
            print(f"错误: 路径不存在: {path}", file=sys.stderr)
            return

        if target.is_file():
            for result in self._scan_file(target):
                yield result
        elif target.is_dir():
            yield from self._scan_directory(target)

    def _scan_file(self, filepath: Path) -> List[ScanResult]:
        """
        扫描单个文件

        Args:
            filepath: 文件路径

        Returns:
            包含一个 ScanResult 的列表（或空列表）
        """
        # 检查扩展名
        ext = filepath.suffix.lstrip(".").lower()
        if ext not in self.SUPPORTED_EXTENSIONS:
            return []

        # 检查文件大小
        try:
            size = filepath.stat().st_size
        except OSError:
            return []

        if size > self.max_file_size:
            return []

        # 检查是否在忽略列表中
        if should_ignore(str(filepath)):
            return []

        # 检查额外排除
        parts = set(filepath.parts)
        if parts & self.exclude_dirs:
            return []

        if filepath.name in self.exclude_files:
            return []

        # 检测框架
        framework = detect_framework(str(filepath))

        # 应用框架过滤器
        if self.framework_filter and self.framework_filter != "auto":
            if framework != self.framework_filter and framework != "generic":
                return []

        return [ScanResult(str(filepath), framework, size)]

    def _scan_directory(self, dirpath: Path) -> Generator[ScanResult, None, None]:
        """
        递归扫描目录

        Args:
            dirpath: 目录路径

        Yields:
            ScanResult 实例
        """
        try:
            entries = sorted(dirpath.iterdir())
        except PermissionError:
            return

        for entry in entries:
            if entry.is_file():
                for result in self._scan_file(entry):
                    yield result
            elif entry.is_dir() and not entry.name.startswith("."):
                # 检查是否在排除目录中
                if entry.name in self.exclude_dirs:
                    continue
                if should_ignore(str(entry)):
                    continue
                yield from self._scan_directory(entry)

    def get_supported_extensions(self) -> List[str]:
        """获取所有支持的文件扩展名"""
        return sorted(self.SUPPORTED_EXTENSIONS)

    def get_stats(self, results: List[ScanResult]) -> dict:
        """
        获取扫描统计信息

        Args:
            results: 扫描结果列表

        Returns:
            统计信息字典
        """
        stats = {
            "total_files": len(results),
            "total_size": sum(r.size for r in results),
            "by_framework": {},
        }

        for result in results:
            fw = result.framework
            if fw not in stats["by_framework"]:
                stats["by_framework"][fw] = 0
            stats["by_framework"][fw] += 1

        return stats
