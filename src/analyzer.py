"""
差异分析模块
对药品账实差异数据进行统计分析
"""

import pandas as pd
from typing import Dict, List, Optional
from pathlib import Path


class DiscrepancyAnalyzer:
    """药品差异分析器"""

    # 药品类型关键词映射
    DRUG_TYPE_KEYWORDS = {
        '抗生素': ['青霉素', '头孢', '阿莫西林', '氯霉素', '红霉素', '庆大霉素', '阿奇霉素'],
        '解热镇痛': ['布洛芬', '阿司匹林', '对乙酰氨基酚', '双氯芬酸', '吲哚美辛'],
        '消化系统': ['奥美拉唑', '泮托拉唑', '兰索拉唑', '蒙脱石', '多潘立酮'],
        '呼吸系统': ['沙丁胺醇', '氨溴索', '右美沙芬', '溴己新', '复方甘草'],
        '心血管': ['硝苯地平', '格列齐特', '二甲双胍', '卡托普利', '氢氯噻嗪'],
        '维生素矿物质': ['维生素', '钙片', '铁剂', '叶酸', '葡萄糖酸钙'],
        '抗过敏': ['氯雷他定', '西替利嗪', '扑尔敏', '苯海拉明'],
        '感冒用药': ['氨酚烷胺', '感冒灵', '白加黑', '日夜百服咛'],
    }

    def __init__(self, discrepancy_data=None):
        """
        初始化分析器

        Args:
            discrepancy_data: 差异数据DataFrame或CSV文件路径
        """
        if discrepancy_data is None:
            self.df = pd.DataFrame()
        elif isinstance(discrepancy_data, str):
            self.df = pd.read_csv(discrepancy_data, encoding='utf-8')
        elif isinstance(discrepancy_data, pd.DataFrame):
            self.df = discrepancy_data.copy()
        else:
            raise TypeError("discrepancy_data必须是DataFrame或CSV文件路径")

    def load_data(self, file_path: str):
        """
        从CSV文件加载差异数据

        Args:
            file_path: CSV文件路径
        """
        self.df = pd.read_csv(file_path, encoding='utf-8')

    def get_summary_stats(self) -> Dict:
        """
        获取差异汇总统计

        Returns:
            包含以下键的字典：
            - total_discrepancies: 差异记录总数
            - total_missing_quantity: 缺失药品总数量
            - avg_missing_per_item: 平均每条差异的缺失数量
            - departments: 各科室差异统计
            - max_single_item_missing: 单次最大缺失数量
            - max_single_item_name: 最大缺失药品名称
        """
        if self.df.empty:
            return {
                'total_discrepancies': 0,
                'total_missing_quantity': 0,
                'avg_missing_per_item': 0,
                'departments': {},
                'max_single_item_missing': 0,
                'max_single_item_name': ''
            }

        # 基础统计
        total_discrepancies = len(self.df)
        total_missing_quantity = int(self.df['差异数量'].sum())
        avg_missing_per_item = round(total_missing_quantity / total_discrepancies, 2) if total_discrepancies > 0 else 0

        # 最大单次缺失
        max_idx = self.df['差异数量'].idxmax()
        max_single_item_missing = int(self.df.loc[max_idx, '差异数量'])
        max_single_item_name = self.df.loc[max_idx, '名称']

        # 按科室汇总（仅当科室列存在时）
        if '科室' in self.df.columns:
            dept_stats = self.df.groupby('科室').agg({
                '差异数量': ['count', 'sum', 'mean']
            }).round(2)
            dept_stats.columns = ['差异条目数', '缺失总数量', '平均缺失量']
            departments = dept_stats.to_dict('index')
        else:
            departments = {}

        return {
            'total_discrepancies': total_discrepancies,
            'total_missing_quantity': total_missing_quantity,
            'avg_missing_per_item': avg_missing_per_item,
            'departments': departments,
            'max_single_item_missing': max_single_item_missing,
            'max_single_item_name': max_single_item_name
        }

    def get_top_missing(self, n: int = 5) -> pd.DataFrame:
        """
        获取缺失量最大的N个药品

        Args:
            n: 返回的药品数量，默认为5

        Returns:
            按缺失数量降序排列的DataFrame
        """
        if self.df.empty:
            return pd.DataFrame()

        # 按缺失数量降序排列，取前N个
        cols = ['药品编码', '名称', '账面数量', '实盘数量', '差异数量']
        if '科室' in self.df.columns:
            cols.append('科室')
        top_df = self.df.nlargest(n, '差异数量')[cols].reset_index(drop=True)

        # 添加排名
        top_df.insert(0, '排名', range(1, len(top_df) + 1))

        return top_df

    def categorize_by_type(self) -> Dict[str, List[Dict]]:
        """
        按药品类型分类差异

        Returns:
            字典，键为药品类型，值为该类型的差异记录列表
        """
        if self.df.empty:
            return {}

        categorized = {}

        for drug_type, keywords in self.DRUG_TYPE_KEYWORDS.items():
            # 找到匹配关键词的药品
            mask = self.df['名称'].str.contains('|'.join(keywords), na=False)
            matched = self.df[mask]

            if not matched.empty:
                categorized[drug_type] = matched.to_dict('records')

        return categorized

    def get_department_summary(self) -> pd.DataFrame:
        """
        获取按科室汇总的差异分析表

        Returns:
            包含各科室差异统计的DataFrame（如无科室列则返回空DataFrame）
        """
        if self.df.empty or '科室' not in self.df.columns:
            return pd.DataFrame()

        summary = self.df.groupby('科室').agg({
            '药品编码': 'count',
            '差异数量': ['sum', 'mean', 'std', 'min', 'max']
        }).round(2)

        summary.columns = ['差异条目数', '缺失总量', '平均缺失', '标准差', '最小缺失', '最大缺失']
        summary = summary.reset_index()

        return summary

    def get_missing_distribution(self, bins: Optional[List[int]] = None) -> Dict:
        """
        获取缺失数量分布

        Args:
            bins: 分箱边界，如 [1, 3, 5, 10, 100]

        Returns:
            各区间的药品数量统计
        """
        if self.df.empty:
            return {}

        if bins is None:
            bins = [1, 3, 5, 10, 100]

        # 计算各区间
        counts = pd.cut(self.df['差异数量'], bins=bins + [float('inf')], right=False).value_counts().sort_index()

        distribution = {}
        for interval, count in counts.items():
            distribution[str(interval).replace('[', '').replace(', ', '~').replace(')', '').replace('inf', '∞')] = int(count)

        return distribution

    def get_high_risk_items(self, threshold: float = 0.1) -> pd.DataFrame:
        """
        获取高风险差异项（缺失率超过阈值的药品）

        Args:
            threshold: 缺失率阈值（默认为0.1，即10%）

        Returns:
            高风险差异项DataFrame
        """
        if self.df.empty or '账面数量' not in self.df.columns:
            return pd.DataFrame()

        # 计算缺失率
        self.df['缺失率'] = self.df['差异数量'] / self.df['账面数量']

        # 筛选高风险项
        high_risk = self.df[self.df['缺失率'] >= threshold].copy()
        high_risk = high_risk.sort_values('缺失率', ascending=False)

        cols = ['药品编码', '名称', '账面数量', '差异数量', '缺失率']
        if '科室' in high_risk.columns:
            cols.append('科室')
        return high_risk[cols]

    def generate_summary_text(self) -> str:
        """
        生成文本格式的汇总报告

        Returns:
            汇总报告文本
        """
        stats = self.get_summary_stats()

        if stats['total_discrepancies'] == 0:
            return "未发现账实差异数据"

        lines = [
            "=" * 50,
            "药品账实差异汇总报告",
            "=" * 50,
            f"差异总条目：{stats['total_discrepancies']}",
            f"缺失药品总量：{stats['total_missing_quantity']}",
            f"平均每条缺失：{stats['avg_missing_per_item']}",
            f"单次最大缺失：{stats['max_single_item_missing']}（{stats['max_single_item_name']}）",
            "",
        ]

        if stats['departments']:
            lines.append("各科室统计：")
            lines.append("-" * 30)
            for dept, dept_stats in stats['departments'].items():
                lines.append(f"  {dept}：")
                lines.append(f"    差异条目：{dept_stats['差异条目数']}")
                lines.append(f"    缺失总量：{dept_stats['缺失总数量']}")
                lines.append(f"    平均缺失：{dept_stats['平均缺失量']}")

        lines.append("=" * 50)

        return "\n".join(lines)
