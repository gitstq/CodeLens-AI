"""
CodeLens-AI 扫描器测试模块
测试文件扫描功能
"""

import os
import sys
import unittest
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from codelens_ai.scanner import FileScanner, ScanResult
from codelens_ai.utils import detect_framework


class TestFileScanner(unittest.TestCase):
    """文件扫描器测试"""

    def setUp(self):
        """测试前准备"""
        self.scanner = FileScanner()
        self.fixtures_dir = os.path.join(os.path.dirname(__file__), "fixtures")

    def test_scan_directory(self):
        """测试扫描目录"""
        results = self.scanner.scan(self.fixtures_dir)
        self.assertIsInstance(results, list)
        self.assertGreater(len(results), 0)

    def test_scan_single_file(self):
        """测试扫描单个文件"""
        filepath = os.path.join(self.fixtures_dir, "react_sample.jsx")
        if not os.path.exists(filepath):
            self.skipTest("fixture 文件不存在")

        results = self.scanner.scan(filepath)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].framework, "react")

    def test_scan_nonexistent_path(self):
        """测试扫描不存在的路径"""
        results = self.scanner.scan("/nonexistent/path")
        self.assertEqual(len(results), 0)

    def test_framework_detection_react(self):
        """测试 React 框架检测"""
        self.assertEqual(detect_framework("Component.jsx"), "react")
        self.assertEqual(detect_framework("Component.tsx"), "react")

    def test_framework_detection_vue(self):
        """测试 Vue 框架检测"""
        self.assertEqual(detect_framework("Component.vue"), "vue")

    def test_framework_detection_svelte(self):
        """测试 Svelte 框架检测"""
        self.assertEqual(detect_framework("Component.svelte"), "svelte")

    def test_framework_detection_html(self):
        """测试 HTML 框架检测"""
        self.assertEqual(detect_framework("index.html"), "html")
        self.assertEqual(detect_framework("page.htm"), "html")

    def test_framework_detection_generic(self):
        """测试通用框架检测"""
        self.assertEqual(detect_framework("script.js"), "generic")
        self.assertEqual(detect_framework("app.ts"), "generic")

    def test_framework_detection_from_content(self):
        """测试基于内容的框架检测"""
        code = "import React from 'react';"
        self.assertEqual(detect_framework("app.js", code), "react")

        code = "<template><div>Hello</div></template><script>"
        self.assertEqual(detect_framework("app.js", code), "vue")

    def test_supported_extensions(self):
        """测试支持的扩展名"""
        extensions = self.scanner.get_supported_extensions()
        self.assertIn("jsx", extensions)
        self.assertIn("vue", extensions)
        self.assertIn("svelte", extensions)
        self.assertIn("html", extensions)

    def test_scan_stats(self):
        """测试扫描统计"""
        results = self.scanner.scan(self.fixtures_dir)
        stats = self.scanner.get_stats(results)

        self.assertIn("total_files", stats)
        self.assertIn("total_size", stats)
        self.assertIn("by_framework", stats)
        self.assertEqual(stats["total_files"], len(results))

    def test_scan_with_framework_filter(self):
        """测试框架过滤器"""
        scanner = FileScanner(framework_filter="react")
        results = scanner.scan(self.fixtures_dir)

        for result in results:
            self.assertIn(result.framework, ("react", "generic"))

    def test_scan_result_to_dict(self):
        """测试扫描结果序列化"""
        sr = ScanResult("/path/to/file.jsx", "react", 1024)
        d = sr.to_dict()

        self.assertEqual(d["filepath"], "/path/to/file.jsx")
        self.assertEqual(d["framework"], "react")
        self.assertEqual(d["size"], 1024)

    def test_scan_generator(self):
        """测试生成器模式扫描"""
        count = 0
        for result in self.scanner.scan_generator(self.fixtures_dir):
            self.assertIsInstance(result, ScanResult)
            count += 1
        self.assertGreater(count, 0)


class TestFileScannerWithTempDir(unittest.TestCase):
    """使用临时目录的扫描器测试"""

    def setUp(self):
        """创建临时目录和测试文件"""
        self.temp_dir = tempfile.mkdtemp()
        self.scanner = FileScanner()

    def tearDown(self):
        """清理临时目录"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_scan_empty_directory(self):
        """测试扫描空目录"""
        results = self.scanner.scan(self.temp_dir)
        self.assertEqual(len(results), 0)

    def test_scan_nested_directory(self):
        """测试扫描嵌套目录"""
        # 创建嵌套目录结构
        nested_dir = os.path.join(self.temp_dir, "src", "components")
        os.makedirs(nested_dir, exist_ok=True)

        # 创建测试文件
        test_file = os.path.join(nested_dir, "App.jsx")
        with open(test_file, "w") as f:
            f.write("const App = () => <div>Hello</div>;")

        results = self.scanner.scan(self.temp_dir)
        self.assertGreater(len(results), 0)

    def test_ignore_node_modules(self):
        """测试忽略 node_modules 目录"""
        # 创建 node_modules 目录
        nm_dir = os.path.join(self.temp_dir, "node_modules", "pkg")
        os.makedirs(nm_dir, exist_ok=True)

        test_file = os.path.join(nm_dir, "index.js")
        with open(test_file, "w") as f:
            f.write("module.exports = {}")

        results = self.scanner.scan(self.temp_dir)
        self.assertEqual(len(results), 0)

    def test_exclude_dirs(self):
        """测试排除目录"""
        # 创建排除目录
        exclude_dir = os.path.join(self.temp_dir, "build")
        os.makedirs(exclude_dir, exist_ok=True)

        test_file = os.path.join(exclude_dir, "bundle.js")
        with open(test_file, "w") as f:
            f.write("// bundle")

        scanner = FileScanner(exclude_dirs=["build"])
        results = scanner.scan(self.temp_dir)
        self.assertEqual(len(results), 0)


if __name__ == "__main__":
    unittest.main()
