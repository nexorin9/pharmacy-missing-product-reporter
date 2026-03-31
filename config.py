"""
配置管理模块
支持 .env 文件和 config.yaml 两种配置方式
"""

import os
from pathlib import Path
from typing import Optional, Dict, Any
from dataclasses import dataclass, field


# 尝试导入 yaml（可选依赖）
try:
    import yaml
    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False


@dataclass
class Config:
    """配置管理类"""

    # API 配置
    api_key: Optional[str] = None
    model: str = "claude-sonnet-4-20250514"

    # 寻药启事默认配置
    default_style: str = "news"
    default_top_n: int = 10

    # 输出配置
    default_output_dir: str = "output"
    default_format: str = "both"

    # 并发配置
    default_concurrency: int = 5

    # 缓存配置
    cache_enabled: bool = True
    cache_dir: str = ".cache"

    # 日志配置
    verbose: bool = False
    log_dir: str = "logs"

    # 数据配置
    default_data_dir: str = "data"

    # _internal
    _config_file_path: Optional[str] = field(default=None, repr=False)

    @classmethod
    def load(cls, config_file: Optional[str] = None) -> "Config":
        """
        加载配置（支持 .env 和 config.yaml）

        优先级（从高到低）：
        1. 环境变量
        2. .env 文件
        3. config.yaml 文件
        4. 代码默认值

        Args:
            config_file: config.yaml 文件路径（可选）

        Returns:
            Config 实例
        """
        config = cls()

        # 确定配置文件路径
        if config_file:
            config._config_file_path = config_file
        else:
            # 自动查找 config.yaml
            project_root = Path(__file__).parent
            default_config = project_root / "config.yaml"
            if default_config.exists():
                config._config_file_path = str(default_config)

        # 1. 先从 config.yaml 加载
        if config._config_file_path and os.path.exists(config._config_file_path):
            if not YAML_AVAILABLE:
                raise ImportError(
                    "需要 pyyaml 包来读取 config.yaml，请安装：pip install pyyaml"
                )
            config._load_from_yaml(config._config_file_path)

        # 2. 再从 .env 文件加载（会覆盖 yaml 配置）
        config._load_from_env()

        # 3. 最后从环境变量加载（最高优先级）
        config._apply_env_overrides()

        return config

    def _load_from_yaml(self, config_file: str):
        """从 config.yaml 加载配置"""
        try:
            with open(config_file, "r", encoding="utf-8") as f:
                yaml_config = yaml.safe_load(f) or {}

            # API 配置
            if "api" in yaml_config:
                api_conf = yaml_config["api"]
                if "key" in api_conf and not self.api_key:
                    self.api_key = api_conf["key"]
                if "model" in api_conf:
                    self.model = api_conf["model"]

            # 寻药启事配置
            if "notice" in yaml_config:
                notice_conf = yaml_config["notice"]
                if "default_style" in notice_conf:
                    self.default_style = notice_conf["default_style"]
                if "default_top_n" in notice_conf:
                    self.default_top_n = notice_conf["default_top_n"]

            # 输出配置
            if "output" in yaml_config:
                output_conf = yaml_config["output"]
                if "default_dir" in output_conf:
                    self.default_output_dir = output_conf["default_dir"]
                if "default_format" in output_conf:
                    self.default_format = output_conf["default_format"]

            # 并发配置
            if "concurrency" in yaml_config:
                self.default_concurrency = yaml_config["concurrency"]

            # 缓存配置
            if "cache" in yaml_config:
                cache_conf = yaml_config["cache"]
                if "enabled" in cache_conf:
                    self.cache_enabled = cache_conf["enabled"]
                if "dir" in cache_conf:
                    self.cache_dir = cache_conf["dir"]

            # 日志配置
            if "logging" in yaml_config:
                log_conf = yaml_config["logging"]
                if "verbose" in log_conf:
                    self.verbose = log_conf["verbose"]
                if "dir" in log_conf:
                    self.log_dir = log_conf["dir"]

            # 数据配置
            if "data" in yaml_config:
                data_conf = yaml_config["data"]
                if "default_dir" in data_conf:
                    self.default_data_dir = data_conf["default_dir"]

        except Exception as e:
            # 配置加载失败不影响主流程，使用默认值
            print(f"警告: 加载 config.yaml 失败: {e}")

    def _load_from_env(self):
        """从 .env 文件加载配置（通过 python-dotenv）"""
        # 查找 .env 文件
        project_root = Path(__file__).parent
        env_file = project_root / ".env"

        if env_file.exists():
            try:
                from dotenv import load_dotenv
                load_dotenv(env_file)
            except ImportError:
                pass  # python-dotenv 已安装但加载失败，静默处理

    def _apply_env_overrides(self):
        """应用环境变量覆盖"""
        # API 配置
        env_api_key = os.environ.get("ANTHROPIC_API_KEY")
        if env_api_key:
            self.api_key = env_api_key

        env_model = os.environ.get("PHARMACY_MODEL")
        if env_model:
            self.model = env_model

        # 寻药启事配置
        env_style = os.environ.get("PHARMACY_DEFAULT_STYLE")
        if env_style:
            self.default_style = env_style

        env_top_n = os.environ.get("PHARMACY_DEFAULT_TOP_N")
        if env_top_n:
            try:
                self.default_top_n = int(env_top_n)
            except ValueError:
                pass

        # 输出配置
        env_output_dir = os.environ.get("PHARMACY_OUTPUT_DIR")
        if env_output_dir:
            self.default_output_dir = env_output_dir

        env_format = os.environ.get("PHARMACY_DEFAULT_FORMAT")
        if env_format:
            self.default_format = env_format

        # 并发配置
        env_concurrency = os.environ.get("PHARMACY_CONCURRENCY")
        if env_concurrency:
            try:
                self.default_concurrency = int(env_concurrency)
            except ValueError:
                pass

        # 缓存配置
        env_cache = os.environ.get("PHARMACY_CACHE_ENABLED")
        if env_cache:
            self.cache_enabled = env_cache.lower() in ("true", "1", "yes")

        env_cache_dir = os.environ.get("PHARMACY_CACHE_DIR")
        if env_cache_dir:
            self.cache_dir = env_cache_dir

        # 日志配置
        env_verbose = os.environ.get("PHARMACY_VERBOSE")
        if env_verbose:
            self.verbose = env_verbose.lower() in ("true", "1", "yes")

        env_log_dir = os.environ.get("PHARMACY_LOG_DIR")
        if env_log_dir:
            self.log_dir = env_log_dir

        # 数据配置
        env_data_dir = os.environ.get("PHARMACY_DATA_DIR")
        if env_data_dir:
            self.default_data_dir = env_data_dir

    def get_api_key(self) -> Optional[str]:
        """获取 API 密钥"""
        return self.api_key

    def load_api_key(self, cli_key: Optional[str] = None) -> Optional[str]:
        """
        加载 API 密钥（支持多种配置方式）

        优先级（从高到低）：
        1. 命令行参数（cli_key）
        2. 环境变量 ANTHROPIC_API_KEY
        3. .env 文件中的 ANTHROPIC_API_KEY
        4. config.yaml 中的 api.key
        5. None（未配置）

        Args:
            cli_key: 命令行传入的 API 密钥（最高优先级）

        Returns:
            API 密钥字符串，或 None（未配置）
        """
        # 1. 命令行参数最高优先级
        if cli_key:
            self.api_key = cli_key
            return self.api_key

        # 2. 环境变量
        env_key = os.environ.get("ANTHROPIC_API_KEY")
        if env_key:
            self.api_key = env_key
            return self.api_key

        # 3. .env 文件（通过 dotenv 已加载到环境变量）
        # dotenv 加载的值已经在上一步被读取

        # 4. config.yaml 中的配置
        # 已经在 load() 时加载到 self.api_key

        return self.api_key

    def validate_api_key(self, api_key: Optional[str] = None) -> tuple[bool, str]:
        """
        验证 API 密钥格式

        Args:
            api_key: 要验证的密钥（默认为当前配置的密钥）

        Returns:
            (是否有效, 错误信息) 元组
        """
        key = api_key or self.api_key

        if not key:
            return False, "未配置 API 密钥"

        # 去除首尾空白
        key = key.strip()

        if not key:
            return False, "API 密钥为空"

        # 检查基本格式：sk- 开头或 bare key
        # Anthropic API 密钥通常是 sk-ant- 开头
        if not (key.startswith("sk-") or key.startswith("sk-ant-")):
            # 可能是 bare key（无前缀）
            if len(key) < 20:
                return False, f"API 密钥长度不足（期望至少20字符，实际 {len(key)} 字符）"

        # 检查是否包含明显无效字符
        invalid_chars = set(" \t\n\r")
        if any(c in invalid_chars for c in key):
            return False, "API 密钥包含空白字符"

        return True, ""

    def get_api_key_with_validation(self, cli_key: Optional[str] = None) -> tuple[Optional[str], str]:
        """
        获取 API 密钥并验证（一次性完成）

        Args:
            cli_key: 命令行传入的 API 密钥

        Returns:
            (API 密钥, 状态信息) 元组
            状态信息包含配置来源或错误提示
        """
        key = self.load_api_key(cli_key)

        if not key:
            return None, (
                "未找到 API 密钥。\n"
                "提示：请通过以下任一方式配置：\n"
                "  1. 命令行参数：--api-key sk-xxx\n"
                "  2. 环境变量：export ANTHROPIC_API_KEY=sk-xxx\n"
                "  3. .env 文件：ANTHROPIC_API_KEY=sk-xxx\n"
                "  4. config.yaml：api.key: sk-xxx"
            )

        valid, error_msg = self.validate_api_key(key)
        if not valid:
            return None, f"API 密钥无效：{error_msg}"

        # 返回密钥来源
        if cli_key:
            source = "命令行参数"
        elif os.environ.get("ANTHROPIC_API_KEY"):
            source = "环境变量 ANTHROPIC_API_KEY"
        else:
            source = "配置文件"

        return key, f"已从 {source} 加载 API 密钥"

    def get_model(self) -> str:
        """获取模型名称"""
        return self.model

    def get_default_style(self) -> str:
        """获取默认寻药启事风格"""
        return self.default_style

    def get_default_top_n(self) -> int:
        """获取默认 Top N 数量"""
        return self.default_top_n

    def get_default_output_dir(self) -> str:
        """获取默认输出目录"""
        return self.default_output_dir

    def get_default_format(self) -> str:
        """获取默认输出格式"""
        return self.default_format

    def get_default_concurrency(self) -> int:
        """获取默认并发数"""
        return self.default_concurrency

    def is_cache_enabled(self) -> bool:
        """是否启用缓存"""
        return self.cache_enabled

    def get_cache_dir(self) -> str:
        """获取缓存目录"""
        return self.cache_dir

    def is_verbose(self) -> bool:
        """是否verbose模式"""
        return self.verbose

    def get_log_dir(self) -> str:
        """获取日志目录"""
        return self.log_dir

    def get_default_data_dir(self) -> str:
        """获取默认数据目录"""
        return self.default_data_dir

    def to_dict(self) -> Dict[str, Any]:
        """导出配置为字典"""
        return {
            "api_key": self.api_key,
            "model": self.model,
            "default_style": self.default_style,
            "default_top_n": self.default_top_n,
            "default_output_dir": self.default_output_dir,
            "default_format": self.default_format,
            "default_concurrency": self.default_concurrency,
            "cache_enabled": self.cache_enabled,
            "cache_dir": self.cache_dir,
            "verbose": self.verbose,
            "log_dir": self.log_dir,
            "default_data_dir": self.default_data_dir,
        }

    def __repr__(self) -> str:
        # 不显示敏感信息
        safe_config = self.to_dict()
        if safe_config.get("api_key"):
            safe_config["api_key"] = "***" + safe_config["api_key"][-4:] if len(safe_config["api_key"]) > 4 else "***"
        return f"Config({safe_config})"


# 全局默认配置实例（延迟加载）
_default_config: Optional[Config] = None


def get_config(config_file: Optional[str] = None) -> Config:
    """
    获取全局配置实例（单例模式）

    Args:
        config_file: config.yaml 文件路径

    Returns:
        Config 实例
    """
    global _default_config
    if _default_config is None:
        _default_config = Config.load(config_file)
    return _default_config


def reload_config(config_file: Optional[str] = None) -> Config:
    """
    重新加载配置

    Args:
        config_file: config.yaml 文件路径

    Returns:
        新的 Config 实例
    """
    global _default_config
    _default_config = Config.load(config_file)
    return _default_config
