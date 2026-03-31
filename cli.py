"""
药房寻药启事生成器 - 命令行入口
"""

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from src.data_loader import StockDataLoader
from src.analyzer import DiscrepancyAnalyzer
from src.llm_generator import LLMGenerator
from src.report_builder import ReportBuilder
from src.cache import get_cache, FileCache
from src.logger import get_logger, set_verbose, log_section, log_step


def create_parser() -> argparse.ArgumentParser:
    """创建命令行参数解析器"""
    parser = argparse.ArgumentParser(
        description="药房寻药启事生成器 - 为账实差异中的缺失药品生成拟人化'寻药启事'",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  # 基本用法（需要先配置环境变量 ANTHROPIC_API_KEY）
  python cli.py --stock data/sample_stock.csv --check data/sample_check.csv

  # 指定风格和 API 密钥
  python cli.py --stock data/sample_stock.csv --check data/sample_check.csv --style social --api-key sk-xxx

  # 直接传入差异数据文件
  python cli.py --discrepancy data/sample_discrepancy.csv --style classic

  # 干运行模式（不调用 LLM，使用模板生成）
  python cli.py --stock data/sample_stock.csv --check data/sample_check.csv --dry-run

  # 输出到指定目录
  python cli.py --stock data/sample_stock.csv --check data/sample_check.csv --output-dir ./reports

  # 指定输出格式
  python cli.py --stock data/sample_stock.csv --check data/sample_check.csv --format html

  # 批量处理模式（目录下有多组 stock_XXX.csv + check_XXX.csv 文件对）
  python cli.py --batch ./batch_data --output-dir ./batch_reports

  # 批量处理模式（目录下有已计算的差异文件 discrepancy_XXX.csv）
  python cli.py --batch ./batch_discrepancy --style social
        """
    )

    # 数据输入参数
    input_group = parser.add_argument_group("数据输入")
    input_group.add_argument(
        "--stock",
        type=str,
        help="进销存数据文件路径（CSV格式）"
    )
    input_group.add_argument(
        "--check",
        type=str,
        help="盘点数据文件路径（CSV格式）"
    )
    input_group.add_argument(
        "--discrepancy",
        type=str,
        help="已计算的差异数据文件路径（CSV格式），与 --stock/--check 互斥"
    )
    input_group.add_argument(
        "--data-dir",
        type=str,
        default="data",
        help="数据目录路径（默认: data）"
    )
    input_group.add_argument(
        "--batch",
        type=str,
        default=None,
        help="批量处理目录路径，目录下包含多组 stock_XXX.csv + check_XXX.csv 文件对"
    )

    # 输出参数
    output_group = parser.add_argument_group("输出选项")
    output_group.add_argument(
        "--output-dir",
        type=str,
        default="output",
        help="输出目录路径（默认: output）"
    )
    output_group.add_argument(
        "--format",
        type=str,
        choices=["markdown", "html", "both"],
        default="both",
        help="输出格式（默认: both）"
    )
    output_group.add_argument(
        "--no-notices",
        action="store_true",
        help="只生成统计报告，不生成寻药启事"
    )

    # 寻药启事风格参数
    style_group = parser.add_argument_group("寻药启事风格")
    style_group.add_argument(
        "--style",
        type=str,
        choices=["news", "social", "classic"],
        default="news",
        help="寻药启事风格（默认: news）"
    )

    # LLM 参数
    llm_group = parser.add_argument_group("LLM 设置")
    llm_group.add_argument(
        "--api-key",
        type=str,
        default=None,
        help="Anthropic API 密钥（默认从环境变量 ANTHROPIC_API_KEY 读取）"
    )
    llm_group.add_argument(
        "--model",
        type=str,
        default="claude-sonnet-4-20250514",
        help="使用的模型名称（默认: claude-sonnet-4-20250514）"
    )
    llm_group.add_argument(
        "--dry-run",
        action="store_true",
        help="干运行模式：不调用 LLM API，使用模板生成降级寻药启事"
    )

    # 高级选项
    advanced_group = parser.add_argument_group("高级选项")
    advanced_group.add_argument(
        "--top-n",
        type=int,
        default=10,
        help="生成寻药启事的 Top N 缺失药品（默认: 10）"
    )
    advanced_group.add_argument(
        "--concurrency",
        type=int,
        default=1,
        help="LLM 调用并发数（默认: 1，>1 时启用异步并发生成）"
    )
    advanced_group.add_argument(
        "--no-cache",
        action="store_true",
        help="禁用缓存，强制重新生成所有寻药启事"
    )
    advanced_group.add_argument(
        "--clear-cache",
        action="store_true",
        help="清空缓存目录后退出"
    )
    advanced_group.add_argument(
        "--verbose",
        action="store_true",
        help="显示详细日志信息"
    )

    return parser


def validate_args(args) -> bool:
    """
    验证命令行参数

    Args:
        args: 解析后的参数对象

    Returns:
        参数是否有效
    """
    logger = get_logger()

    # 批量处理模式
    if args.batch:
        if args.stock or args.check or args.discrepancy:
            logger.error("--batch 不能与 --stock/--check/--discrepancy 同时使用")
            return False
        if not os.path.isdir(args.batch):
            logger.error(f"批量处理目录不存在: {args.batch}")
            return False
        return True

    # 检查 --discrepancy 与 --stock/--check 互斥
    if args.discrepancy:
        if args.stock or args.check:
            logger.error("--discrepancy 与 --stock/--check 不能同时使用")
            return False
    else:
        if not args.stock or not args.check:
            logger.error("必须提供 --stock 和 --check，或使用 --discrepancy 指定差异文件")
            return False

    # 检查 API 密钥（如果不是 dry-run）
    if not args.dry_run:
        api_key = args.api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            logger.warning("未提供 API 密钥，将使用降级模板生成寻药启事")
            logger.info("提示: 设置环境变量 ANTHROPIC_API_KEY 或使用 --api-key 参数")
            args.dry_run = True

    return True


def load_data(args) -> tuple:
    """
    加载数据

    Args:
        args: 命令行参数

    Returns:
        (loader, analyzer) 元组
    """
    log_section("数据加载")
    logger = get_logger()

    loader = StockDataLoader(data_dir=args.data_dir)

    if args.discrepancy:
        # 直接加载差异数据
        logger.info(f"加载差异数据: {args.discrepancy}")
        df = loader.process_discrepancy_file(args.discrepancy)
        logger.info(f"成功加载 {len(df)} 条差异记录")
        analyzer = DiscrepancyAnalyzer(df)
    else:
        # 从进销存和盘点数据计算差异
        logger.info(f"加载进销存数据: {args.stock}")
        stock_df = loader.load_stock(args.stock)
        logger.info(f"进销存数据: {len(stock_df)} 条记录")

        logger.info(f"加载盘点数据: {args.check}")
        check_df = loader.load_check(args.check)
        logger.info(f"盘点数据: {len(check_df)} 条记录")

        logger.info("计算账实差异...")
        discrepancy_df = loader.merge_discrepancy(stock_df, check_df)
        logger.info(f"发现 {len(discrepancy_df)} 条差异记录")

        analyzer = DiscrepancyAnalyzer(discrepancy_df)

    return loader, analyzer


def generate_notices(args, analyzer: DiscrepancyAnalyzer) -> list:
    """
    生成寻药启事

    Args:
        args: 命令行参数
        analyzer: 差异分析器

    Returns:
        寻药启事列表
    """
    log_section("寻药启事生成")
    logger = get_logger()

    if args.no_notices:
        logger.info("已禁用寻药启事生成")
        return []

    # 获取缺失量最大的 N 个药品
    top_missing = analyzer.get_top_missing(n=args.top_n)

    if top_missing.empty:
        logger.info("未发现缺失药品，无需生成寻药启事")
        return []

    logger.info(f"准备为 Top {len(top_missing)} 缺失药品生成寻药启事（风格: {args.style}）")

    # 初始化缓存
    use_cache = not args.no_cache
    cache = get_cache() if use_cache else None
    cache_hits = 0
    cache_misses = 0

    # 转换为字典列表
    drugs = top_missing.to_dict('records')

    # 初始化 LLM 生成器
    api_key = args.api_key if not args.dry_run else None
    llm_generator = LLMGenerator(api_key=api_key, model=args.model)

    notices = []

    # 根据 dry-run 模式选择生成方式
    if args.dry_run:
        logger.info(f"干运行模式: 使用模板生成")
        for drug in drugs:
            notice = llm_generator.generate_missing_notice(drug, args.style)
            notices.append(notice)
    else:
        logger.info(f"调用 LLM API 生成寻药启事（并发数: {args.concurrency}）...")

        if use_cache:
            # 缓存模式：先检查缓存，未命中再调用 API
            for drug in drugs:
                drug_code = drug.get("药品编码", "")
                cached_notice = cache.get_cached_notice(drug_code, args.style)

                if cached_notice is not None:
                    # 缓存命中
                    logger.debug(f"缓存命中: {drug.get('名称', drug_code)} ({args.style})")
                    cache_hits += 1
                    # 从缓存恢复 MissingNotice 对象
                    from src.llm_generator import MissingNotice
                    notice = MissingNotice(
                        drug_code=cached_notice.get("drug_code", drug_code),
                        drug_name=cached_notice.get("drug_name", ""),
                        missing_quantity=cached_notice.get("missing_quantity", 0),
                        unit=cached_notice.get("unit", "盒"),
                        department=cached_notice.get("department", ""),
                        notice_text=cached_notice.get("notice_text", ""),
                        style=cached_notice.get("style", args.style),
                        is_fallback=cached_notice.get("is_fallback", False)
                    )
                    notices.append(notice)
                else:
                    # 缓存未命中，调用 API
                    cache_misses += 1
                    notice = llm_generator.generate_missing_notice(drug, args.style)
                    notices.append(notice)

                    # 存入缓存
                    cache_data = {
                        "drug_code": notice.drug_code,
                        "drug_name": notice.drug_name,
                        "missing_quantity": notice.missing_quantity,
                        "unit": notice.unit,
                        "department": notice.department,
                        "notice_text": notice.notice_text,
                        "style": notice.style,
                        "is_fallback": notice.is_fallback
                    }
                    cache.set_cached_notice(drug_code, args.style, cache_data)

            if cache_hits > 0:
                logger.info(f"缓存命中: {cache_hits} 条，未命中: {cache_misses} 条")
        else:
            # 无缓存模式
            notices = llm_generator.generate_batch_notices(
                drugs,
                style=args.style,
                concurrency=args.concurrency
            )

    logger.info(f"成功生成 {len(notices)} 条寻药启事")
    return notices


def build_reports(args, analyzer: DiscrepancyAnalyzer, notices: list):
    """
    构建报告

    Args:
        args: 命令行参数
        analyzer: 差异分析器
        notices: 寻药启事列表
    """
    log_section("报告生成")
    logger = get_logger()

    report_builder = ReportBuilder(analyzer, output_dir=args.output_dir)

    # 确保输出目录存在
    report_builder.ensure_output_dir()

    timestamp = report_builder.get_timestamp()

    # 生成 Markdown 报告
    if args.format in ["markdown", "both"]:
        md_file = f"{args.output_dir}/report_{timestamp}.md"
        logger.info(f"生成 Markdown 报告: {md_file}")
        report_builder.build_markdown_report(notices=notices, output_file=md_file)
        logger.debug(f"Markdown 报告已保存: {md_file}")

    # 生成 HTML 报告
    if args.format in ["html", "both"]:
        html_file = f"{args.output_dir}/report_{timestamp}.html"
        logger.info(f"生成 HTML 报告: {html_file}")
        report_builder.build_html_report(notices=notices, output_file=html_file)
        logger.debug(f"HTML 报告已保存: {html_file}")


def print_summary(analyzer: DiscrepancyAnalyzer, notices: list):
    """打印统计摘要"""
    logger = get_logger()
    stats = analyzer.get_summary_stats()

    log_section("统计摘要")
    logger.info(f"差异总条目: {stats['total_discrepancies']}")
    logger.info(f"缺失药品总量: {stats['total_missing_quantity']}")
    logger.info(f"平均每条缺失: {stats['avg_missing_per_item']}")
    logger.info(f"单次最大缺失: {stats['max_single_item_missing']} ({stats['max_single_item_name']})")
    logger.info(f"生成寻药启事: {len(notices)} 条")


class BatchResult:
    """单个批次处理结果"""
    def __init__(self, batch_name: str, success: bool, stats: dict = None,
                 discrepancy_count: int = 0, notice_count: int = 0,
                 error: str = None):
        self.batch_name = batch_name
        self.success = success
        self.stats = stats or {}
        self.discrepancy_count = discrepancy_count
        self.notice_count = notice_count
        self.error = error


def find_batch_files(batch_dir: str) -> list:
    """
    扫描批量处理目录，查找可处理的批次文件

    Args:
        batch_dir: 批量处理目录路径

    Returns:
        批次列表，每项包含 (batch_name, stock_file, check_file, discrepancy_file)
    """
    batch_path = Path(batch_dir)
    batches = {}

    # 查找 stock_*.csv 和 check_*.csv 文件对
    for csv_file in batch_path.glob("stock_*.csv"):
        batch_name = csv_file.stem[6:]  # 去掉 "stock_" 前缀
        check_file = batch_path / f"check_{batch_name}.csv"
        if check_file.exists():
            if batch_name not in batches:
                batches[batch_name] = {
                    "stock": csv_file,
                    "check": check_file,
                    "discrepancy": None
                }

    # 查找已计算的差异文件 discrepancy_*.csv
    for csv_file in batch_path.glob("discrepancy_*.csv"):
        batch_name = csv_file.stem[13:]  # 去掉 "discrepancy_" 前缀
        if batch_name not in batches:
            batches[batch_name] = {
                "stock": None,
                "check": None,
                "discrepancy": csv_file
            }
        else:
            # 如果已存在 stock/check 对，则忽略 discrepancy 文件
            pass

    return [
        (name, info["stock"], info["check"], info["discrepancy"])
        for name, info in sorted(batches.items())
    ]


def process_single_batch(batch_name: str, stock_file: Path, check_file: Path,
                         args) -> BatchResult:
    """
    处理单个批次

    Args:
        batch_name: 批次名称
        stock_file: 进销存文件路径
        check_file: 盘点文件路径
        args: 命令行参数

    Returns:
        BatchResult 处理结果
    """
    logger = get_logger()
    try:
        loader = StockDataLoader(data_dir=str(stock_file.parent))

        # 加载数据
        logger.debug(f"  [{batch_name}] 加载进销存数据: {stock_file}")
        stock_df = loader.load_stock(str(stock_file))
        logger.debug(f"  [{batch_name}] 进销存数据: {len(stock_df)} 条记录")

        logger.debug(f"  [{batch_name}] 加载盘点数据: {check_file}")
        check_df = loader.load_check(str(check_file))
        logger.debug(f"  [{batch_name}] 盘点数据: {len(check_df)} 条记录")

        # 计算差异
        logger.debug(f"  [{batch_name}] 计算账实差异...")
        discrepancy_df = loader.merge_discrepancy(stock_df, check_df)
        logger.info(f"  [{batch_name}] 发现 {len(discrepancy_df)} 条差异记录")

        analyzer = DiscrepancyAnalyzer(discrepancy_df)

        # 生成寻药启事
        notices = []
        if not args.no_notices:
            top_missing = analyzer.get_top_missing(n=args.top_n)
            if not top_missing.empty:
                drugs = top_missing.to_dict('records')
                api_key = args.api_key if not args.dry_run else None
                llm_generator = LLMGenerator(api_key=api_key, model=args.model)

                if args.dry_run:
                    notices = [llm_generator.generate_missing_notice(drug, args.style) for drug in drugs]
                else:
                    notices = llm_generator.generate_batch_notices(
                        drugs,
                        style=args.style,
                        concurrency=args.concurrency
                    )

        # 生成批次报告
        batch_output_dir = f"{args.output_dir}/{batch_name}"
        report_builder = ReportBuilder(analyzer, output_dir=batch_output_dir)
        report_builder.ensure_output_dir()
        timestamp = report_builder.get_timestamp()

        if args.format in ["markdown", "both"]:
            md_file = f"{batch_output_dir}/report_{timestamp}.md"
            report_builder.build_markdown_report(notices=notices, output_file=md_file)
            logger.debug(f"  [{batch_name}] Markdown 报告: {md_file}")

        if args.format in ["html", "both"]:
            html_file = f"{batch_output_dir}/report_{timestamp}.html"
            report_builder.build_html_report(notices=notices, output_file=html_file)
            logger.debug(f"  [{batch_name}] HTML 报告: {html_file}")

        stats = analyzer.get_summary_stats()
        return BatchResult(
            batch_name=batch_name,
            success=True,
            stats=stats,
            discrepancy_count=stats.get("total_discrepancies", 0),
            notice_count=len(notices)
        )
    except Exception as e:
        logger.error(f"  [{batch_name}] 处理异常: {str(e)}")
        return BatchResult(
            batch_name=batch_name,
            success=False,
            error=str(e)
        )


def process_discrepancy_batch(batch_name: str, discrepancy_file: Path, args) -> BatchResult:
    """
    处理已计算差异的批次

    Args:
        batch_name: 批次名称
        discrepancy_file: 差异文件路径
        args: 命令行参数

    Returns:
        BatchResult 处理结果
    """
    logger = get_logger()
    try:
        loader = StockDataLoader(data_dir=str(discrepancy_file.parent))

        logger.debug(f"  [{batch_name}] 加载差异数据: {discrepancy_file}")
        discrepancy_df = loader.process_discrepancy_file(str(discrepancy_file))
        logger.info(f"  [{batch_name}] 发现 {len(discrepancy_df)} 条差异记录")

        analyzer = DiscrepancyAnalyzer(discrepancy_df)

        # 生成寻药启事
        notices = []
        if not args.no_notices:
            top_missing = analyzer.get_top_missing(n=args.top_n)
            if not top_missing.empty:
                drugs = top_missing.to_dict('records')
                api_key = args.api_key if not args.dry_run else None
                llm_generator = LLMGenerator(api_key=api_key, model=args.model)

                if args.dry_run:
                    notices = [llm_generator.generate_missing_notice(drug, args.style) for drug in drugs]
                else:
                    notices = llm_generator.generate_batch_notices(
                        drugs,
                        style=args.style,
                        concurrency=args.concurrency
                    )

        # 生成批次报告
        batch_output_dir = f"{args.output_dir}/{batch_name}"
        report_builder = ReportBuilder(analyzer, output_dir=batch_output_dir)
        report_builder.ensure_output_dir()
        timestamp = report_builder.get_timestamp()

        if args.format in ["markdown", "both"]:
            md_file = f"{batch_output_dir}/report_{timestamp}.md"
            report_builder.build_markdown_report(notices=notices, output_file=md_file)
            logger.debug(f"  [{batch_name}] Markdown 报告: {md_file}")

        if args.format in ["html", "both"]:
            html_file = f"{batch_output_dir}/report_{timestamp}.html"
            report_builder.build_html_report(notices=notices, output_file=html_file)
            logger.debug(f"  [{batch_name}] HTML 报告: {html_file}")

        stats = analyzer.get_summary_stats()
        return BatchResult(
            batch_name=batch_name,
            success=True,
            stats=stats,
            discrepancy_count=stats.get("total_discrepancies", 0),
            notice_count=len(notices)
        )
    except Exception as e:
        logger.error(f"  [{batch_name}] 处理异常: {str(e)}")
        return BatchResult(
            batch_name=batch_name,
            success=False,
            error=str(e)
        )


def build_cross_batch_summary_report(batch_results: list, args) -> str:
    """
    构建跨批次汇总报告

    Args:
        batch_results: 批次处理结果列表
        args: 命令行参数

    Returns:
        汇总报告文件路径
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    summary_file = f"{args.output_dir}/summary_report_{timestamp}.md"

    successful = [r for r in batch_results if r.success]
    failed = [r for r in batch_results if not r.success]

    lines = [
        "# 药品账实差异批量处理汇总报告",
        "",
        f"**生成时间**：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        f"**处理批次总数**：{len(batch_results)}",
        f"**成功**：{len(successful)}",
        f"**失败**：{len(failed)}",
        "",
        "---",
        "",
        "## 一、各批次统计",
        "",
    ]

    if successful:
        lines.append("| 批次名称 | 差异条目数 | 缺失总量 | 生成启事数 |")
        lines.append("|----------|------------|----------|------------|")
        for result in successful:
            total_missing = result.stats.get("total_missing_quantity", 0)
            lines.append(
                f"| {result.batch_name} | {result.discrepancy_count} | {total_missing} | {result.notice_count} |"
            )
    else:
        lines.append("无成功处理的批次")

    # 失败的批次
    if failed:
        lines.append("")
        lines.append("---")
        lines.append("")
        lines.append("## 二、失败批次")
        lines.append("")
        lines.append("| 批次名称 | 错误信息 |")
        lines.append("|----------|----------|")
        for result in failed:
            lines.append(f"| {result.batch_name} | {result.error} |")

    # 全局汇总统计
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 三、全局汇总")

    total_discrepancies = sum(r.discrepancy_count for r in successful)
    total_notices = sum(r.notice_count for r in successful)

    if successful:
        total_missing_qty = sum(r.stats.get("total_missing_quantity", 0) for r in successful)
        max_missing = max(r.stats.get("max_single_item_missing", 0) for r in successful)
        max_missing_name = next(
            r.stats.get("max_single_item_name", "N/A")
            for r in successful
            if r.stats.get("max_single_item_missing", 0) == max_missing
        )

        lines.append("")
        lines.append(f"- **差异总条目**：{total_discrepancies}")
        lines.append(f"- **缺失药品总量**：{total_missing_qty}")
        lines.append(f"- **生成寻药启事总数**：{total_notices}")
        lines.append(f"- **单次最大缺失**：{max_missing}（{max_missing_name}）")

    with open(summary_file, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    return summary_file


def process_batch(args) -> list:
    """
    批量处理模式主函数

    Args:
        args: 命令行参数

    Returns:
        批次处理结果列表
    """
    logger = get_logger()
    log_section("批量处理")
    logger.info(f"处理目录: {args.batch}")

    # 查找批次文件
    batches = find_batch_files(args.batch)
    if not batches:
        logger.error(f"在目录 {args.batch} 中未找到可处理的批次文件")
        logger.info("提示: 请确保目录中包含 stock_XXX.csv + check_XXX.csv 文件对，")
        logger.info("      或 discrepancy_XXX.csv 差异文件")
        return []

    logger.info(f"发现 {len(batches)} 个批次:")
    for name, stock, check, disc in batches:
        if disc:
            logger.info(f"  - {name}: 差异文件 {disc.name}")
        else:
            logger.info(f"  - {name}: {stock.name} + {check.name}")

    # 确保输出目录存在
    os.makedirs(args.output_dir, exist_ok=True)

    # 处理每个批次
    results = []
    for batch_name, stock_file, check_file, discrepancy_file in batches:
        logger.info(f"处理批次: {batch_name}")

        if discrepancy_file:
            result = process_discrepancy_batch(batch_name, discrepancy_file, args)
        else:
            result = process_single_batch(batch_name, stock_file, check_file, args)

        results.append(result)

        if result.success:
            logger.info(f"  [{batch_name}] 完成 - 差异: {result.discrepancy_count}, 启事: {result.notice_count}")
        else:
            logger.error(f"  [{batch_name}] 失败 - {result.error}")

    # 生成跨批次汇总报告
    logger.info("生成跨批次汇总报告...")

    if results:
        summary_file = build_cross_batch_summary_report(results, args)
        logger.info(f"汇总报告已生成: {summary_file}")

    # 打印汇总
    successful = [r for r in results if r.success]
    failed = [r for r in results if not r.success]

    log_section("批量处理汇总")
    logger.info(f"处理批次总数: {len(results)}")
    logger.info(f"成功: {len(successful)}")
    logger.info(f"失败: {len(failed)}")

    if successful:
        total_discrepancies = sum(r.discrepancy_count for r in successful)
        total_notices = sum(r.notice_count for r in successful)
        logger.info(f"差异总条目: {total_discrepancies}")
        logger.info(f"生成寻药启事总数: {total_notices}")

    if failed:
        logger.warning("失败批次:")
        for result in failed:
            logger.warning(f"  - {result.batch_name}: {result.error}")

    return results


def main():
    """主函数"""
    parser = create_parser()
    args = parser.parse_args()

    # 初始化日志系统
    logger = get_logger(verbose=args.verbose)
    set_verbose(args.verbose)

    # 处理缓存清理选项
    if args.clear_cache:
        cache = get_cache()
        count = cache.clear_cache()
        logger.info(f"已清空缓存，删除了 {count} 个缓存文件")
        sys.exit(0)

    # 验证参数
    if not validate_args(args):
        parser.print_help()
        sys.exit(1)

    # 批量处理模式
    if args.batch:
        results = process_batch(args)
        if not results:
            logger.warning("未成功处理任何批次")
            sys.exit(1)
        logger.info("批量处理完成！")
        sys.exit(0)

    # 加载数据
    loader, analyzer = load_data(args)

    # 生成寻药启事
    notices = generate_notices(args, analyzer)

    # 构建报告
    build_reports(args, analyzer, notices)

    # 打印摘要
    print_summary(analyzer, notices)

    logger = get_logger()
    logger.info("任务完成！")


if __name__ == "__main__":
    main()