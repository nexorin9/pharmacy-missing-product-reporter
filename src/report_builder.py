"""
报告构建模块
生成 Markdown 和 HTML 格式的药品差异报告
"""

import os
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime

from .analyzer import DiscrepancyAnalyzer
from .llm_generator import MissingNotice


class ReportBuilder:
    """报告构建器"""

    def __init__(
        self,
        analyzer: DiscrepancyAnalyzer,
        output_dir: str = "output"
    ):
        """
        初始化报告构建器

        Args:
            analyzer: 差异分析器实例
            output_dir: 输出目录
        """
        self.analyzer = analyzer
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def get_timestamp(self) -> str:
        """获取当前时间戳字符串"""
        return datetime.now().strftime("%Y%m%d_%H%M%S")

    def ensure_output_dir(self) -> Path:
        """确保输出目录存在"""
        self.output_dir.mkdir(parents=True, exist_ok=True)
        return self.output_dir

    def get_output_path(self, prefix: str = "report", extension: str = "md") -> Path:
        """
        生成带时间戳的输出文件路径

        Args:
            prefix: 文件名前缀
            extension: 文件扩展名

        Returns:
            完整的输出文件路径
        """
        timestamp = self.get_timestamp()
        filename = f"{prefix}_{timestamp}.{extension}"
        return self.output_dir / filename

    def build_markdown_report(
        self,
        notices: Optional[List[MissingNotice]] = None,
        output_file: Optional[str] = None
    ) -> str:
        """
        生成 Markdown 格式的汇总报告

        Args:
            notices: 寻药启事列表（可选）
            output_file: 输出文件路径（可选）

        Returns:
            Markdown 报告内容
        """
        stats = self.analyzer.get_summary_stats()
        top_missing = self.analyzer.get_top_missing(n=10)
        dept_summary = self.analyzer.get_department_summary()
        distribution = self.analyzer.get_missing_distribution()

        lines = [
            "# 药品账实差异汇总报告",
            "",
            f"**生成时间**：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "---",
            "",
            "## 一、总体统计",
            "",
            f"- **差异总条目**：{stats['total_discrepancies']}",
            f"- **缺失药品总量**：{stats['total_missing_quantity']}",
            f"- **平均每条缺失**：{stats['avg_missing_per_item']}",
            f"- **单次最大缺失**：{stats['max_single_item_missing']}（{stats['max_single_item_name']}）",
            "",
            "---",
            "",
            "## 二、缺失数量分布",
            "",
        ]

        # 缺失数量分布
        if distribution:
            for interval, count in distribution.items():
                lines.append(f"- **{interval}**：{count} 条")
        else:
            lines.append("无数据")

        lines.append("")
        lines.append("---")
        lines.append("")
        lines.append("## 三、缺失量 Top 10 药品")
        lines.append("")

        if not top_missing.empty:
            has_dept = '科室' in top_missing.columns
            header = "| 排名 | 药品编码 | 名称 | 账面数量 | 实盘数量 | 差异数量"
            if has_dept:
                header += " | 科室"
            lines.append(header + " |")
            sep = "|------|----------|------|----------|----------|----------|"
            if has_dept:
                sep += "------|"
            lines.append(sep)
            for _, row in top_missing.iterrows():
                line = f"| {row['排名']} | {row['药品编码']} | {row['名称']} | {row['账面数量']} | {row['实盘数量']} | {row['差异数量']}"
                if has_dept:
                    line += f" | {row['科室']}"
                lines.append(line + " |")
        else:
            lines.append("无数据")

        lines.append("")
        lines.append("---")
        lines.append("")
        lines.append("## 四、各科室统计")
        lines.append("")

        if not dept_summary.empty:
            lines.append("| 科室 | 差异条目数 | 缺失总量 | 平均缺失 | 最大缺失 |")
            lines.append("|------|------------|----------|----------|----------|")
            for _, row in dept_summary.iterrows():
                lines.append(
                    f"| {row['科室']} | {int(row['差异条目数'])} | "
                    f"{int(row['缺失总量'])} | {row['平均缺失']} | {row['最大缺失']} |"
                )
        else:
            lines.append("无数据")

        # 寻药启事部分
        if notices:
            lines.append("")
            lines.append("---")
            lines.append("")
            lines.append("## 五、寻药启事")
            lines.append("")

            for i, notice in enumerate(notices, 1):
                fallback_tag = " [降级生成]" if notice.is_fallback else ""
                lines.append(f"### {i}. {notice.drug_name}（{notice.drug_code}）{fallback_tag}")
                lines.append("")
                lines.append(f"**所属科室**：{notice.department}")
                lines.append(f"**缺失数量**：{notice.missing_quantity} {notice.unit}")
                lines.append(f"**风格**：{notice.style}")
                lines.append("")
                lines.append(notice.notice_text)
                lines.append("")

        content = "\n".join(lines)

        if output_file:
            output_path = Path(output_file)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(content)

        return content

    def _build_html_dept_chart_data(self) -> str:
        """构建科室分布图的 JavaScript data 部分"""
        dept_summary = self.analyzer.get_department_summary()
        if dept_summary.empty:
            return ""

        dept_labels = dept_summary['科室'].tolist()
        dept_values = [int(v) for v in dept_summary['缺失总量'].tolist()]

        data_parts = []
        for label, value in zip(dept_labels, dept_values):
            data_parts.append(f'{{ value: {value}, name: "{label}" }}')

        return ",\n                        ".join(data_parts)

    def _build_html_dist_chart_data(self) -> tuple:
        """构建缺失分布图的 xAxis data 和 series data"""
        distribution = self.analyzer.get_missing_distribution()
        if not distribution:
            return [], []

        dist_labels = list(distribution.keys())
        dist_values = list(distribution.values())
        return dist_labels, dist_values

    def build_html_report(
        self,
        notices: Optional[List[MissingNotice]] = None,
        output_file: Optional[str] = None
    ) -> str:
        """
        生成 HTML 格式的视觉化报告

        Args:
            notices: 寻药启事列表（可选）
            output_file: 输出文件路径（可选）

        Returns:
            HTML 报告内容
        """
        stats = self.analyzer.get_summary_stats()
        top_missing = self.analyzer.get_top_missing(n=10)
        dept_summary = self.analyzer.get_department_summary()
        distribution = self.analyzer.get_missing_distribution()

        # 准备图表数据
        dept_labels = []
        dept_values = []
        if not dept_summary.empty:
            dept_labels = dept_summary['科室'].tolist()
            dept_values = [int(v) for v in dept_summary['缺失总量'].tolist()]

        dist_labels = list(distribution.keys()) if distribution else []
        dist_values = list(distribution.values()) if distribution else []

        # 构建科室图表数据
        dept_chart_data = self._build_html_dept_chart_data()
        dist_labels_js = ", ".join(f'"{l}"' for l in dist_labels) if dist_labels else ""
        dist_values_js = ", ".join(str(v) for v in dist_values) if dist_values else ""

        # 构建 Top 10 表格行
        top_missing_rows = ""
        has_dept = '科室' in top_missing.columns
        if not top_missing.empty:
            for _, row in top_missing.iterrows():
                dept_cell = f"<td>{row['科室']}</td>" if has_dept else "<td>-</td>"
                top_missing_rows += f"""                    <tr>
                        <td><span class="badge bg-primary">{row['排名']}</span></td>
                        <td>{row['药品编码']}</td>
                        <td>{row['名称']}</td>
                        <td>{row['账面数量']}</td>
                        <td>{row['实盘数量']}</td>
                        <td><span class="text-danger fw-bold">{row['差异数量']}</span></td>
                        {dept_cell}
                    </tr>
"""
        else:
            cols = 6 if has_dept else 7
            top_missing_rows = f"""                    <tr><td colspan="{cols}" class="text-center text-muted">无数据</td></tr>
"""

        # 构建科室统计表行
        dept_table_rows = ""
        if not dept_summary.empty:
            for _, row in dept_summary.iterrows():
                dept_table_rows += f"""                    <tr>
                        <td>{row['科室']}</td>
                        <td>{int(row['差异条目数'])}</td>
                        <td>{int(row['缺失总量'])}</td>
                        <td>{row['平均缺失']}</td>
                        <td>{row['最大缺失']}</td>
                    </tr>
"""
        else:
            dept_table_rows = """                    <tr><td colspan="5" class="text-center text-muted">无数据</td></tr>
"""

        # 构建寻药启事卡片
        notices_html = ""
        if notices:
            notices_html = """
        <!-- 寻药启事 -->
        <h4 class="section-title">寻药启事</h4>
"""
            for i, notice in enumerate(notices, 1):
                fallback_badge = '<span class="badge badge-fallback ms-2">降级生成</span>' if notice.is_fallback else ''
                notices_html += f"""
        <div class="notice-card">
            <div class="d-flex justify-content-between align-items-start mb-3">
                <h5 class="notice-title mb-0">{i}. {notice.drug_name}（{notice.drug_code}）{fallback_badge}</h5>
                <span class="badge bg-secondary">{notice.style}</span>
            </div>
            <p class="mb-2"><strong>所属科室：</strong>{notice.department} &nbsp; <strong>缺失数量：</strong>{notice.missing_quantity} {notice.unit}</p>
            <hr>
            <p class="notice-text mb-0" style="white-space: pre-line;">{notice.notice_text}</p>
        </div>
"""

        # HTML 模板
        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>药品账实差异报告</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <style>
        body {{ padding: 20px; background-color: #f8f9fa; }}
        .report-header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; border-radius: 10px; margin-bottom: 20px; }}
        .stat-card {{ background: white; border-radius: 10px; padding: 20px; margin-bottom: 15px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        .stat-value {{ font-size: 2rem; font-weight: bold; color: #667eea; }}
        .stat-label {{ color: #6c757d; font-size: 0.9rem; }}
        .section-title {{ color: #333; margin: 30px 0 15px 0; padding-bottom: 10px; border-bottom: 2px solid #667eea; }}
        .table-container {{ background: white; border-radius: 10px; padding: 20px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        .notice-card {{ background: white; border-radius: 10px; padding: 20px; margin-bottom: 15px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); border-left: 4px solid #667eea; }}
        .notice-title {{ color: #667eea; font-weight: bold; }}
        .badge-fallback {{ background-color: #ffc107; color: #000; }}
        .chart-container {{ background: white; border-radius: 10px; padding: 20px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
    </style>
</head>
<body>
    <div class="container-fluid">
        <!-- 报告头部 -->
        <div class="report-header">
            <h1>药品账实差异汇总报告</h1>
            <p class="mb-0">生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>

        <!-- 统计卡片 -->
        <div class="row">
            <div class="col-md-3">
                <div class="stat-card">
                    <div class="stat-value">{stats['total_discrepancies']}</div>
                    <div class="stat-label">差异总条目</div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="stat-card">
                    <div class="stat-value">{stats['total_missing_quantity']}</div>
                    <div class="stat-label">缺失药品总量</div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="stat-card">
                    <div class="stat-value">{stats['avg_missing_per_item']}</div>
                    <div class="stat-label">平均每条缺失</div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="stat-card">
                    <div class="stat-value">{stats['max_single_item_missing']}</div>
                    <div class="stat-label">单次最大缺失</div>
                </div>
            </div>
        </div>

        <!-- 图表区域 -->
        <div class="row mt-4">
            <div class="col-md-6">
                <div class="chart-container">
                    <h5 class="section-title mb-3">各科室缺失数量分布</h5>
                    <div id="deptChart" style="width: 100%; height: 300px;"></div>
                </div>
            </div>
            <div class="col-md-6">
                <div class="chart-container">
                    <h5 class="section-title mb-3">缺失数量区间分布</h5>
                    <div id="distChart" style="width: 100%; height: 300px;"></div>
                </div>
            </div>
        </div>

        <!-- Top 10 表格 -->
        <h4 class="section-title">缺失量 Top 10 药品</h4>
        <div class="table-container">
            <table class="table table-striped table-hover">
                <thead class="table-dark">
                    <tr>
                        <th>排名</th>
                        <th>药品编码</th>
                        <th>名称</th>
                        <th>账面数量</th>
                        <th>实盘数量</th>
                        <th>差异数量</th>
                        <th>科室</th>
                    </tr>
                </thead>
                <tbody>
{top_missing_rows}                </tbody>
            </table>
        </div>

        <!-- 各科室统计 -->
        <h4 class="section-title">各科室统计</h4>
        <div class="table-container">
            <table class="table table-striped table-hover">
                <thead class="table-dark">
                    <tr>
                        <th>科室</th>
                        <th>差异条目数</th>
                        <th>缺失总量</th>
                        <th>平均缺失</th>
                        <th>最大缺失</th>
                    </tr>
                </thead>
                <tbody>
{dept_table_rows}                </tbody>
            </table>
        </div>

{notices_html}        <!-- ECharts 初始化脚本 -->
        <script>
            // 各科室分布图
            var deptChart = echarts.init(document.getElementById('deptChart'));
            var deptOption = {{
                tooltip: {{ trigger: 'item' }},
                legend: {{ bottom: 0 }},
                series: [{{
                    name: '缺失数量',
                    type: 'pie',
                    radius: ['40%', '70%'],
                    avoidLabelOverlap: false,
                    itemStyle: {{ borderRadius: 10, borderColor: '#fff', borderWidth: 2 }},
                    label: {{ show: true, formatter: '{{b}}: {{c}} ({{d}}%)' }},
                    data: [
                        {dept_chart_data}
                    ]
                }}]
            }};
            deptChart.setOption(deptOption);

            // 缺失分布图
            var distChart = echarts.init(document.getElementById('distChart'));
            var distOption = {{
                tooltip: {{ trigger: 'axis' }},
                xAxis: {{ type: 'category', data: [{dist_labels_js}] }},
                yAxis: {{ type: 'value', name: '药品数量' }},
                series: [{{
                    name: '缺失数量区间',
                    type: 'bar',
                    data: [{dist_values_js}],
                    itemStyle: {{
                        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                            {{ offset: 0, color: '#667eea' }},
                            {{ offset: 1, color: '#764ba2' }}
                        ]),
                        borderRadius: [5, 5, 0, 0]
                    }}
                }}]
            }};
            distChart.setOption(distOption);

            window.addEventListener('resize', function() {{
                deptChart.resize();
                distChart.resize();
            }});
        </script>
    </div>
</body>
</html>"""

        if output_file:
            output_path = Path(output_file)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(html)

        return html

    def add_missing_notices_to_report(
        self,
        notices: List[MissingNotice]
    ) -> str:
        """
        将寻药启事追加到报告（生成独立的寻药启事章节）

        Args:
            notices: 寻药启事列表

        Returns:
            Markdown 格式的寻药启事章节
        """
        lines = [
            "",
            "---",
            "",
            "## 寻药启事",
            "",
        ]

        for i, notice in enumerate(notices, 1):
            fallback_tag = " [降级生成]" if notice.is_fallback else ""
            lines.append(f"### {i}. {notice.drug_name}（{notice.drug_code}）{fallback_tag}")
            lines.append("")
            lines.append(f"**所属科室**：{notice.department}")
            lines.append(f"**缺失数量**：{notice.missing_quantity} {notice.unit}")
            lines.append(f"**风格**：{notice.style}")
            lines.append("")
            lines.append(notice.notice_text)
            lines.append("")

        return "\n".join(lines)
