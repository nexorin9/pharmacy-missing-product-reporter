"""
日志模块
提供统一的日志记录功能，支持 verbose 模式控制
"""

import logging
import sys
from pathlib import Path
from typing import Optional


# 全局 logger 实例
_logger: Optional[logging.Logger] = None
_verbose: bool = False


def get_logger(
    name: str = "pharmacy-reporter",
    verbose: bool = False,
    log_file: Optional[str] = None
) -> logging.Logger:
    """
    获取配置好的 logger 实例

    Args:
        name: logger 名称
        verbose: 是否启用 verbose 模式（详细输出）
        log_file: 日志文件路径（可选）

    Returns:
        配置好的 Logger 实例
    """
    global _logger, _verbose

    # 如果已存在 logger 且 verbose 模式未变化，直接返回
    if _logger is not None and _verbose == verbose:
        return _logger

    _verbose = verbose

    # 创建 logger
    logger = logging.getLogger(name)

    # 清除已有的 handlers（避免重复）
    logger.handlers.clear()

    # 设置日志级别
    if verbose:
        logger.setLevel(logging.DEBUG)
    else:
        logger.setLevel(logging.INFO)

    # 创建 formatter
    if verbose:
        # 详细格式（包含文件名、行号等）
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
    else:
        # 简洁格式
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%H:%M:%S'
        )

    # Console handler（输出到 stdout）
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.DEBUG if verbose else logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # File handler（如果指定了日志文件）
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    # 避免日志传播到 root logger
    logger.propagate = False

    _logger = logger
    return logger


def set_verbose(verbose: bool):
    """设置全局 verbose 模式"""
    global _verbose, _logger
    _verbose = verbose
    if _logger:
        if verbose:
            _logger.setLevel(logging.DEBUG)
            for handler in _logger.handlers:
                handler.setLevel(logging.DEBUG)
        else:
            _logger.setLevel(logging.INFO)
            for handler in _logger.handlers:
                handler.setLevel(logging.INFO)


def get_verbose() -> bool:
    """获取当前 verbose 模式状态"""
    return _verbose


# 日志辅助函数（简化常用日志操作）

def log_debug(message: str):
    """记录 DEBUG 级别日志"""
    if _logger:
        _logger.debug(message)


def log_info(message: str):
    """记录 INFO 级别日志"""
    if _logger:
        _logger.info(message)


def log_warning(message: str):
    """记录 WARNING 级别日志"""
    if _logger:
        _logger.warning(message)


def log_error(message: str):
    """记录 ERROR 级别日志"""
    if _logger:
        _logger.error(message)


def log_section(title: str):
    """记录一个分隔区块（用于日志分段）"""
    if _logger:
        if _verbose:
            _logger.info("")
            _logger.info("=" * 60)
            _logger.info(f"  {title}")
            _logger.info("=" * 60)
        else:
            _logger.info(f"[{title}]")


def log_step(step: str, detail: str = ""):
    """记录步骤（简洁格式）"""
    if _logger:
        if detail:
            _logger.info(f"-> {step}: {detail}")
        else:
            _logger.info(f"-> {step}")
