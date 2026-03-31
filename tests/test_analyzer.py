"""
analyzer 模块单元测试
"""

import pytest
import pandas as pd
from pathlib import Path
import sys

# 将 src 目录添加到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.analyzer import DiscrepancyAnalyzer


class TestDiscrepancyAnalyzer:
    """DiscrepancyAnalyzer 测试类"""

    @pytest.fixture
    def sample_discrepancy_df(self):
        """创建示例差异 DataFrame"""
        return pd.DataFrame({
            '药品编码': ['YP001', 'YP002', 'YP003', 'YP004', 'YP005'],
            '名称': ['阿莫西林胶囊', '布洛芬混悬液', '头孢克肟分散片', '维生素C片', '蒙脱石散'],
            '账面数量': [100, 80, 45, 300, 60],
            '实盘数量': [95, 78, 42, 290, 58],
            '差异数量': [5, 2, 3, 10, 2],
            '科室': ['门诊药房', '门诊药房', '住院药房', '门诊药房', '门诊药房']
        })

    @pytest.fixture
    def analyzer_with_data(self, sample_discrepancy_df):
        """创建带有数据的分析器"""
        return DiscrepancyAnalyzer(sample_discrepancy_df)

    @pytest.fixture
    def empty_analyzer(self):
        """创建空分析器"""
        return DiscrepancyAnalyzer()

    # ===== 初始化测试 =====

    def test_init_with_dataframe(self, sample_discrepancy_df):
        """测试用 DataFrame 初始化"""
        analyzer = DiscrepancyAnalyzer(sample_discrepancy_df)
        assert not analyzer.df.empty
        assert len(analyzer.df) == 5

    def test_init_with_csv_path(self, sample_discrepancy_df):
        """测试用 CSV 文件路径初始化"""
        # 先保存临时 CSV
        temp_path = Path(__file__).parent.parent / "data" / "sample_discrepancy.csv"
        analyzer = DiscrepancyAnalyzer(str(temp_path))
        assert not analyzer.df.empty

    def test_init_with_none(self):
        """测试用 None 初始化"""
        analyzer = DiscrepancyAnalyzer(None)
        assert analyzer.df.empty

    def test_init_with_invalid_type(self):
        """测试用无效类型初始化"""
        with pytest.raises(TypeError) as exc_info:
            DiscrepancyAnalyzer(12345)
        assert "必须是DataFrame或CSV文件路径" in str(exc_info.value)

    # ===== get_summary_stats 测试 =====

    def test_get_summary_stats_normal(self, analyzer_with_data):
        """测试正常数据汇总统计"""
        stats = analyzer_with_data.get_summary_stats()

        assert stats['total_discrepancies'] == 5
        assert stats['total_missing_quantity'] == 22  # 5+2+3+10+2
        assert stats['avg_missing_per_item'] == 4.4  # 22/5
        assert stats['max_single_item_missing'] == 10
        assert stats['max_single_item_name'] == '维生素C片'

    def test_get_summary_stats_empty(self, empty_analyzer):
        """测试空数据分析"""
        stats = empty_analyzer.get_summary_stats()

        assert stats['total_discrepancies'] == 0
        assert stats['total_missing_quantity'] == 0
        assert stats['avg_missing_per_item'] == 0
        assert stats['departments'] == {}
        assert stats['max_single_item_missing'] == 0
        assert stats['max_single_item_name'] == ''

    def test_get_summary_stats_department_stats(self, analyzer_with_data):
        """测试科室统计"""
        stats = analyzer_with_data.get_summary_stats()

        assert '门诊药房' in stats['departments']
        assert '住院药房' in stats['departments']
        # 门诊药房有4条记录，总差异 5+2+10+2=19
        assert stats['departments']['门诊药房']['差异条目数'] == 4
        assert stats['departments']['门诊药房']['缺失总数量'] == 19

    # ===== get_top_missing 测试 =====

    def test_get_top_missing_normal(self, analyzer_with_data):
        """测试获取缺失量最大的药品"""
        top5 = analyzer_with_data.get_top_missing(5)

        assert len(top5) == 5
        # 第一名应该是维生素C片（差异10）
        assert top5.iloc[0]['名称'] == '维生素C片'
        assert top5.iloc[0]['差异数量'] == 10
        # 最后一名的差异应该是2
        assert top5.iloc[-1]['差异数量'] == 2

    def test_get_top_missing_less_than_n(self, analyzer_with_data):
        """测试获取数量小于N的情况"""
        top3 = analyzer_with_data.get_top_missing(3)
        assert len(top3) == 3

    def test_get_top_missing_empty(self, empty_analyzer):
        """测试空数据分析"""
        top = empty_analyzer.get_top_missing(5)
        assert top.empty

    def test_get_top_missing_has_ranking(self, analyzer_with_data):
        """测试排名列"""
        top = analyzer_with_data.get_top_missing(3)
        assert '排名' in top.columns
        assert top.iloc[0]['排名'] == 1
        assert top.iloc[1]['排名'] == 2
        assert top.iloc[2]['排名'] == 3

    # ===== categorize_by_type 测试 =====

    def test_categorize_by_type_normal(self, analyzer_with_data):
        """测试按药品类型分类"""
        categorized = analyzer_with_data.categorize_by_type()

        # 阿莫西林 -> 抗生素
        assert '抗生素' in categorized
        # 布洛芬 -> 解热镇痛
        assert '解热镇痛' in categorized
        # 头孢 -> 抗生素
        assert '抗生素' in categorized
        # 维生素C -> 维生素矿物质
        assert '维生素矿物质' in categorized

    def test_categorize_by_type_empty(self, empty_analyzer):
        """测试空数据分类"""
        categorized = empty_analyzer.categorize_by_type()
        assert categorized == {}

    def test_categorize_by_type_returns_dict(self, analyzer_with_data):
        """测试分类返回的是字典列表"""
        categorized = analyzer_with_data.categorize_by_type()

        for drug_type, items in categorized.items():
            assert isinstance(items, list)
            assert isinstance(items[0], dict)

    # ===== get_department_summary 测试 =====

    def test_get_department_summary_normal(self, analyzer_with_data):
        """测试科室汇总"""
        summary = analyzer_with_data.get_department_summary()

        assert not summary.empty
        assert '科室' in summary.columns
        assert '差异条目数' in summary.columns
        assert '缺失总量' in summary.columns

    def test_get_department_summary_empty(self, empty_analyzer):
        """测试空数据科室汇总"""
        summary = empty_analyzer.get_department_summary()
        assert summary.empty

    def test_get_department_summary_count(self, analyzer_with_data):
        """测试科室汇总计数"""
        summary = analyzer_with_data.get_department_summary()

        # 按科室分组应该有两组
        assert len(summary) == 2

    # ===== get_missing_distribution 测试 =====

    def test_get_missing_distribution_default_bins(self, analyzer_with_data):
        """测试默认分箱的缺失分布"""
        distribution = analyzer_with_data.get_missing_distribution()

        assert isinstance(distribution, dict)
        assert len(distribution) > 0

    def test_get_missing_distribution_custom_bins(self, analyzer_with_data):
        """测试自定义分箱"""
        distribution = analyzer_with_data.get_missing_distribution(bins=[1, 5, 10])

        assert isinstance(distribution, dict)

    def test_get_missing_distribution_empty(self, empty_analyzer):
        """测试空数据分布"""
        distribution = empty_analyzer.get_missing_distribution()
        assert distribution == {}

    # ===== get_high_risk_items 测试 =====

    def test_get_high_risk_items_normal(self, analyzer_with_data):
        """测试高风险项"""
        # 使用较低的阈值确保有结果
        high_risk = analyzer_with_data.get_high_risk_items(threshold=0.05)

        assert isinstance(high_risk, pd.DataFrame)
        if not high_risk.empty:
            assert '缺失率' in high_risk.columns
            assert all(high_risk['缺失率'] >= 0.05)

    def test_get_high_risk_items_threshold(self, analyzer_with_data):
        """测试阈值筛选"""
        # 使用较高阈值可能没有结果
        high_risk = analyzer_with_data.get_high_risk_items(threshold=1.0)
        assert high_risk.empty

    def test_get_high_risk_items_empty(self, empty_analyzer):
        """测试空数据高风险项"""
        high_risk = empty_analyzer.get_high_risk_items()
        assert high_risk.empty

    def test_get_high_risk_items_missing_columns(self):
        """测试缺少列的数据"""
        df = pd.DataFrame({
            '药品编码': ['YP001'],
            '名称': ['药品A']
            # 缺少账面数量等列
        })
        analyzer = DiscrepancyAnalyzer(df)
        high_risk = analyzer.get_high_risk_items()
        assert high_risk.empty

    # ===== generate_summary_text 测试 =====

    def test_generate_summary_text_normal(self, analyzer_with_data):
        """测试生成汇总文本"""
        text = analyzer_with_data.generate_summary_text()

        assert isinstance(text, str)
        assert "药品账实差异汇总报告" in text
        assert "差异总条目" in text
        assert "缺失药品总量" in text

    def test_generate_summary_text_empty(self, empty_analyzer):
        """测试空数据生成汇总"""
        text = empty_analyzer.generate_summary_text()
        assert text == "未发现账实差异数据"

    def test_generate_summary_text_contains_stats(self, analyzer_with_data):
        """测试汇总包含统计数据"""
        text = analyzer_with_data.generate_summary_text()

        # 应该包含具体数值
        assert "5" in text or "22" in text

    def test_generate_summary_text_contains_department(self, analyzer_with_data):
        """测试汇总包含科室信息"""
        text = analyzer_with_data.generate_summary_text()

        assert "科室" in text
        assert "门诊药房" in text or "住院药房" in text

    # ===== load_data 测试 =====

    def test_load_data_from_csv(self, analyzer_with_data):
        """测试从 CSV 加载数据"""
        temp_path = Path(__file__).parent.parent / "data" / "sample_discrepancy.csv"
        analyzer = DiscrepancyAnalyzer()
        analyzer.load_data(str(temp_path))

        assert not analyzer.df.empty
        assert len(analyzer.df) > 0

    # ===== 边界条件测试 =====

    def test_single_item_dataframe(self):
        """测试单条记录 DataFrame"""
        df = pd.DataFrame({
            '药品编码': ['YP001'],
            '名称': ['唯一药品'],
            '账面数量': [100],
            '实盘数量': [90],
            '差异数量': [10],
            '科室': ['门诊药房']
        })
        analyzer = DiscrepancyAnalyzer(df)
        stats = analyzer.get_summary_stats()

        assert stats['total_discrepancies'] == 1
        assert stats['avg_missing_per_item'] == 10

    def test_zero_missing_quantity(self):
        """测试差异数量为0的情况

        注意：当前实现 nlargest 不过滤0值，所以差异为0的记录也会被返回
        这是当前的行为，测试反映实际行为
        """
        df = pd.DataFrame({
            '药品编码': ['YP001', 'YP002'],
            '名称': ['药品A', '药品B'],
            '账面数量': [100, 100],
            '实盘数量': [100, 90],  # YP002 有差异
            '差异数量': [0, 10],     # YP001 无差异
            '科室': ['门诊药房', '门诊药房']
        })
        analyzer = DiscrepancyAnalyzer(df)
        top = analyzer.get_top_missing(5)

        # nlargest(5) 返回所有行因为只有2行，即使其中有0值
        # YP002 排名靠前因为差异更大
        assert len(top) == 2
        assert top.iloc[0]['药品编码'] == 'YP002'  # 差异10，排名第一
        assert top.iloc[1]['药品编码'] == 'YP001'  # 差异0，排名第二
