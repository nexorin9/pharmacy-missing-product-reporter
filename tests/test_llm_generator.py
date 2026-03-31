"""
llm_generator 模块单元测试
使用 unittest.mock 模拟 API 调用
"""

import pytest
import sys
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock, AsyncMock
import asyncio

# 将项目根目录和 src 目录添加到路径
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from src.llm_generator import LLMGenerator, MissingNotice


class TestLLMGenerator:
    """LLMGenerator 测试类"""

    @pytest.fixture
    def generator(self):
        """创建生成器实例（无 API key）"""
        return LLMGenerator(api_key=None)

    @pytest.fixture
    def generator_with_key(self):
        """创建带 API key 的生成器实例"""
        return LLMGenerator(api_key="test-api-key")

    @pytest.fixture
    def sample_drug_info(self):
        """示例药品信息"""
        return {
            "药品编码": "YP001",
            "名称": "阿莫西林胶囊",
            "规格": "0.25g*12粒",
            "单位": "盒",
            "批次": "20240101",
            "账面数量": 100,
            "差异数量": 5,
            "科室": "门诊药房"
        }

    # ===== load_prompt_template 测试 =====

    def test_load_prompt_template_news(self, generator):
        """测试加载 news 风格模板"""
        template = generator.load_prompt_template("news")
        assert template is not None
        assert len(template) > 0
        assert "药品名称" in template
        assert "新闻" in template or "新闻报道" in template

    def test_load_prompt_template_social(self, generator):
        """测试加载 social 风格模板"""
        template = generator.load_prompt_template("social")
        assert template is not None
        assert len(template) > 0
        assert "朋友圈" in template

    def test_load_prompt_template_classic(self, generator):
        """测试加载 classic 风格模板"""
        template = generator.load_prompt_template("classic")
        assert template is not None
        assert len(template) > 0
        assert "寻物启事" in template

    def test_load_prompt_template_invalid_style(self, generator):
        """测试无效风格时返回默认模板"""
        template = generator.load_prompt_template("invalid_style")
        assert template is not None
        # 应该返回默认的 news 模板
        assert "新闻" in template or "药品名称" in template

    def test_load_prompt_template_from_file(self, generator):
        """测试从文件加载模板（当模板文件存在时）"""
        template = generator.load_prompt_template("news")
        # 模板应包含占位符
        assert "{drug_name}" in template or "药品名称" in template

    # ===== _build_prompt 测试 =====

    def test_build_prompt_news_style(self, generator, sample_drug_info):
        """测试构建 news 风格 prompt"""
        prompt = generator._build_prompt(sample_drug_info, "news")
        assert "阿莫西林胶囊" in prompt
        assert "YP001" in prompt
        assert "5" in prompt
        assert "门诊药房" in prompt

    def test_build_prompt_social_style(self, generator, sample_drug_info):
        """测试构建 social 风格 prompt"""
        prompt = generator._build_prompt(sample_drug_info, "social")
        assert "阿莫西林胶囊" in prompt
        assert "门诊药房" in prompt

    def test_build_prompt_classic_style(self, generator, sample_drug_info):
        """测试构建 classic 风格 prompt"""
        prompt = generator._build_prompt(sample_drug_info, "classic")
        assert "阿莫西林胶囊" in prompt
        assert "YP001" in prompt

    def test_build_prompt_missing_fields(self, generator):
        """测试构建 prompt 时缺少字段"""
        drug_info = {"药品编码": "YP001"}
        prompt = generator._build_prompt(drug_info, "news")
        assert "YP001" in prompt
        # 缺失字段应使用默认值
        assert "未知科室" in prompt or "缺失" in prompt or prompt.count("{") == 0

    # ===== generate_template_notice 测试 =====

    def test_generate_template_notice_news(self, generator, sample_drug_info):
        """测试生成 news 风格模板启事"""
        notice = generator.generate_template_notice(sample_drug_info, "news")
        assert notice is not None
        assert len(notice) > 0
        assert "阿莫西林胶囊" in notice
        assert "5" in notice or "盒" in notice

    def test_generate_template_notice_social(self, generator, sample_drug_info):
        """测试生成 social 风格模板启事"""
        notice = generator.generate_template_notice(sample_drug_info, "social")
        assert notice is not None
        assert "阿莫西林胶囊" in notice
        # social 风格可能包含 emoji
        assert len(notice) < 300  # 较短

    def test_generate_template_notice_classic(self, generator, sample_drug_info):
        """测试生成 classic 风格模板启事"""
        notice = generator.generate_template_notice(sample_drug_info, "classic")
        assert notice is not None
        assert "阿莫西林胶囊" in notice
        assert "寻物启事" in notice

    def test_generate_template_notice_invalid_style(self, generator, sample_drug_info):
        """测试无效风格时使用默认模板"""
        notice = generator.generate_template_notice(sample_drug_info, "invalid")
        # 应返回 news 风格
        assert "阿莫西林胶囊" in notice

    # ===== generate_missing_notice 测试 =====

    def test_generate_missing_notice_without_api_key(self, generator, sample_drug_info):
        """测试无 API key 时使用模板生成"""
        notice = generator.generate_missing_notice(sample_drug_info, "news")
        assert isinstance(notice, MissingNotice)
        assert notice.drug_code == "YP001"
        assert notice.drug_name == "阿莫西林胶囊"
        assert notice.missing_quantity == 5
        assert notice.unit == "盒"
        assert notice.department == "门诊药房"
        assert notice.style == "news"
        assert notice.is_fallback is True  # 无 API key 应该使用降级
        assert len(notice.notice_text) > 0

    def test_generate_missing_notice_with_api_key_mock(self, generator_with_key, sample_drug_info):
        """测试有 API key 时调用 LLM（mock）"""
        mock_response = Mock()
        mock_response.content = [Mock(text="这是一段测试生成的寻药启事内容")]

        with patch.object(generator_with_key, '_call_llm', return_value=mock_response.content[0].text):
            notice = generator_with_key.generate_missing_notice(sample_drug_info, "news")
            assert isinstance(notice, MissingNotice)
            assert notice.is_fallback is False
            assert notice.notice_text == "这是一段测试生成的寻药启事内容"

    def test_generate_missing_notice_api_failure_fallback(self, generator_with_key, sample_drug_info):
        """测试 API 调用失败时自动降级"""
        with patch.object(generator_with_key, '_call_llm', side_effect=Exception("API Error")):
            notice = generator_with_key.generate_missing_notice(sample_drug_info, "news")
            assert isinstance(notice, MissingNotice)
            assert notice.is_fallback is True
            assert len(notice.notice_text) > 0

    def test_generate_missing_notice_all_styles(self, generator, sample_drug_info):
        """测试三种风格都正常工作"""
        for style in ["news", "social", "classic"]:
            notice = generator.generate_missing_notice(sample_drug_info, style)
            assert isinstance(notice, MissingNotice)
            assert notice.style == style
            assert notice.is_fallback is True
            assert len(notice.notice_text) > 0

    # ===== fallback_generate 测试 =====

    def test_fallback_generate(self, generator, sample_drug_info):
        """测试降级生成方法"""
        notice = generator.fallback_generate(sample_drug_info, "news")
        assert isinstance(notice, MissingNotice)
        assert notice.drug_code == "YP001"
        assert notice.drug_name == "阿莫西林胶囊"
        assert notice.is_fallback is True
        assert len(notice.notice_text) > 0

    def test_fallback_generate_all_styles(self, generator, sample_drug_info):
        """测试降级生成支持所有风格"""
        for style in ["news", "social", "classic"]:
            notice = generator.fallback_generate(sample_drug_info, style)
            assert notice.style == style
            assert notice.is_fallback is True

    # ===== generate_batch_notices 测试 =====

    def test_generate_batch_notices_serial(self, generator, sample_drug_info):
        """测试串行批量生成"""
        drugs = [sample_drug_info, sample_drug_info.copy()]
        drugs[1]["药品编码"] = "YP002"
        drugs[1]["名称"] = "布洛芬"

        notices = generator.generate_batch_notices(drugs, "news", concurrency=1)
        assert len(notices) == 2
        assert all(isinstance(n, MissingNotice) for n in notices)
        assert all(n.is_fallback for n in notices)

    def test_generate_batch_notices_empty_list(self, generator):
        """测试空列表批量生成"""
        notices = generator.generate_batch_notices([], "news")
        assert len(notices) == 0

    # ===== async_generate_notice 测试 =====

    def test_async_generate_notice_without_api_key(self, generator, sample_drug_info):
        """测试异步生成无 API key"""
        notice = asyncio.run(generator.async_generate_notice(sample_drug_info, "news"))
        assert isinstance(notice, MissingNotice)
        assert notice.is_fallback is True
        assert len(notice.notice_text) > 0

    def test_async_generate_notice_with_api_key_mock(self, generator_with_key, sample_drug_info):
        """测试异步生成有 API key（mock）"""
        async def mock_async_call(prompt):
            return "异步生成的寻药启事内容"

        with patch.object(generator_with_key, '_call_llm_async', side_effect=mock_async_call):
            notice = asyncio.run(generator_with_key.async_generate_notice(sample_drug_info, "news"))
            assert isinstance(notice, MissingNotice)
            assert notice.is_fallback is False

    def test_async_generate_notice_api_failure(self, generator_with_key, sample_drug_info):
        """测试异步生成 API 失败时降级"""
        with patch.object(generator_with_key, '_call_llm_async', side_effect=Exception("API Error")):
            notice = asyncio.run(generator_with_key.async_generate_notice(sample_drug_info, "news"))
            assert isinstance(notice, MissingNotice)
            assert notice.is_fallback is True

    # ===== async_generate_batch 测试 =====

    def test_async_generate_batch(self, generator, sample_drug_info):
        """测试异步批量生成"""
        drugs = [
            sample_drug_info,
            {**sample_drug_info, "药品编码": "YP002", "名称": "布洛芬"},
            {**sample_drug_info, "药品编码": "YP003", "名称": "维生素C"}
        ]

        notices = asyncio.run(generator.async_generate_batch(drugs, "news", concurrency=2))
        assert len(notices) == 3
        assert all(isinstance(n, MissingNotice) for n in notices)

    def test_async_generate_batch_empty(self, generator):
        """测试异步批量生成空列表"""
        notices = asyncio.run(generator.async_generate_batch([], "news"))
        assert len(notices) == 0

    def test_async_generate_batch_with_exception(self, generator_with_key, sample_drug_info):
        """测试异步批量生成中某个失败的处理"""
        drugs = [sample_drug_info, sample_drug_info.copy()]
        drugs[1]["药品编码"] = "YP002"

        async def mock_with_error(prompt):
            if "YP002" in prompt:
                raise Exception("API Error for YP002")
            return "Generated content"

        with patch.object(generator_with_key, '_call_llm_async', side_effect=mock_with_error):
            notices = asyncio.run(generator_with_key.async_generate_batch(drugs, "news", concurrency=1))
            assert len(notices) == 2
            # 第二个应该降级生成
            assert notices[1].is_fallback is True

    # ===== MissingNotice 数据类测试 =====

    def test_missing_notice_dataclass(self):
        """测试 MissingNotice 数据类"""
        notice = MissingNotice(
            drug_code="YP001",
            drug_name="测试药品",
            missing_quantity=10.0,
            unit="盒",
            department="门诊药房",
            notice_text="测试内容",
            style="news",
            is_fallback=False
        )
        assert notice.drug_code == "YP001"
        assert notice.drug_name == "测试药品"
        assert notice.missing_quantity == 10.0
        assert notice.is_fallback is False

    def test_missing_notice_default_fallback(self):
        """测试 MissingNotice 默认 is_fallback 值"""
        notice = MissingNotice(
            drug_code="YP001",
            drug_name="测试药品",
            missing_quantity=10.0,
            unit="盒",
            department="门诊药房",
            notice_text="测试内容",
            style="news"
        )
        assert notice.is_fallback is False

    # ===== _get_client 测试 =====

    def test_get_client_without_api_key(self, generator):
        """测试无 API key 时获取客户端"""
        # 应该不抛出异常，只是返回 None
        # 注意：这个测试依赖于环境没有配置 API key
        assert generator.api_key is None

    def test_get_client_import_error(self):
        """测试 Anthropic 包未安装时的处理"""
        with patch('builtins.__import__', side_effect=ImportError("No module named 'anthropic'")):
            gen = LLMGenerator(api_key="fake-key")
            with pytest.raises(ImportError) as exc_info:
                gen._get_client()
            assert "anthropic" in str(exc_info.value).lower()

    # ===== 并发控制测试 =====

    def test_async_generate_batch_concurrency_limit(self, generator, sample_drug_info):
        """测试异步批量生成的并发数限制"""
        drugs = [
            {**sample_drug_info, "药品编码": f"YP{i:03d}", "名称": f"药品{i}"}
            for i in range(10)
        ]

        # 使用较小的并发数
        notices = asyncio.run(generator.async_generate_batch(drugs, "news", concurrency=3))
        assert len(notices) == 10
        # 所有都应该成功（降级生成）
        assert all(n.is_fallback for n in notices)

    # ===== 缓存相关测试 =====

    def test_generate_missing_notice_cache_miss(self, generator, sample_drug_info):
        """测试缓存未命中时正常生成"""
        # 由于没有真实 API key，每次都会降级生成
        notice1 = generator.generate_missing_notice(sample_drug_info, "news", use_cache=False)
        notice2 = generator.generate_missing_notice(sample_drug_info, "news", use_cache=False)

        # 两次生成内容可能相同（模板生成）
        assert notice1.drug_code == notice2.drug_code
        assert notice1.notice_text == notice2.notice_text


class TestLLMGeneratorIntegration:
    """LLMGenerator 集成测试（与 cache 模块）"""

    @pytest.fixture
    def generator_with_cache(self, tmp_path):
        """创建带缓存目录的生成器"""
        cache_dir = tmp_path / ".cache"
        return LLMGenerator(api_key=None), cache_dir

    def test_notice_content_completeness(self):
        """测试生成的启事内容完整性"""
        generator = LLMGenerator(api_key=None)
        drug_info = {
            "药品编码": "YP001",
            "名称": "阿莫西林胶囊",
            "规格": "0.25g*12粒",
            "单位": "盒",
            "账面数量": 100,
            "差异数量": 5,
            "科室": "门诊药房"
        }

        for style in ["news", "social", "classic"]:
            notice = generator.generate_missing_notice(drug_info, style)
            # 验证所有字段都被正确填充
            assert notice.drug_code == "YP001"
            assert notice.drug_name == "阿莫西林胶囊"
            assert notice.missing_quantity == 5
            assert notice.unit == "盒"
            assert notice.department == "门诊药房"
            assert notice.style == style
            assert len(notice.notice_text) > 0
            # 验证内容包含关键信息
            assert "阿莫西林" in notice.notice_text or "5" in notice.notice_text or "盒" in notice.notice_text


class TestPromptTemplates:
    """Prompt 模板测试"""

    def test_news_template_structure(self):
        """测试 news 模板结构"""
        gen = LLMGenerator()
        template = gen._get_default_template("news")
        # 应该包含必要的槽位
        assert "{drug_name}" in template
        assert "{drug_code}" in template
        assert "{missing_quantity}" in template
        assert "{unit}" in template
        assert "{department}" in template

    def test_social_template_structure(self):
        """测试 social 模板结构"""
        gen = LLMGenerator()
        template = gen._get_default_template("social")
        assert "{drug_name}" in template
        assert "{missing_quantity}" in template

    def test_classic_template_structure(self):
        """测试 classic 模板结构"""
        gen = LLMGenerator()
        template = gen._get_default_template("classic")
        assert "{drug_name}" in template
        assert "{department}" in template

    def test_all_templates_exist(self):
        """测试所有风格模板都存在"""
        gen = LLMGenerator()
        for style in ["news", "social", "classic"]:
            template = gen._get_default_template(style)
            assert template is not None
            assert len(template) > 0
