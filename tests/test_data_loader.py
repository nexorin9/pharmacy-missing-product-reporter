"""
data_loader 模块单元测试
"""

import pytest
import pandas as pd
from pathlib import Path
import tempfile
import os
import sys

# 将 src 目录添加到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.data_loader import StockDataLoader, DataValidationError


class TestStockDataLoader:
    """StockDataLoader 测试类"""

    @pytest.fixture
    def loader(self):
        """创建加载器实例"""
        return StockDataLoader(data_dir="data")

    @pytest.fixture
    def temp_csv(self):
        """创建临时 CSV 文件"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write("药品编码,名称,规格,单位,批次,账面数量\n")
            f.write("YP001,阿莫西林胶囊,0.25g*12粒,盒,20240101,100\n")
            f.write("YP002,布洛芬混悬液,100ml,瓶,20240102,50\n")
            temp_path = f.name
        yield temp_path
        # 清理
        if os.path.exists(temp_path):
            os.unlink(temp_path)

    @pytest.fixture
    def temp_check_csv(self):
        """创建临时盘点 CSV 文件"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write("盘点日期,药品编码,实盘数量\n")
            f.write("2024-01-15,YP001,95\n")
            f.write("2024-01-15,YP002,48\n")
            temp_path = f.name
        yield temp_path
        # 清理
        if os.path.exists(temp_path):
            os.unlink(temp_path)

    @pytest.fixture
    def temp_discrepancy_csv(self):
        """创建临时差异 CSV 文件"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write("药品编码,名称,账面数量,实盘数量,差异数量,科室\n")
            f.write("YP001,阿莫西林胶囊,100,95,5,门诊药房\n")
            f.write("YP002,布洛芬混悬液,50,48,2,门诊药房\n")
            temp_path = f.name
        yield temp_path
        # 清理
        if os.path.exists(temp_path):
            os.unlink(temp_path)

    # ===== validate_file_path 测试 =====

    def test_validate_file_path_valid(self, loader, temp_csv):
        """测试有效文件路径验证"""
        is_valid, error_msg = loader.validate_file_path(temp_csv, "测试文件")
        assert is_valid is True
        assert error_msg == ""

    def test_validate_file_path_nonexistent(self, loader):
        """测试不存在文件"""
        is_valid, error_msg = loader.validate_file_path("nonexistent_file.csv", "测试文件")
        assert is_valid is False
        assert "不存在" in error_msg

    def test_validate_file_path_empty_string(self, loader):
        """测试空路径"""
        is_valid, error_msg = loader.validate_file_path("", "测试文件")
        assert is_valid is False
        assert "不能为空" in error_msg

    def test_validate_file_path_directory(self, loader):
        """测试路径是目录而非文件"""
        is_valid, error_msg = loader.validate_file_path("data", "测试文件")
        assert is_valid is False
        assert "目录" in error_msg

    def test_validate_file_path_unsupported_extension(self, loader):
        """测试不支持的文件扩展名"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            temp_path = f.name
        try:
            is_valid, error_msg = loader.validate_file_path(temp_path, "测试文件")
            assert is_valid is False
            assert "不受支持" in error_msg
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    def test_validate_file_path_empty_file(self, loader):
        """测试空文件"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            temp_path = f.name
        try:
            is_valid, error_msg = loader.validate_file_path(temp_path, "测试文件")
            assert is_valid is False
            assert "空文件" in error_msg
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    # ===== validate_columns 测试 =====

    def test_validate_columns_success(self, loader):
        """测试有效列验证"""
        df = pd.DataFrame({
            '药品编码': ['YP001'],
            '名称': ['测试药品']
        })
        required = ['药品编码', '名称']
        is_valid, missing = loader.validate_columns(df, required, "测试数据")
        assert is_valid is True
        assert missing == []

    def test_validate_columns_missing(self, loader):
        """测试缺失列"""
        df = pd.DataFrame({
            '药品编码': ['YP001']
        })
        required = ['药品编码', '名称', '规格']
        is_valid, missing = loader.validate_columns(df, required, "测试数据")
        assert is_valid is False
        assert '名称' in missing
        assert '规格' in missing

    # ===== handle_missing_values 测试 =====

    def test_handle_missing_values_report_strategy(self, loader):
        """测试 report 策略（默认，不修改数据）"""
        df = pd.DataFrame({
            '药品编码': ['YP001', 'YP002'],
            '名称': ['药品A', None]
        })
        result = loader.handle_missing_values(df, strategy="report")
        assert result.loc[1, '名称'] is None or result.loc[1, '名称'] == ''

    def test_handle_missing_values_drop_strategy(self, loader):
        """测试 drop 策略"""
        df = pd.DataFrame({
            '药品编码': ['YP001', 'YP002'],
            '名称': ['药品A', None]
        })
        result = loader.handle_missing_values(df, strategy="drop")
        assert len(result) == 1

    def test_handle_missing_values_fill_zero_strategy(self, loader):
        """测试 fill_zero 策略"""
        df = pd.DataFrame({
            '药品编码': ['YP001', 'YP002'],
            '账面数量': [100, None]
        })
        result = loader.handle_missing_values(df, strategy="fill_zero")
        assert result.loc[1, '账面数量'] == 0

    def test_handle_missing_values_fill_empty_strategy(self, loader):
        """测试 fill_empty 策略"""
        df = pd.DataFrame({
            '药品编码': ['YP001', 'YP002'],
            '名称': ['药品A', None]
        })
        result = loader.handle_missing_values(df, strategy="fill_empty")
        assert result.loc[1, '名称'] == ''

    def test_handle_missing_values_invalid_strategy_with_nulls(self, loader):
        """测试无效策略（当数据有缺失值时）"""
        df = pd.DataFrame({'药品编码': ['YP001'], '名称': [None]})
        with pytest.raises(DataValidationError) as exc_info:
            loader.handle_missing_values(df, strategy="invalid")
        assert "未知的缺失值处理策略" in str(exc_info.value)

    # ===== validate_data 测试 =====

    def test_validate_data_empty_dataframe(self, loader):
        """测试空 DataFrame 验证"""
        df = pd.DataFrame()
        result = loader.validate_data(df, "测试数据")
        assert result['total_rows'] == 0
        assert result['duplicate_codes'] == 0

    def test_validate_data_with_duplicates(self, loader):
        """测试有重复药品编码的数据"""
        df = pd.DataFrame({
            '药品编码': ['YP001', 'YP001', 'YP002'],
            '名称': ['药品A', '药品A', '药品B']
        })
        result = loader.validate_data(df, "测试数据")
        assert result['duplicate_codes'] == 1

    # ===== load_stock 测试 =====

    def test_load_stock_default_path(self, loader):
        """测试加载默认进销存文件"""
        df = loader.load_stock()
        assert not df.empty
        assert '药品编码' in df.columns
        assert '名称' in df.columns

    def test_load_stock_custom_path(self, loader, temp_csv):
        """测试加载自定义路径进销存文件"""
        df = loader.load_stock(temp_csv)
        assert not df.empty
        assert len(df) == 2
        assert df.loc[0, '药品编码'] == 'YP001'

    def test_load_stock_file_not_found(self, loader):
        """测试加载不存在的文件"""
        with pytest.raises(DataValidationError) as exc_info:
            loader.load_stock("nonexistent.csv")
        assert "不存在" in str(exc_info.value)

    def test_load_stock_missing_columns(self, loader, temp_csv):
        """测试缺少必需列的文件"""
        # 创建一个缺少"批次"列的文件
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write("药品编码,名称,规格,单位,账面数量\n")
            f.write("YP001,阿莫西林胶囊,0.25g*12粒,盒,100\n")
            temp_path = f.name
        try:
            with pytest.raises(DataValidationError) as exc_info:
                loader.load_stock(temp_path)
            assert "缺少必要字段" in str(exc_info.value)
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    # ===== load_check 测试 =====

    def test_load_check_default_path(self, loader):
        """测试加载默认盘点文件"""
        df = loader.load_check()
        assert not df.empty
        assert '药品编码' in df.columns

    def test_load_check_custom_path(self, loader, temp_check_csv):
        """测试加载自定义路径盘点文件"""
        df = loader.load_check(temp_check_csv)
        assert not df.empty
        assert len(df) == 2

    # ===== load_discrepancy 测试 =====

    def test_load_discrepancy_default_path(self, loader):
        """测试加载默认差异文件"""
        df = loader.load_discrepancy()
        assert not df.empty
        assert '药品编码' in df.columns
        assert '差异数量' in df.columns

    def test_load_discrepancy_custom_path(self, loader, temp_discrepancy_csv):
        """测试加载自定义路径差异文件"""
        df = loader.load_discrepancy(temp_discrepancy_csv)
        assert not df.empty
        assert len(df) == 2

    # ===== process_discrepancy_file 测试 =====

    def test_process_discrepancy_file_csv(self, loader, temp_discrepancy_csv):
        """测试处理 CSV 差异文件"""
        df = loader.process_discrepancy_file(temp_discrepancy_csv)
        assert not df.empty
        # 验证差异数量取绝对值
        assert df['差异数量'].min() >= 0

    # ===== merge_discrepancy 测试 =====

    def test_merge_discrepancy_basic(self, loader, temp_csv, temp_check_csv):
        """测试合并计算差异"""
        stock_df = loader.load_stock(temp_csv)
        check_df = loader.load_check(temp_check_csv)

        # 为 stock_df 添加科室列
        stock_df['科室'] = '门诊药房'

        discrepancy = loader.merge_discrepancy(stock_df, check_df)

        assert not discrepancy.empty
        assert '差异数量' in discrepancy.columns
        # 验证差异计算正确：YP001: 账面100 - 实盘95 = 差异5
        yp001_row = discrepancy[discrepancy['药品编码'] == 'YP001']
        assert len(yp001_row) == 1
        assert yp001_row.iloc[0]['差异数量'] == 5

    def test_merge_discrepancy_empty_check(self, loader, temp_csv):
        """测试未盘点的情况（实盘数量为0）"""
        stock_df = loader.load_stock(temp_csv)
        stock_df['科室'] = '门诊药房'

        # 创建空的盘点 DataFrame
        check_df = pd.DataFrame(columns=['盘点日期', '药品编码', '实盘数量'])

        discrepancy = loader.merge_discrepancy(stock_df, check_df)

        # 所有药品都应该是差异（因为没有盘点）
        assert len(discrepancy) == len(stock_df)

    def test_merge_discrepancy_no_discrepancy(self, loader):
        """测试无差异情况"""
        stock_df = pd.DataFrame({
            '药品编码': ['YP001'],
            '名称': ['药品A'],
            '账面数量': [100],
            '科室': ['门诊药房']
        })
        check_df = pd.DataFrame({
            '药品编码': ['YP001'],
            '实盘数量': [100]
        })

        discrepancy = loader.merge_discrepancy(stock_df, check_df)

        # 无差异记录应该被过滤掉
        assert discrepancy.empty

    # ===== validate_data 测试 =====

    def test_validate_data_normal(self, loader, temp_discrepancy_csv):
        """测试正常数据验证"""
        df = loader.load_discrepancy(temp_discrepancy_csv)
        result = loader.validate_data(df, "差异数据")

        assert result['total_rows'] == 2
        assert result['duplicate_codes'] == 0

    # ===== handle_missing_values 无缺失值情况 =====

    def test_handle_missing_values_no_missing(self, loader):
        """测试没有缺失值的情况"""
        df = pd.DataFrame({
            '药品编码': ['YP001', 'YP002'],
            '名称': ['药品A', '药品B'],
            '账面数量': [100, 50]
        })
        result = loader.handle_missing_values(df, strategy="drop")
        assert len(result) == 2
