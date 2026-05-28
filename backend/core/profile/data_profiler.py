"""
Crystal Ball — 数据统计 Profile

纯 Python 统计分析，不依赖 LLM。
从表格数据中提取：列类型、基本统计、时间趋势、分布特征。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class ColumnStats:
    """单列统计"""
    name: str
    dtype: str                 # numeric / datetime / categorical / text
    count: int = 0
    missing: int = 0
    unique: int = 0
    # 数值型
    min_val: Optional[float] = None
    max_val: Optional[float] = None
    mean: Optional[float] = None
    median: Optional[float] = None
    std: Optional[float] = None
    # 分类型
    top_values: List[Tuple[str, int]] = field(default_factory=list)  # [(value, count)]
    # 时间型
    time_min: Optional[str] = None
    time_max: Optional[str] = None
    time_granularity: Optional[str] = None  # daily / weekly / monthly / yearly

    def to_dict(self) -> Dict[str, Any]:
        d: Dict[str, Any] = {
            "name": self.name,
            "dtype": self.dtype,
            "count": self.count,
            "missing": self.missing,
            "unique": self.unique,
        }
        if self.dtype == "numeric":
            d.update(min=self.min_val, max=self.max_val,
                     mean=round(self.mean, 2) if self.mean is not None else None,
                     median=self.median, std=round(self.std, 2) if self.std is not None else None)
        elif self.dtype == "datetime":
            d.update(time_min=self.time_min, time_max=self.time_max,
                     time_granularity=self.time_granularity)
        elif self.dtype == "categorical":
            d["top_values"] = [{"value": v, "count": c} for v, c in self.top_values[:10]]
        return d


@dataclass
class DataProfile:
    """完整数据 Profile"""
    filename: str
    row_count: int
    col_count: int
    columns: List[ColumnStats]
    time_column: Optional[str] = None        # 自动检测的时间列
    numeric_columns: List[str] = field(default_factory=list)
    categorical_columns: List[str] = field(default_factory=list)
    trends: List[Dict[str, Any]] = field(default_factory=list)  # 时间趋势摘要

    def to_dict(self) -> Dict[str, Any]:
        return {
            "filename": self.filename,
            "row_count": self.row_count,
            "col_count": self.col_count,
            "time_column": self.time_column,
            "numeric_columns": self.numeric_columns,
            "categorical_columns": self.categorical_columns,
            "columns": [c.to_dict() for c in self.columns],
            "trends": self.trends,
        }

    def to_summary_text(self) -> str:
        """生成适合作为 LLM 上下文的压缩文本摘要"""
        lines = [
            f"数据集: {self.filename}",
            f"规模: {self.row_count} 行 × {self.col_count} 列",
        ]
        if self.time_column:
            tc = next((c for c in self.columns if c.name == self.time_column), None)
            if tc:
                lines.append(f"时间范围: {tc.time_min} ~ {tc.time_max} ({tc.time_granularity})")

        lines.append("")
        lines.append("数值列摘要:")
        for c in self.columns:
            if c.dtype == "numeric":
                lines.append(f"  {c.name}: 均值={c.mean}, 范围=[{c.min_val}, {c.max_val}], 标准差={c.std}")

        if self.categorical_columns:
            lines.append("")
            lines.append("分类列摘要:")
            for c in self.columns:
                if c.dtype == "categorical" and c.top_values:
                    top3 = ", ".join(f"{v}({cnt})" for v, cnt in c.top_values[:3])
                    lines.append(f"  {c.name}: {c.unique}个取值, TOP3: {top3}")

        if self.trends:
            lines.append("")
            lines.append("时间趋势:")
            for t in self.trends:
                lines.append(f"  {t['column']}: {t['description']}")

        return "\n".join(lines)


# ────────────── 统计分析 ──────────────

DATE_PATTERNS = [
    (r"^\d{4}-\d{2}-\d{2}$", "%Y-%m-%d"),
    (r"^\d{4}/\d{2}/\d{2}$", "%Y/%m/%d"),
    (r"^\d{4}-\d{2}$", "%Y-%m"),
    (r"^\d{4}/\d{2}$", "%Y/%m"),
    (r"^\d{8}$", "%Y%m%d"),
]


def _try_parse_date(val: str) -> Optional[datetime]:
    """尝试解析日期字符串"""
    val = str(val).strip()
    for pattern, fmt in DATE_PATTERNS:
        if re.match(pattern, val):
            try:
                return datetime.strptime(val, fmt)
            except ValueError:
                continue
    return None


def _infer_column_type(values: List[Any]) -> str:
    """推断列类型：numeric / datetime / categorical / text"""
    non_null = [v for v in values if v is not None and str(v).strip() != ""]
    if not non_null:
        return "text"

    sample = non_null[:50]

    # 尝试数值
    num_count = 0
    for v in sample:
        try:
            float(str(v).replace(",", ""))
            num_count += 1
        except (ValueError, TypeError):
            pass
    if num_count / len(sample) > 0.8:
        return "numeric"

    # 尝试日期
    date_count = sum(1 for v in sample if _try_parse_date(str(v)) is not None)
    if date_count / len(sample) > 0.8:
        return "datetime"

    # 分类 vs 文本：唯一值比例低 = 分类
    unique_ratio = len(set(str(v) for v in non_null)) / len(non_null)
    if unique_ratio < 0.5 or len(set(str(v) for v in non_null)) <= 50:
        return "categorical"

    return "text"


def _to_float(v: Any) -> Optional[float]:
    try:
        return float(str(v).replace(",", ""))
    except (ValueError, TypeError):
        return None


def _compute_column_stats(name: str, values: List[Any], dtype: str) -> ColumnStats:
    """计算单列统计"""
    non_null = [v for v in values if v is not None and str(v).strip() != ""]
    stats = ColumnStats(
        name=name,
        dtype=dtype,
        count=len(values),
        missing=len(values) - len(non_null),
        unique=len(set(str(v) for v in non_null)),
    )

    if dtype == "numeric":
        nums = [x for v in non_null if (x := _to_float(v)) is not None]
        if nums:
            nums_sorted = sorted(nums)
            stats.min_val = nums_sorted[0]
            stats.max_val = nums_sorted[-1]
            stats.mean = sum(nums) / len(nums)
            mid = len(nums_sorted) // 2
            stats.median = nums_sorted[mid] if len(nums_sorted) % 2 else (nums_sorted[mid - 1] + nums_sorted[mid]) / 2
            if len(nums) > 1:
                variance = sum((x - stats.mean) ** 2 for x in nums) / (len(nums) - 1)
                stats.std = variance ** 0.5

    elif dtype == "datetime":
        dates = [d for v in non_null if (d := _try_parse_date(str(v))) is not None]
        if dates:
            dates_sorted = sorted(dates)
            stats.time_min = dates_sorted[0].strftime("%Y-%m-%d")
            stats.time_max = dates_sorted[-1].strftime("%Y-%m-%d")
            # 猜测粒度
            if len(dates_sorted) >= 2:
                gaps = [(dates_sorted[i + 1] - dates_sorted[i]).days for i in range(min(20, len(dates_sorted) - 1))]
                avg_gap = sum(gaps) / len(gaps) if gaps else 0
                if avg_gap <= 2:
                    stats.time_granularity = "daily"
                elif avg_gap <= 10:
                    stats.time_granularity = "weekly"
                elif avg_gap <= 45:
                    stats.time_granularity = "monthly"
                else:
                    stats.time_granularity = "yearly"

    elif dtype == "categorical":
        from collections import Counter
        counter = Counter(str(v) for v in non_null)
        stats.top_values = counter.most_common(10)

    return stats


def _detect_trends(rows: List[Dict[str, Any]], time_col: str, numeric_cols: List[str]) -> List[Dict[str, Any]]:
    """检测简单时间趋势（首尾对比 + 单调性）"""
    if not time_col or not numeric_cols or len(rows) < 3:
        return []

    # 按时间排序
    sorted_rows = sorted(rows, key=lambda r: str(r.get(time_col, "")))
    trends = []

    for col in numeric_cols[:5]:  # 最多分析 5 个数值列
        vals = [_to_float(r.get(col)) for r in sorted_rows]
        vals = [v for v in vals if v is not None]
        if len(vals) < 3:
            continue

        first_quarter = vals[:len(vals) // 4] or vals[:1]
        last_quarter = vals[-(len(vals) // 4):] or vals[-1:]
        avg_start = sum(first_quarter) / len(first_quarter)
        avg_end = sum(last_quarter) / len(last_quarter)

        if avg_start == 0:
            continue

        change_pct = (avg_end - avg_start) / abs(avg_start) * 100

        if abs(change_pct) < 3:
            desc = "基本持平"
        elif change_pct > 0:
            desc = f"整体上升 +{change_pct:.1f}%"
        else:
            desc = f"整体下降 {change_pct:.1f}%"

        trends.append({
            "column": col,
            "change_pct": round(change_pct, 1),
            "start_avg": round(avg_start, 2),
            "end_avg": round(avg_end, 2),
            "description": desc,
        })

    return trends


def build_data_profile(
    rows: List[Dict[str, Any]],
    filename: str = "upload",
) -> DataProfile:
    """
    从数据行构建完整的 DataProfile。

    Args:
        rows: [{col_name: value, ...}, ...]
        filename: 文件名

    Returns:
        DataProfile
    """
    if not rows:
        return DataProfile(filename=filename, row_count=0, col_count=0, columns=[])

    all_cols = list(rows[0].keys())
    col_values = {col: [r.get(col) for r in rows] for col in all_cols}

    # 推断类型
    col_types = {col: _infer_column_type(vals) for col, vals in col_values.items()}

    # 计算统计
    columns = [_compute_column_stats(col, col_values[col], col_types[col]) for col in all_cols]

    numeric_cols = [col for col, t in col_types.items() if t == "numeric"]
    categorical_cols = [col for col, t in col_types.items() if t == "categorical"]
    time_cols = [col for col, t in col_types.items() if t == "datetime"]
    time_column = time_cols[0] if time_cols else None

    # 趋势检测
    trends = _detect_trends(rows, time_column, numeric_cols) if time_column else []

    return DataProfile(
        filename=filename,
        row_count=len(rows),
        col_count=len(all_cols),
        columns=columns,
        time_column=time_column,
        numeric_columns=numeric_cols,
        categorical_columns=categorical_cols,
        trends=trends,
    )
