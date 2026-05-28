"""
Crystal Ball — 表格数据解析

支持 Excel (.xlsx/.xls) 和 CSV 文件的解析、预览、列分析。
"""

from __future__ import annotations

import csv
import io
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from ...utils.logger import get_logger

logger = get_logger("crystal_ball.data.table_parser")


@dataclass
class TableInfo:
    """解析后的表格元数据"""
    filename: str
    sheet_name: str = ""
    row_count: int = 0
    columns: List[Dict[str, str]] = field(default_factory=list)  # [{"name": ..., "dtype": ..., "sample": ...}]
    preview: List[Dict[str, Any]] = field(default_factory=list)   # 前 N 行


def parse_excel(file_path: str, sheet_name: Optional[str] = None, preview_rows: int = 10) -> TableInfo:
    """
    解析 Excel 文件。

    Args:
        file_path: 文件路径
        sheet_name: 工作表名（默认读第一个）
        preview_rows: 预览行数

    Returns:
        TableInfo
    """
    import openpyxl

    wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
    ws = wb[sheet_name] if sheet_name else wb.active
    actual_sheet = ws.title

    rows = list(ws.iter_rows(values_only=True))
    wb.close()

    if not rows:
        return TableInfo(filename=os.path.basename(file_path), sheet_name=actual_sheet)

    # 第一行作为列名
    headers = [str(h).strip() if h is not None else f"col_{i}" for i, h in enumerate(rows[0])]
    data_rows = rows[1:]

    # 列分析
    columns = []
    for i, header in enumerate(headers):
        samples = [str(r[i]) for r in data_rows[:5] if i < len(r) and r[i] is not None]
        dtype = _infer_dtype(data_rows, i)
        columns.append({
            "name": header,
            "dtype": dtype,
            "sample": ", ".join(samples[:3]),
        })

    # 预览数据
    preview = []
    for row in data_rows[:preview_rows]:
        record = {}
        for i, header in enumerate(headers):
            val = row[i] if i < len(row) else None
            record[header] = _serialize_value(val)
        preview.append(record)

    return TableInfo(
        filename=os.path.basename(file_path),
        sheet_name=actual_sheet,
        row_count=len(data_rows),
        columns=columns,
        preview=preview,
    )


def parse_csv(file_path: str, encoding: str = "utf-8", preview_rows: int = 10) -> TableInfo:
    """解析 CSV 文件（大文件友好：只读预览行 + 快速计数总行数）"""
    with open(file_path, "r", encoding=encoding, errors="replace") as f:
        # 嗅探分隔符
        sample = f.read(8192)
        f.seek(0)
        sniffer = csv.Sniffer()
        try:
            dialect = sniffer.sniff(sample)
        except csv.Error:
            dialect = csv.excel

        reader = csv.DictReader(f, dialect=dialect)
        headers = reader.fieldnames or []

        # 只读前 max(preview_rows, 50) 行用于预览和类型推断
        sample_count = max(preview_rows, 50)
        sample_rows = []
        row_count = 0
        for row in reader:
            row_count += 1
            if len(sample_rows) < sample_count:
                sample_rows.append(row)

    if not headers:
        return TableInfo(filename=os.path.basename(file_path))

    # 列分析
    columns = []
    for header in headers:
        samples = [str(row.get(header, "")) for row in sample_rows[:5]]
        dtype = _infer_dtype_from_strings(samples)
        columns.append({
            "name": header,
            "dtype": dtype,
            "sample": ", ".join(samples[:3]),
        })

    preview = sample_rows[:preview_rows]

    return TableInfo(
        filename=os.path.basename(file_path),
        row_count=row_count,
        columns=columns,
        preview=preview,
    )


def parse_file(file_path: str, **kwargs) -> TableInfo:
    """根据扩展名自动选择解析器"""
    ext = os.path.splitext(file_path)[1].lower()
    if ext in (".xlsx", ".xls"):
        return parse_excel(file_path, **kwargs)
    elif ext == ".csv":
        return parse_csv(file_path, **kwargs)
    else:
        raise ValueError(f"不支持的文件格式: {ext}（支持 .xlsx, .xls, .csv）")


def get_rows(file_path: str, max_rows: int = 10000) -> List[Dict[str, Any]]:
    """读取全部数据行（最多 max_rows 行）"""
    ext = os.path.splitext(file_path)[1].lower()

    if ext in (".xlsx", ".xls"):
        import openpyxl
        wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
        ws = wb.active
        rows_iter = ws.iter_rows(values_only=True)
        headers = [str(h).strip() if h is not None else f"col_{i}" for i, h in enumerate(next(rows_iter, ()))]
        data = []
        for row in rows_iter:
            if len(data) >= max_rows:
                break
            record = {}
            for i, h in enumerate(headers):
                record[h] = _serialize_value(row[i] if i < len(row) else None)
            data.append(record)
        wb.close()
        return data

    elif ext == ".csv":
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            reader = csv.DictReader(f)
            data = []
            for row in reader:
                if len(data) >= max_rows:
                    break
                data.append(dict(row))
            return data

    raise ValueError(f"不支持的文件格式: {ext}")


# ── 内部工具 ──

def _serialize_value(val: Any) -> Any:
    """确保值可 JSON 序列化"""
    if val is None:
        return None
    if isinstance(val, (int, float, bool, str)):
        return val
    return str(val)


def _infer_dtype(rows: list, col_idx: int) -> str:
    """从原始行推断列类型"""
    samples = [r[col_idx] for r in rows[:50] if col_idx < len(r) and r[col_idx] is not None]
    if not samples:
        return "string"

    int_count = sum(1 for s in samples if isinstance(s, (int,)))
    float_count = sum(1 for s in samples if isinstance(s, float))
    if int_count + float_count > len(samples) * 0.8:
        return "number"
    return "string"


def _infer_dtype_from_strings(samples: List[str]) -> str:
    """从字符串样本推断类型"""
    non_empty = [s for s in samples if s.strip()]
    if not non_empty:
        return "string"

    num_count = 0
    for s in non_empty:
        try:
            float(s.replace(",", ""))
            num_count += 1
        except ValueError:
            pass

    if num_count > len(non_empty) * 0.8:
        return "number"
    return "string"
