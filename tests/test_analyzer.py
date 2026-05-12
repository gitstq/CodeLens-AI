"""
CodeLens-AI 分析器测试模块
测试代码分析引擎的核心功能
"""

import os
import sys
import unittest

# 将项目根目录添加到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from codelens_ai.analyzer import CodeAnalyzer, AnalysisResult, ProjectAnalysisResult
from codelens_ai.config import Config
from codelens_ai.utils import read_file


class TestCodeAnalyzer(unittest.TestCase):
    """代码分析器测试类"""

    def setUp(self):
        """测试前准备"""
        self.config = Config()
        self.analyzer = CodeAnalyzer(self.config)
        self.fixtures_dir = os.path.join(os.path.dirname(__file__), "fixtures")

    def test_analyze_react_file(self):
        """测试分析 React 文件"""
        filepath = os.path.join(self.fixtures_dir, "react_sample.jsx")
        if not os.path.exists(filepath):
            self.skipTest("fixture 文件不存在")

        result = self.analyzer.analyze_file(filepath)

        self.assertIsInstance(result, AnalysisResult)
        self.assertEqual(result.framework, "react")
        self.assertGreater(result.total_lines, 0)

    def test_analyze_vue_file(self):
        """测试分析 Vue 文件"""
        filepath = os.path.join(self.fixtures_dir, "vue_sample.vue")
        if not os.path.exists(filepath):
            self.skipTest("fixture 文件不存在")

        result = self.analyzer.analyze_file(filepath)

        self.assertIsInstance(result, AnalysisResult)
        self.assertEqual(result.framework, "vue")

    def test_analyze_svelte_file(self):
        """测试分析 Svelte 文件"""
        filepath = os.path.join(self.fixtures_dir, "svelte_sample.svelte")
        if not os.path.exists(filepath):
            self.skipTest("fixture 文件不存在")

        result = self.analyzer.analyze_file(filepath)

        self.assertIsInstance(result, AnalysisResult)
        self.assertEqual(result.framework, "svelte")

    def test_analyze_html_file(self):
        """测试分析 HTML 文件"""
        filepath = os.path.join(self.fixtures_dir, "html_sample.html")
        if not os.path.exists(filepath):
            self.skipTest("fixture 文件不存在")

        result = self.analyzer.analyze_file(filepath)

        self.assertIsInstance(result, AnalysisResult)
        self.assertEqual(result.framework, "html")

    def test_analyze_code_string(self):
        """测试分析代码字符串"""
        code = """
        function Hello() {
            return <div>Hello</div>
        }
        """
        result = self.analyzer.analyze_code(code, "test.jsx")

        self.assertIsInstance(result, AnalysisResult)
        self.assertGreater(result.total_lines, 0)

    def test_analyze_nonexistent_file(self):
        """测试分析不存在的文件"""
        with self.assertRaises(Exception):
            self.analyzer.analyze_file("/nonexistent/file.jsx")

    def test_analyze_directory(self):
        """测试分析目录"""
        result = self.analyzer.analyze_path(self.fixtures_dir)

        self.assertIsInstance(result, ProjectAnalysisResult)
        self.assertGreater(result.total_files, 0)

    def test_rule_count(self):
        """测试规则数量"""
        count = self.analyzer.get_rule_count()
        self.assertGreaterEqual(count, 50)

    def test_get_rule_list(self):
        """测试获取规则列表"""
        rules = self.analyzer.get_rule_list()
        self.assertIsInstance(rules, list)
        self.assertGreater(len(rules), 0)

        # 检查规则结构
        for rule in rules:
            self.assertIn("id", rule)
            self.assertIn("name", rule)
            self.assertIn("severity", rule)
            self.assertIn("category", rule)
            self.assertIn("framework", rule)

    def test_analysis_result_to_dict(self):
        """测试分析结果序列化"""
        code = "const x = 1;"
        result = self.analyzer.analyze_code(code, "test.js")

        d = result.to_dict()
        self.assertIn("filepath", d)
        self.assertIn("framework", d)
        self.assertIn("diagnostics", d)
        self.assertIn("summary", d)

    def test_project_result_exit_code(self):
        """测试项目分析结果退出码"""
        result = ProjectAnalysisResult()
        self.assertEqual(result.exit_code, 0)

        result.total_errors = 1
        self.assertEqual(result.exit_code, 2)

        result.total_errors = 0
        result.total_warnings = 1
        self.assertEqual(result.exit_code, 1)


if __name__ == "__main__":
    unittest.main()
