"""
数据加载模块
支持从 CSV/Excel 读取进销存和盘点数据
"""

import pandas as pd
from pathlib import Path
from typing import Optional, Dict, List, Tuple
import os


class DataValidationError(Exception):
    """数据验证错误，提供友好的错误信息"""
    def __init__(self, message: str, suggestions: Optional[List[str]] = None):
        self.message = message
        self.suggestions = suggestions or []
        super().__init__(self._format_message())

    def _format_message(self) -> str:
        msg = f"数据验证失败: {self.message}"
        if self.suggestions:
            msg += "\n建议:"
            for s in self.suggestions:
                msg += f"\n  - {s}"
        return msg


class StockDataLoader:
    """药品数据加载器"""

    STOCK_REQUIRED_COLUMNS = ['药品编码', '名称', '规格', '单位', '批次', '账面数量']
    CHECK_REQUIRED_COLUMNS = ['盘点日期', '药品编码', '实盘数量']
    DISCREPANCY_REQUIRED_COLUMNS = ['药品编码', '名称', '账面数量', '实盘数量', '差异数量', '科室']

    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)

    def load_stock(self, file_path: Optional[str] = None) -> pd.DataFrame:
        """
        加载进销存数据

        Args:
            file_path: CSV文件路径，默认为 data/sample_stock.csv

        Returns:
            进销存DataFrame

        Raises:
            DataValidationError: 当文件路径无效或数据格式错误时
        """
        if file_path is None:
            file_path = self.data_dir / "sample_stock.csv"
        else:
            file_path = Path(file_path)

        # 验证文件路径
        is_valid, error_msg = self.validate_file_path(str(file_path), "进销存文件")
        if not is_valid:
            raise DataValidationError(error_msg)

        try:
            df = pd.read_csv(file_path, encoding='utf-8')
        except pd.errors.EmptyDataError:
            raise DataValidationError(f"进销存文件是空文件或格式错误: {file_path}")
        except pd.errors.ParserError as e:
            raise DataValidationError(
                f"进销存文件格式解析失败: {file_path}",
                suggestions=["检查CSV文件是否损坏", "确认文件编码是否为UTF-8", "检查是否有多余的逗号或引号"]
            )
        except UnicodeDecodeError:
            # 尝试其他编码
            try:
                df = pd.read_csv(file_path, encoding='gbk')
            except Exception:
                raise DataValidationError(
                    f"进销存文件编码错误，无法以UTF-8或GBK解析: {file_path}",
                    suggestions=["将文件保存为UTF-8编码"]
                )

        self._validate_columns(df, self.STOCK_REQUIRED_COLUMNS, "进销存数据")
        return df

    def load_check(self, file_path: Optional[str] = None) -> pd.DataFrame:
        """
        加载盘点数据

        Args:
            file_path: CSV文件路径，默认为 data/sample_check.csv

        Returns:
            盘点DataFrame

        Raises:
            DataValidationError: 当文件路径无效或数据格式错误时
        """
        if file_path is None:
            file_path = self.data_dir / "sample_check.csv"
        else:
            file_path = Path(file_path)

        # 验证文件路径
        is_valid, error_msg = self.validate_file_path(str(file_path), "盘点文件")
        if not is_valid:
            raise DataValidationError(error_msg)

        try:
            df = pd.read_csv(file_path, encoding='utf-8')
        except pd.errors.EmptyDataError:
            raise DataValidationError(f"盘点文件是空文件或格式错误: {file_path}")
        except pd.errors.ParserError as e:
            raise DataValidationError(
                f"盘点文件格式解析失败: {file_path}",
                suggestions=["检查CSV文件是否损坏", "确认文件编码是否为UTF-8", "检查是否有多余的逗号或引号"]
            )
        except UnicodeDecodeError:
            try:
                df = pd.read_csv(file_path, encoding='gbk')
            except Exception:
                raise DataValidationError(
                    f"盘点文件编码错误，无法以UTF-8或GBK解析: {file_path}",
                    suggestions=["将文件保存为UTF-8编码"]
                )

        self._validate_columns(df, self.CHECK_REQUIRED_COLUMNS, "盘点数据")
        return df

    def load_discrepancy(self, file_path: Optional[str] = None) -> pd.DataFrame:
        """
        加载已计算的差异数据

        Args:
            file_path: CSV或Excel文件路径，默认为 data/sample_discrepancy.csv

        Returns:
            差异DataFrame

        Raises:
            DataValidationError: 当文件路径无效或数据格式错误时
        """
        if file_path is None:
            file_path = self.data_dir / "sample_discrepancy.csv"
        else:
            file_path = Path(file_path)

        # 验证文件路径
        is_valid, error_msg = self.validate_file_path(str(file_path), "差异文件")
        if not is_valid:
            raise DataValidationError(error_msg)

        # 根据文件扩展名选择读取方式
        suffix = file_path.suffix.lower()
        try:
            if suffix in ['.xlsx', '.xls']:
                df = pd.read_excel(file_path)
            else:
                df = pd.read_csv(file_path, encoding='utf-8')
        except pd.errors.EmptyDataError:
            raise DataValidationError(f"差异文件是空文件或格式错误: {file_path}")
        except pd.errors.ParserError as e:
            raise DataValidationError(
                f"差异文件格式解析失败: {file_path}",
                suggestions=["检查文件是否损坏", "确认文件编码是否为UTF-8"]
            )
        except UnicodeDecodeError:
            try:
                df = pd.read_csv(file_path, encoding='gbk')
            except Exception:
                raise DataValidationError(
                    f"差异文件编码错误，无法以UTF-8或GBK解析: {file_path}",
                    suggestions=["将文件保存为UTF-8编码"]
                )

        self._validate_columns(df, self.DISCREPANCY_REQUIRED_COLUMNS, "差异数据")
        return df

    def process_discrepancy_file(self, file_path: str) -> pd.DataFrame:
        """
        处理差异数据文件，支持 CSV 和 Excel 格式

        Args:
            file_path: 差异数据文件路径

        Returns:
            差异DataFrame

        Raises:
            DataValidationError: 当文件路径无效或数据格式错误时
        """
        file_path = Path(file_path)

        # 验证文件路径
        is_valid, error_msg = self.validate_file_path(str(file_path), "差异文件")
        if not is_valid:
            raise DataValidationError(error_msg)

        suffix = file_path.suffix.lower()

        try:
            if suffix in ['.xlsx', '.xls']:
                df = pd.read_excel(file_path)
            else:
                df = pd.read_csv(file_path, encoding='utf-8')
        except pd.errors.EmptyDataError:
            raise DataValidationError(f"差异文件是空文件或格式错误: {file_path}")
        except pd.errors.ParserError:
            raise DataValidationError(
                f"差异文件格式解析失败: {file_path}",
                suggestions=["检查CSV文件是否损坏", "确认文件编码是否为UTF-8"]
            )
        except UnicodeDecodeError:
            try:
                df = pd.read_csv(file_path, encoding='gbk')
            except Exception:
                raise DataValidationError(
                    f"差异文件编码错误: {file_path}",
                    suggestions=["将文件保存为UTF-8编码"]
                )

        # 验证必需列
        self._validate_columns(df, self.DISCREPANCY_REQUIRED_COLUMNS, "差异数据")

        # 确保差异数量为正数（表示缺失）
        if '差异数量' in df.columns:
            df['差异数量'] = df['差异数量'].abs()

        return df

    def _validate_columns(self, df: pd.DataFrame, required: List[str], data_type: str):
        """
        验证DataFrame是否包含必要字段

        Args:
            df: 待验证的DataFrame
            required: 必要字段列表
            data_type: 数据类型名称（用于错误信息）

        Raises:
            DataValidationError: 当缺少必要字段时
        """
        missing = set(required) - set(df.columns)
        if missing:
            suggestions = [
                "检查CSV/Excel文件是否包含正确的表头行",
                "确认文件编码是否为UTF-8",
                "检查是否有额外的空白行在数据之前"
            ]
            raise DataValidationError(
                f"{data_type}缺少必要字段: {', '.join(missing)}",
                suggestions=suggestions
            )

    def validate_file_path(self, file_path: str, data_type: str = "数据文件") -> Tuple[bool, str]:
        """
        验证文件路径是否有效

        Args:
            file_path: 文件路径
            data_type: 数据类型名称（用于错误信息）

        Returns:
            (是否有效, 错误信息)
        """
        if not file_path:
            return False, f"{data_type}路径不能为空"

        path = Path(file_path)

        # 检查路径是否为空
        if not str(path).strip():
            return False, f"{data_type}路径不能为空"

        # 检查文件是否存在
        if not path.exists():
            suggestions = [
                f"确认文件路径是否正确: {path}",
                "检查文件是否被其他程序占用",
                "如果是相对路径，确保从正确的工作目录运行程序"
            ]
            if path.suffix.lower() in ['.csv', '.xlsx', '.xls']:
                return False, f"{data_type}不存在: {path}"
            return False, f"{data_type}不存在或路径无效: {path}"

        # 检查是否是文件而不是目录
        if path.is_dir():
            return False, f"{data_type}路径是目录而不是文件: {path}"

        # 检查文件扩展名
        valid_extensions = ['.csv', '.xlsx', '.xls']
        if path.suffix.lower() and path.suffix.lower() not in valid_extensions:
            return False, f"{data_type}扩展名不受支持: {path.suffix}，支持的格式: {', '.join(valid_extensions)}"

        # 检查文件是否为空
        if path.stat().st_size == 0:
            return False, f"{data_type}是空文件: {path}"

        # 检查文件是否可读
        if not os.access(path, os.R_OK):
            return False, f"{data_type}没有读取权限: {path}"

        return True, ""

    def validate_columns(self, df: pd.DataFrame, required: List[str], data_type: str = "数据") -> Tuple[bool, List[str]]:
        """
        公开的列验证方法，返回验证结果

        Args:
            df: 待验证的DataFrame
            required: 必要字段列表
            data_type: 数据类型名称

        Returns:
            (是否有效, 缺失字段列表)
        """
        missing = list(set(required) - set(df.columns))
        return len(missing) == 0, missing

    def handle_missing_values(self, df: pd.DataFrame, strategy: str = "report") -> pd.DataFrame:
        """
        处理缺失值

        Args:
            df: 待处理的DataFrame
            strategy: 处理策略
                - "report": 仅报告缺失值情况，不修改数据
                - "drop": 删除包含缺失值的行
                - "fill_zero": 用0填充数值型缺失值
                - "fill_empty": 用空字符串填充字符型缺失值

        Returns:
            处理后的DataFrame

        Raises:
            DataValidationError: 当策略无效或数据质量问题严重时
        """
        result_df = df.copy()

        # 统计缺失值
        null_counts = result_df.isnull().sum()
        null_columns = null_counts[null_counts > 0]

        if len(null_columns) == 0:
            return result_df

        # 根据策略处理
        if strategy == "report":
            # 仅返回原始数据，但不抛错
            return result_df

        elif strategy == "drop":
            # 删除包含任何缺失值的行
            rows_before = len(result_df)
            result_df = result_df.dropna()
            rows_after = len(result_df)
            if rows_before > rows_after:
                pass  # 静默处理

        elif strategy == "fill_zero":
            # 只填充数值型列的缺失值
            numeric_columns = result_df.select_dtypes(include=['number']).columns
            for col in numeric_columns:
                result_df[col] = result_df[col].fillna(0)

        elif strategy == "fill_empty":
            # 用空字符串填充字符型列的缺失值
            string_columns = result_df.select_dtypes(include=['object']).columns
            for col in string_columns:
                result_df[col] = result_df[col].fillna('')

        else:
            raise DataValidationError(
                f"未知的缺失值处理策略: {strategy}",
                suggestions=["支持的策略: report, drop, fill_zero, fill_empty"]
            )

        return result_df

    def validate_data(self, df: pd.DataFrame, data_type: str = "数据") -> Dict[str, any]:
        """
        验证数据完整性

        Args:
            df: 待验证的DataFrame
            data_type: 数据类型名称

        Returns:
            验证结果字典，包含：总行数、空值统计、重复药品编码数
        """
        result = {
            "total_rows": len(df),
            "null_counts": df.isnull().sum().to_dict(),
            "duplicate_codes": 0
        }

        if '药品编码' in df.columns:
            result["duplicate_codes"] = df['药品编码'].duplicated().sum()

        return result

    def merge_discrepancy(self, stock_df: pd.DataFrame, check_df: pd.DataFrame) -> pd.DataFrame:
        """
        计算账实差异

        通过药品编码关联进销存和盘点数据，计算差异数量

        Args:
            stock_df: 进销存DataFrame
            check_df: 盘点DataFrame

        Returns:
            差异DataFrame，包含：药品编码、名称、账面数量、实盘数量、差异数量、科室（若无科室列则为空）
        """
        # 按药品编码汇总账面数量（同一药品可能有多个批次）
        agg_dict = {
            '名称': 'first',
            '账面数量': 'sum'
        }
        if '科室' in stock_df.columns:
            agg_dict['科室'] = 'first'

        stock_agg = stock_df.groupby('药品编码').agg(agg_dict).reset_index()

        # 按药品编码汇总实盘数量
        check_agg = check_df.groupby('药品编码').agg({
            '实盘数量': 'sum'
        }).reset_index()

        # 合并数据
        merged = stock_agg.merge(check_agg, on='药品编码', how='left')

        # 填充未盘点的药品（实盘数量为0）
        merged['实盘数量'] = merged['实盘数量'].fillna(0)

        # 计算差异数量（账面 - 实盘，正数表示缺失）
        merged['差异数量'] = merged['账面数量'] - merged['实盘数量']

        # 只保留有差异的记录
        discrepancy = merged[merged['差异数量'] != 0].copy()

        # 重新排列列顺序（仅包含存在的列）
        cols = ['药品编码', '名称', '账面数量', '实盘数量', '差异数量']
        if '科室' in discrepancy.columns:
            cols.append('科室')
        discrepancy = discrepancy[cols]

        return discrepancy

    def load_excel(self, file_path: str, sheet_name: Optional[str] = None) -> pd.DataFrame:
        """
        从Excel文件加载数据

        Args:
            file_path: Excel文件路径
            sheet_name: 工作表名称，默认为第一个工作表

        Returns:
            DataFrame

        Raises:
            DataValidationError: 当文件路径无效或数据格式错误时
        """
        file_path = Path(file_path)

        # 验证文件路径
        is_valid, error_msg = self.validate_file_path(str(file_path), "Excel文件")
        if not is_valid:
            raise DataValidationError(error_msg)

        try:
            if sheet_name:
                df = pd.read_excel(file_path, sheet_name=sheet_name)
            else:
                df = pd.read_excel(file_path)
        except Exception as e:
            raise DataValidationError(
                f"Excel文件读取失败: {file_path}, 错误: {str(e)}",
                suggestions=["检查Excel文件是否损坏", "确认文件格式是否为有效的Excel文件(.xlsx/.xls)"]
            )

        return df
