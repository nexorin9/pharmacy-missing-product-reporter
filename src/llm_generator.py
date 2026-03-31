"""
LLM寻药启事生成器
调用 LLM API 生成拟人化寻药启事
"""

import os
import json
import asyncio
from pathlib import Path
from typing import Optional, List, Dict
from dataclasses import dataclass


@dataclass
class MissingNotice:
    """寻药启事数据类"""
    drug_code: str
    drug_name: str
    missing_quantity: float
    unit: str
    department: str
    notice_text: str
    style: str
    is_fallback: bool = False


class LLMGenerator:
    """LLM寻药启事生成器"""

    def __init__(self, api_key: Optional[str] = None, model: str = "claude-sonnet-4-20250514"):
        """
        初始化生成器

        Args:
            api_key: Anthropic API 密钥，默认为环境变量 ANTHROPIC_API_KEY
            model: 使用的模型名称
        """
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        self.model = model
        self._client = None

    def _get_client(self):
        """获取 Anthropic 客户端（延迟初始化）"""
        if self._client is None:
            try:
                from anthropic import Anthropic
                self._client = Anthropic(api_key=self.api_key)
            except ImportError:
                raise ImportError("请安装 anthropic 包: pip install anthropic")
        return self._client

    def load_prompt_template(self, style: str = "news") -> str:
        """
        从文件加载 prompt 模板

        Args:
            style: 模板风格，可选 'news'、'social'、'classic'

        Returns:
            prompt 模板字符串
        """
        template_dir = Path(__file__).parent.parent / "templates"
        template_file = template_dir / f"missing_notice_{style}.txt"

        if not template_file.exists():
            # 如果模板文件不存在，返回内置默认模板
            return self._get_default_template(style)

        with open(template_file, "r", encoding="utf-8") as f:
            return f.read()

    def _get_default_template(self, style: str) -> str:
        """获取内置默认模板"""
        templates = {
            "news": """你是一位医院药房的工作人员，正在撰写一篇新闻报道风格的"寻药启事"。

请为以下药品撰写一则拟人化的新闻报道，风格类似新闻特写：

【药品信息】
- 药品名称：{drug_name}
- 药品编码：{drug_code}
- 缺失数量：{missing_quantity} {unit}
- 所属科室：{department}

要求：
1. 标题醒目，有新闻感
2. 开头像新闻导语，交代时间地点人物事件
3. 中间部分以拟人化手法，描述这盒药"走失"的过程和寻找意愿
4. 结尾呼吁归还，语气真诚但不卑微
5. 全文 200-400 字，语言风格贴近中文媒体
6. 不使用"嫌疑人"、"通缉"等负面词汇
7. 不提供任何诊疗建议

请直接输出文章正文，不要加引号或前缀说明。""",

            "social": """你是一位幽默的医院药房工作人员，在朋友圈撰写一则"寻药启事"。

请为以下药品撰写一则拟人化的朋友圈风格启事：

【药品信息】
- 药品名称：{drug_name}
- 药品编码：{drug_code}
- 缺失数量：{missing_quantity} {unit}
- 所属科室：{department}

要求：
1. 语气轻松活泼，像发朋友圈吐槽
2. 可以用一些表情符号或网络用语
3. 拟人化描述药品"走丢"的情景
4. 结尾温馨幽默，呼吁归还
5. 全文 100-200 字
6. 不使用负面或指责性语言
7. 不提供任何诊疗建议

请直接输出正文，不要加前缀说明。""",

            "classic": """你是一位认真负责的医院药房管理员，撰写一则传统的"寻物启事"。

请为以下药品撰写一则传统风格的寻物启事：

【药品信息】
- 药品名称：{drug_name}
- 药品编码：{drug_code}
- 缺失数量：{missing_quantity} {unit}
- 所属科室：{department}

要求：
1. 格式规范，语言正式
2. 开头说明药品丢失情况
3. 中间描述药品特征（名称、规格等）
4. 结尾写明酬谢或联系方式
5. 全文 150-300 字
6. 语气诚恳，不卑不亢
7. 不提供任何诊疗建议

请直接输出正文，不要加前缀说明。"""
        }
        return templates.get(style, templates["news"])

    def _build_prompt(self, drug_info: Dict, style: str) -> str:
        """
        构建 prompt

        Args:
            drug_info: 药品信息字典
            style: 风格

        Returns:
            完整的 prompt
        """
        template = self.load_prompt_template(style)

        # 填充模板中的占位符
        prompt = template.format(
            drug_name=drug_info.get("名称", ""),
            drug_code=drug_info.get("药品编码", ""),
            missing_quantity=drug_info.get("差异数量", 0),
            unit=drug_info.get("单位", "盒"),
            department=drug_info.get("科室", "未知科室")
        )
        return prompt

    def _call_llm(self, prompt: str) -> str:
        """
        调用 LLM API

        Args:
            prompt: 提示词

        Returns:
            LLM 生成的文本
        """
        client = self._get_client()

        response = client.messages.create(
            model=self.model,
            max_tokens=1024,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        return response.content[0].text

    def generate_missing_notice(
        self,
        drug_info: Dict,
        style: str = "news",
        use_cache: bool = True
    ) -> MissingNotice:
        """
        生成单个药品的寻药启事

        Args:
            drug_info: 药品信息字典，包含：药品编码、名称、差异数量、单位、科室
            style: 风格，可选 'news'、'social'、'classic'
            use_cache: 是否使用缓存（暂未实现）

        Returns:
            MissingNotice 对象
        """
        drug_code = drug_info.get("药品编码", "")
        drug_name = drug_info.get("名称", "")
        missing_quantity = drug_info.get("差异数量", 0)
        unit = drug_info.get("单位", "盒")
        department = drug_info.get("科室", "未知科室")

        prompt = self._build_prompt(drug_info, style)

        try:
            if self.api_key:
                notice_text = self._call_llm(prompt)
                is_fallback = False
            else:
                # 无 API key 时使用降级策略
                notice_text = self.generate_template_notice(drug_info, style)
                is_fallback = True
        except Exception as e:
            # API 调用失败时降级
            notice_text = self.generate_template_notice(drug_info, style)
            is_fallback = True

        return MissingNotice(
            drug_code=drug_code,
            drug_name=drug_name,
            missing_quantity=missing_quantity,
            unit=unit,
            department=department,
            notice_text=notice_text,
            style=style,
            is_fallback=is_fallback
        )

    def generate_batch_notices(
        self,
        drugs: List[Dict],
        style: str = "news",
        concurrency: int = 1
    ) -> List[MissingNotice]:
        """
        批量生成寻药启事

        Args:
            drugs: 药品信息列表
            style: 风格
            concurrency: 并发数（暂未实现，串行生成）

        Returns:
            MissingNotice 列表
        """
        if concurrency <= 1:
            # 串行生成
            notices = []
            for drug in drugs:
                notice = self.generate_missing_notice(drug, style)
                notices.append(notice)
            return notices
        else:
            # 并发生成
            return asyncio.run(self.async_generate_batch(drugs, style, concurrency))

    async def async_generate_batch(
        self,
        drugs: List[Dict],
        style: str = "news",
        concurrency: int = 5
    ) -> List[MissingNotice]:
        """
        异步批量生成寻药启事（并发控制）

        Args:
            drugs: 药品信息列表
            style: 风格
            concurrency: 最大并发数（默认5）

        Returns:
            MissingNotice 列表
        """
        semaphore = asyncio.Semaphore(concurrency)

        async def generate_with_semaphore(drug: Dict) -> MissingNotice:
            async with semaphore:
                return await self.async_generate_notice(drug, style)

        tasks = [generate_with_semaphore(drug) for drug in drugs]
        notices = await asyncio.gather(*tasks, return_exceptions=True)

        # 处理异常情况
        result = []
        for i, notice in enumerate(notices):
            if isinstance(notice, Exception):
                # 如果某个生成失败，使用模板降级
                drug = drugs[i]
                notice = self.fallback_generate(drug, style)
            result.append(notice)

        return result

    async def async_generate_notice(
        self,
        drug_info: Dict,
        style: str = "news"
    ) -> MissingNotice:
        """
        异步生成单个药品的寻药启事

        Args:
            drug_info: 药品信息字典
            style: 风格

        Returns:
            MissingNotice 对象
        """
        drug_code = drug_info.get("药品编码", "")
        drug_name = drug_info.get("名称", "")
        missing_quantity = drug_info.get("差异数量", 0)
        unit = drug_info.get("单位", "盒")
        department = drug_info.get("科室", "未知科室")

        prompt = self._build_prompt(drug_info, style)

        try:
            if self.api_key:
                notice_text = await self._call_llm_async(prompt)
                is_fallback = False
            else:
                notice_text = self.generate_template_notice(drug_info, style)
                is_fallback = True
        except Exception as e:
            notice_text = self.generate_template_notice(drug_info, style)
            is_fallback = True

        return MissingNotice(
            drug_code=drug_code,
            drug_name=drug_name,
            missing_quantity=missing_quantity,
            unit=unit,
            department=department,
            notice_text=notice_text,
            style=style,
            is_fallback=is_fallback
        )

    async def _call_llm_async(self, prompt: str) -> str:
        """
        异步调用 LLM API

        Args:
            prompt: 提示词

        Returns:
            LLM 生成的文本
        """
        try:
            from anthropic import AsyncAnthropic
            client = AsyncAnthropic(api_key=self.api_key)

            response = await client.messages.create(
                model=self.model,
                max_tokens=1024,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            return response.content[0].text
        except ImportError:
            raise ImportError("请安装 anthropic 包: pip install anthropic")

    def generate_template_notice(self, drug_info: Dict, style: str = "news") -> str:
        """
        基于规则的模板生成（不调用 API）

        Args:
            drug_info: 药品信息
            style: 风格

        Returns:
            基于模板生成的寻药启事文本
        """
        drug_name = drug_info.get("名称", "")
        missing_quantity = drug_info.get("差异数量", 0)
        department = drug_info.get("科室", "未知科室")

        templates = {
            "news": f"""【寻药启事】

近日，我院{department}盘点时发现，药品"{drug_name}"缺失{missing_quantity}盒。该药品在库存管理中"失踪"，目前下落不明。

药房工作人员正焦急寻找中。望捡到者或知其下落者速与药房联系。提供有效线索者，将获得适当酬谢。

联系电话：药房办公室（工作时间）""",

            "social": f"""急急急！寻药启事😭

各位同事筒子们！{department}的药房发现{drug_name}少了{missing_quantity}盒！😱

这盒药不知道跑哪儿去了，有人看到吗？🙏

有线索的请联系药房，超感谢！💕""",

            "classic": f"""寻物启事

本人所属{department}药房，经盘点发现药品"{drug_name}"缺失{missing_quantity}盒。

药品特征：{drug_name}，详见系统记录。

如有发现或知其下落者，请速与药房管理员联系。望归还，不胜感激。

此启。"""
        }

        return templates.get(style, templates["news"])

    def fallback_generate(self, drug_info: Dict, style: str) -> MissingNotice:
        """
        降级生成（当 LLM API 不可用时）

        Args:
            drug_info: 药品信息
            style: 风格

        Returns:
            使用模板生成的 MissingNotice
        """
        notice_text = self.generate_template_notice(drug_info, style)

        return MissingNotice(
            drug_code=drug_info.get("药品编码", ""),
            drug_name=drug_info.get("名称", ""),
            missing_quantity=drug_info.get("差异数量", 0),
            unit=drug_info.get("单位", "盒"),
            department=drug_info.get("科室", "未知科室"),
            notice_text=notice_text,
            style=style,
            is_fallback=True
        )
