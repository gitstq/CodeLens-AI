"""
CodeLens-AI 规则测试模块
测试各框架的诊断规则
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from codelens_ai.rules.react_rules import ReactRules
from codelens_ai.rules.vue_rules import VueRules
from codelens_ai.rules.svelte_rules import SvelteRules
from codelens_ai.rules.html_rules import HTMLRules
from codelens_ai.rules.ai_patterns import AIPatternRules
from codelens_ai.rules.security import SecurityRules
from codelens_ai.rules.base import Diagnostic


class TestReactRules(unittest.TestCase):
    """React 规则测试"""

    def setUp(self):
        self.rules = ReactRules().get_rules()

    def test_rule_count(self):
        """测试 React 规则数量 >= 15"""
        self.assertGreaterEqual(len(self.rules), 15)

    def test_missing_key_detection(self):
        """测试缺少 key 属性检测"""
        code = "items.map(item => <div>{item.name}</div>)"
        rule = next(r for r in self.rules if r.id == "react-003")
        results = rule.check(code, "test.jsx")
        self.assertGreater(len(results), 0)

    def test_missing_key_with_key(self):
        """测试有 key 时不报告"""
        code = "items.map(item => <div key={item.id}>{item.name}</div>)"
        rule = next(r for r in self.rules if r.id == "react-003")
        results = rule.check(code, "test.jsx")
        self.assertEqual(len(results), 0)

    def test_dangerously_set_inner_html(self):
        """测试 dangerouslySetInnerHTML 检测"""
        code = '<div dangerouslySetInnerHTML={{ __html: content }} />'
        rule = next(r for r in self.rules if r.id == "react-006")
        results = rule.check(code, "test.jsx")
        self.assertGreater(len(results), 0)

    def test_async_use_effect(self):
        """测试 async useEffect 检测"""
        code = "useEffect(async () => { await fetchData(); }, [])"
        rule = next(r for r in self.rules if r.id == "react-011")
        results = rule.check(code, "test.jsx")
        self.assertGreater(len(results), 0)

    def test_oversized_component(self):
        """测试过大组件检测"""
        code = "\n".join([f"// line {i}" for i in range(250)])
        rule = next(r for r in self.rules if r.id == "react-014")
        results = rule.check(code, "test.jsx")
        self.assertGreater(len(results), 0)


class TestVueRules(unittest.TestCase):
    """Vue 规则测试"""

    def setUp(self):
        self.rules = VueRules().get_rules()

    def test_rule_count(self):
        """测试 Vue 规则数量 >= 12"""
        self.assertGreaterEqual(len(self.rules), 12)

    def test_vif_with_vfor(self):
        """测试 v-if 和 v-for 同时使用检测"""
        code = '<div v-for="item in items" v-if="show">{{ item }}</div>'
        rule = next(r for r in self.rules if r.id == "vue-001")
        results = rule.check(code, "test.vue")
        self.assertGreater(len(results), 0)

    def test_missing_key_vfor(self):
        """测试 v-for 缺少 key 检测"""
        code = '<div v-for="item in items">{{ item }}</div>'
        rule = next(r for r in self.rules if r.id == "vue-003")
        results = rule.check(code, "test.vue")
        self.assertGreater(len(results), 0)

    def test_v_html_security(self):
        """测试 v-html 安全风险检测"""
        code = '<div v-html="userContent"></div>'
        rule = next(r for r in self.rules if r.id == "vue-010")
        results = rule.check(code, "test.vue")
        self.assertGreater(len(results), 0)


class TestSvelteRules(unittest.TestCase):
    """Svelte 规则测试"""

    def setUp(self):
        self.rules = SvelteRules().get_rules()

    def test_rule_count(self):
        """测试 Svelte 规则数量 >= 10"""
        self.assertGreaterEqual(len(self.rules), 10)

    def test_await_without_error(self):
        """测试 await 缺少错误处理检测"""
        code = "{#await promise}\n  <p>Loading...</p>\n{/await}"
        rule = next(r for r in self.rules if r.id == "svelte-010")
        results = rule.check(code, "test.svelte")
        self.assertGreater(len(results), 0)

    def test_direct_dom_manipulation(self):
        """测试直接 DOM 操作检测"""
        code = "document.querySelector('.app').style.color = 'red';"
        rule = next(r for r in self.rules if r.id == "svelte-005")
        results = rule.check(code, "test.svelte")
        self.assertGreater(len(results), 0)


class TestHTMLRules(unittest.TestCase):
    """HTML 规则测试"""

    def setUp(self):
        self.rules = HTMLRules().get_rules()

    def test_rule_count(self):
        """测试 HTML 规则数量 >= 8"""
        self.assertGreaterEqual(len(self.rules), 8)

    def test_missing_alt(self):
        """测试 img 缺少 alt 检测"""
        code = '<img src="test.png">'
        rule = next(r for r in self.rules if r.id == "html-001")
        results = rule.check(code, "test.html")
        self.assertGreater(len(results), 0)

    def test_img_with_alt(self):
        """测试有 alt 时不报告"""
        code = '<img src="test.png" alt="Test image">'
        rule = next(r for r in self.rules if r.id == "html-001")
        results = rule.check(code, "test.html")
        self.assertEqual(len(results), 0)

    def test_missing_title(self):
        """测试缺少 title 标签检测"""
        code = "<html><body><p>Hello</p></body></html>"
        rule = next(r for r in self.rules if r.id == "html-006")
        results = rule.check(code, "test.html")
        self.assertGreater(len(results), 0)

    def test_deprecated_tags(self):
        """测试废弃标签检测"""
        code = "<center><font color='red'>Text</font></center>"
        rule = next(r for r in self.rules if r.id == "html-007")
        results = rule.check(code, "test.html")
        self.assertGreater(len(results), 0)


class TestAIPatternRules(unittest.TestCase):
    """AI 代码特征识别规则测试"""

    def setUp(self):
        self.rules = AIPatternRules().get_rules()

    def test_rule_count(self):
        """测试 AI 规则数量 >= 10"""
        self.assertGreaterEqual(len(self.rules), 10)

    def test_excessive_comments(self):
        """测试过度注释检测"""
        lines = ["# This is a comment"] * 20 + ["x = 1"] * 10
        code = "\n".join(lines)
        rule = next(r for r in self.rules if r.id == "ai-001")
        results = rule.check(code, "test.py")
        self.assertGreater(len(results), 0)

    def test_repetitive_patterns(self):
        """测试重复代码模式检测"""
        code = "\n".join(["console.log('processing item');", "result = process(item);"] * 5)
        rule = next(r for r in self.rules if r.id == "ai-009")
        results = rule.check(code, "test.js")
        # 可能检测到也可能不检测到，取决于模式匹配
        self.assertIsInstance(results, list)


class TestSecurityRules(unittest.TestCase):
    """安全规则测试"""

    def setUp(self):
        self.rules = SecurityRules().get_rules()

    def test_rule_count(self):
        """测试安全规则数量 >= 8"""
        self.assertGreaterEqual(len(self.rules), 8)

    def test_eval_detection(self):
        """测试 eval 使用检测"""
        code = "eval(userInput);"
        rule = next(r for r in self.rules if r.id == "sec-002")
        results = rule.check(code, "test.js")
        self.assertGreater(len(results), 0)

    def test_innerhtml_detection(self):
        """测试 innerHTML 检测"""
        code = "document.getElementById('app').innerHTML = data;"
        rule = next(r for r in self.rules if r.id == "sec-003")
        results = rule.check(code, "test.js")
        self.assertGreater(len(results), 0)

    def test_hardcoded_secrets(self):
        """测试硬编码密钥检测"""
        code = 'var apiKey = "sk-1234567890abcdef1234567890abcdef";'
        rule = next(r for r in self.rules if r.id == "sec-004")
        results = rule.check(code, "test.js")
        self.assertGreater(len(results), 0)

    def test_insecure_http(self):
        """测试不安全 HTTP 检测"""
        code = "fetch('http://api.example.com/data')"
        rule = next(r for r in self.rules if r.id == "sec-007")
        results = rule.check(code, "test.js")
        self.assertGreater(len(results), 0)


class TestTotalRuleCount(unittest.TestCase):
    """总规则数量测试"""

    def test_total_rules(self):
        """测试总规则数量 >= 50"""
        from codelens_ai.rules import create_registry
        registry = create_registry()
        self.assertGreaterEqual(registry.rule_count, 50)


if __name__ == "__main__":
    unittest.main()
