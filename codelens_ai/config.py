"""
CodeLens-AI 配置管理模块
支持 YAML 配置文件加载和默认配置管理
"""

import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from .exceptions import ConfigError


# ==================== 默认配置 ====================

DEFAULT_CONFIG = {
    "version": "1.0",
    "framework": "auto",
    "severity": "hint",
    "output": "terminal",
    "no_color": False,
    "ignore": [],
    "rules": {
        "enabled": [],       # 额外启用的规则
        "disabled": [],      # 禁用的规则
    },
    "severity_overrides": {},  # 规则严重级别覆盖 {rule_id: severity}
    "scan": {
        "max_file_size": 1048576,  # 最大文件大小 1MB
        "max_line_length": 500,    # 最大行长度
        "exclude_dirs": [],        # 额外排除的目录
        "exclude_files": [],       # 额外排除的文件
    },
}


# ==================== YAML 简易解析器 ====================

class SimpleYAMLParser:
    """
    简易 YAML 解析器（不依赖 PyYAML）
    支持常见的 YAML 子集：键值对、列表、嵌套结构
    """

    @staticmethod
    def parse(content: str) -> dict:
        """
        解析 YAML 内容

        Args:
            content: YAML 格式的字符串

        Returns:
            解析后的字典
        """
        result = {}
        current_dict = result
        stack = []  # 用于跟踪嵌套层级
        current_key = None
        list_mode = False
        current_list = None

        lines = content.splitlines()
        i = 0

        while i < len(lines):
            line = lines[i]
            stripped = line.strip()

            # 跳过空行和注释
            if not stripped or stripped.startswith("#"):
                i += 1
                continue

            # 计算缩进级别
            indent = len(line) - len(line.lstrip())

            # 处理列表项
            if stripped.startswith("- "):
                item_value = stripped[2:].strip()
                # 去除引号
                item_value = SimpleYAMLParser._strip_quotes(item_value)

                if current_list is not None:
                    current_list.append(item_value)
                elif current_key and current_dict is not None:
                    if current_key in current_dict and isinstance(current_dict[current_key], list):
                        current_dict[current_key].append(item_value)
                    else:
                        current_dict[current_key] = [item_value]
                        current_list = current_dict[current_key]

                i += 1
                continue

            # 重置列表模式
            list_mode = False
            current_list = None

            # 处理键值对
            if ":" in stripped:
                # 分割键和值
                colon_pos = stripped.index(":")
                key = stripped[:colon_pos].strip()
                value = stripped[colon_pos + 1:].strip()

                # 去除键的引号
                key = SimpleYAMLParser._strip_quotes(key)

                # 处理嵌套结构（通过缩进判断）
                # 简化处理：如果值为空，下一行可能是嵌套内容
                if value == "" or value.startswith("#"):
                    # 检查下一行是否是缩进的子内容
                    if i + 1 < len(lines):
                        next_line = lines[i + 1]
                        next_indent = len(next_line) - len(next_line.lstrip())
                        if next_indent > indent:
                            # 创建嵌套字典
                            new_dict = {}
                            current_dict[key] = new_dict
                            stack.append((current_dict, indent, current_key))
                            current_dict = new_dict
                            current_key = key
                            i += 1
                            continue

                    current_dict[key] = None
                    current_key = key
                else:
                    # 解析值
                    parsed_value = SimpleYAMLParser._parse_value(value)
                    current_dict[key] = parsed_value
                    current_key = key

            i += 1

        return result

    @staticmethod
    def _strip_quotes(s: str) -> str:
        """去除字符串两端的引号"""
        if len(s) >= 2:
            if (s[0] == '"' and s[-1] == '"') or (s[0] == "'" and s[-1] == "'"):
                return s[1:-1]
        return s

    @staticmethod
    def _parse_value(value: str) -> Any:
        """解析 YAML 值"""
        value = value.strip()

        # 去除行尾注释
        if " #" in value:
            value = value[: value.index(" #")].strip()

        # 去除引号
        if len(value) >= 2:
            if (value[0] == '"' and value[-1] == '"') or \
               (value[0] == "'" and value[-1] == "'"):
                return value[1:-1]

        # 布尔值
        if value.lower() in ("true", "yes", "on"):
            return True
        if value.lower() in ("false", "no", "off"):
            return False

        # None
        if value.lower() in ("null", "none", "~"):
            return None

        # 数字
        try:
            if "." in value:
                return float(value)
            return int(value)
        except ValueError:
            pass

        return value


# ==================== 配置管理器 ====================

class Config:
    """
    配置管理器
    负责加载、合并和访问配置
    """

    def __init__(self, config_path: Optional[str] = None):
        """
        初始化配置管理器

        Args:
            config_path: 配置文件路径，为 None 时使用默认配置
        """
        # 深拷贝默认配置
        self._config = self._deep_copy(DEFAULT_CONFIG)
        self._config_path = config_path

        if config_path:
            self._load_config(config_path)

    def _load_config(self, config_path: str) -> None:
        """
        从文件加载配置

        Args:
            config_path: 配置文件路径
        """
        path = Path(config_path)
        if not path.exists():
            raise ConfigError(f"配置文件不存在: {config_path}")

        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            raise ConfigError(f"无法读取配置文件: {config_path}")

        # 尝试解析 YAML
        try:
            user_config = SimpleYAMLParser.parse(content)
        except Exception as e:
            raise ConfigError(f"配置文件解析失败: {e}")

        # 合并配置
        self._merge_config(self._config, user_config)

    def _merge_config(self, base: dict, override: dict) -> dict:
        """
        递归合并配置字典

        Args:
            base: 基础配置
            override: 覆盖配置

        Returns:
            合并后的配置
        """
        for key, value in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._merge_config(base[key], value)
            else:
                base[key] = value
        return base

    @staticmethod
    def _deep_copy(obj: Any) -> Any:
        """简易深拷贝（不依赖 copy 模块的 deepcopy，处理基本类型即可）"""
        if isinstance(obj, dict):
            return {k: Config._deep_copy(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [Config._deep_copy(item) for item in obj]
        return obj

    # ==================== 属性访问 ====================

    @property
    def framework(self) -> str:
        """获取框架类型"""
        return self._config.get("framework", "auto")

    @property
    def severity(self) -> str:
        """获取最低报告严重级别"""
        return self._config.get("severity", "hint")

    @property
    def output(self) -> str:
        """获取输出格式"""
        return self._config.get("output", "terminal")

    @property
    def no_color(self) -> bool:
        """是否禁用颜色"""
        return self._config.get("no_color", False)

    @property
    def ignore_rules(self) -> List[str]:
        """获取忽略的规则列表"""
        return self._config.get("ignore", [])

    @property
    def enabled_rules(self) -> List[str]:
        """获取额外启用的规则列表"""
        return self._config.get("rules", {}).get("enabled", [])

    @property
    def disabled_rules(self) -> List[str]:
        """获取禁用的规则列表"""
        return self._config.get("rules", {}).get("disabled", [])

    @property
    def severity_overrides(self) -> Dict[str, str]:
        """获取严重级别覆盖"""
        return self._config.get("severity_overrides", {})

    @property
    def max_file_size(self) -> int:
        """获取最大文件大小"""
        return self._config.get("scan", {}).get("max_file_size", 1048576)

    @property
    def max_line_length(self) -> int:
        """获取最大行长度"""
        return self._config.get("scan", {}).get("max_line_length", 500)

    @property
    def exclude_dirs(self) -> List[str]:
        """获取额外排除的目录"""
        return self._config.get("scan", {}).get("exclude_dirs", [])

    @property
    def exclude_files(self) -> List[str]:
        """获取额外排除的文件"""
        return self._config.get("scan", {}).get("exclude_files", [])

    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置值（支持点号分隔的嵌套键）

        Args:
            key: 配置键，如 "scan.max_file_size"
            default: 默认值

        Returns:
            配置值
        """
        keys = key.split(".")
        value = self._config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value

    def set(self, key: str, value: Any) -> None:
        """
        设置配置值（支持点号分隔的嵌套键）

        Args:
            key: 配置键
            value: 配置值
        """
        keys = key.split(".")
        config = self._config
        for k in keys[:-1]:
            if k not in config or not isinstance(config[k], dict):
                config[k] = {}
            config = config[k]
        config[keys[-1]] = value

    def is_rule_enabled(self, rule_id: str) -> bool:
        """
        检查规则是否启用

        Args:
            rule_id: 规则ID

        Returns:
            True 如果规则启用
        """
        # 如果在禁用列表中，则不启用
        if rule_id in self.disabled_rules:
            return False
        # 如果在忽略列表中，则不启用
        if rule_id in self.ignore_rules:
            return False
        # 如果在启用列表中，则启用
        if self.enabled_rules:
            return rule_id in self.enabled_rules
        # 默认启用
        return True

    def get_rule_severity(self, rule_id: str, default_severity: str) -> str:
        """
        获取规则的严重级别（考虑覆盖配置）

        Args:
            rule_id: 规则ID
            default_severity: 默认严重级别

        Returns:
            实际使用的严重级别
        """
        return self.severity_overrides.get(rule_id, default_severity)

    @classmethod
    def find_config_file(cls, start_path: str = ".") -> Optional[str]:
        """
        从指定路径向上查找配置文件

        Args:
            start_path: 起始路径

        Returns:
            配置文件路径，未找到返回 None
        """
        config_names = [".codelens.yaml", ".codelens.yml", "codelens.yaml", "codelens.yml"]
        path = Path(start_path).resolve()

        # 在当前目录查找
        for name in config_names:
            config_file = path / name
            if config_file.exists():
                return str(config_file)

        # 向上查找
        for parent in path.parents:
            for name in config_names:
                config_file = parent / name
                if config_file.exists():
                    return str(config_file)
            # 到达根目录或 git 根目录时停止
            if parent == parent.parent:
                break
            if (parent / ".git").exists():
                break

        return None
