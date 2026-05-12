"""
CodeLens-AI 自定义异常模块
定义项目中使用的所有自定义异常类
"""


class CodeLensError(Exception):
    """CodeLens-AI 基础异常类"""
    def __init__(self, message: str = ""):
        self.message = message
        super().__init__(self.message)


class ConfigError(CodeLensError):
    """配置文件相关异常"""
    pass


class RuleError(CodeLensError):
    """规则加载或执行异常"""
    pass


class ScanError(CodeLensError):
    """文件扫描异常"""
    pass


class AnalysisError(CodeLensError):
    """代码分析异常"""
    pass


class ReportError(CodeLensError):
    """报告生成异常"""
    pass


class FrameworkNotSupportedError(CodeLensError):
    """不支持的框架类型"""
    pass


class FileNotFoundError_(CodeLensError):
    """文件未找到异常（避免与内置 FileNotFoundError 冲突）"""
    pass
