"""
缓存模块 - 提供寻药启事缓存功能
使用 JSON 文件存储已生成的缓存，避免重复调用 LLM API
"""

import os
import json
import hashlib
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime


class FileCache:
    """基于 JSON 文件的缓存实现"""

    def __init__(self, cache_dir: str = ".cache"):
        """
        初始化缓存

        Args:
            cache_dir: 缓存目录路径
        """
        self.cache_dir = Path(cache_dir)
        self._ensure_cache_dir()

    def _ensure_cache_dir(self):
        """确保缓存目录存在"""
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _get_cache_key(self, drug_code: str, style: str) -> str:
        """
        生成缓存键

        Args:
            drug_code: 药品编码
            style: 风格

        Returns:
            缓存键（MD5 哈希）
        """
        key_string = f"{drug_code}:{style}"
        return hashlib.md5(key_string.encode('utf-8')).hexdigest()

    def _get_cache_file_path(self, cache_key: str) -> Path:
        """
        获取缓存文件路径

        Args:
            cache_key: 缓存键

        Returns:
            缓存文件路径
        """
        return self.cache_dir / f"{cache_key}.json"

    def get_cached_notice(self, drug_code: str, style: str) -> Optional[Dict[str, Any]]:
        """
        获取缓存的寻药启事

        Args:
            drug_code: 药品编码
            style: 风格

        Returns:
            缓存的寻药启事数据，如果未命中返回 None
        """
        cache_key = self._get_cache_key(drug_code, style)
        cache_file = self._get_cache_file_path(cache_key)

        if not cache_file.exists():
            return None

        try:
            with open(cache_file, "r", encoding="utf-8") as f:
                cached_data = json.load(f)

            # 检查缓存是否过期（默认7天）
            cached_at = datetime.fromisoformat(cached_data.get("cached_at", "2000-01-01"))
            days_since_cached = (datetime.now() - cached_at).days

            if days_since_cached > 7:
                # 缓存过期，删除并返回 None
                cache_file.unlink()
                return None

            return cached_data.get("notice")
        except (json.JSONDecodeError, ValueError, KeyError) as e:
            # 缓存文件损坏，删除并返回 None
            if cache_file.exists():
                cache_file.unlink()
            return None

    def set_cached_notice(
        self,
        drug_code: str,
        style: str,
        notice_data: Dict[str, Any]
    ) -> bool:
        """
        缓存寻药启事

        Args:
            drug_code: 药品编码
            style: 风格
            notice_data: 寻药启事数据

        Returns:
            是否成功缓存
        """
        cache_key = self._get_cache_key(drug_code, style)
        cache_file = self._get_cache_file_path(cache_key)

        try:
            cache_content = {
                "drug_code": drug_code,
                "style": style,
                "cached_at": datetime.now().isoformat(),
                "notice": notice_data
            }

            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(cache_content, f, ensure_ascii=False, indent=2)

            return True
        except (IOError, OSError):
            return False

    def clear_cache(self) -> int:
        """
        清空所有缓存

        Returns:
            删除的缓存文件数量
        """
        count = 0
        for cache_file in self.cache_dir.glob("*.json"):
            try:
                cache_file.unlink()
                count += 1
            except OSError:
                pass
        return count

    def get_cache_stats(self) -> Dict[str, Any]:
        """
        获取缓存统计信息

        Returns:
            缓存统计字典
        """
        cache_files = list(self.cache_dir.glob("*.json"))
        total_size = sum(f.stat().st_size for f in cache_files)

        # 统计各风格缓存数量
        style_counts = {}
        for cache_file in cache_files:
            try:
                with open(cache_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    style = data.get("style", "unknown")
                    style_counts[style] = style_counts.get(style, 0) + 1
            except (json.JSONDecodeError, KeyError):
                style_counts["invalid"] = style_counts.get("invalid", 0) + 1

        return {
            "total_files": len(cache_files),
            "total_size_bytes": total_size,
            "style_counts": style_counts
        }


# 全局缓存实例（延迟初始化）
_global_cache: Optional[FileCache] = None


def get_cache(cache_dir: str = ".cache") -> FileCache:
    """
    获取全局缓存实例

    Args:
        cache_dir: 缓存目录路径

    Returns:
        FileCache 实例
    """
    global _global_cache
    if _global_cache is None:
        _global_cache = FileCache(cache_dir=cache_dir)
    return _global_cache