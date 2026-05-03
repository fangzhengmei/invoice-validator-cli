"""
文件读取模块 - 支持 CSV 和 JSON 格式
"""

import csv
import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from .validator import Invoice, ValidationError, ErrorType


class FileReadError(Exception):
    pass


def read_file(file_path: str) -> List[Invoice]:
    path = Path(file_path)
    
    if not path.exists():
        raise FileReadError(f"文件不存在: {file_path}")
    
    suffix = path.suffix.lower()
    
    if suffix == ".csv":
        return read_csv(file_path)
    elif suffix == ".json":
        return read_json(file_path)
    else:
        raise FileReadError(f"不支持的文件格式: {suffix}. 支持的格式: .csv, .json")


def read_csv(file_path: str) -> List[Invoice]:
    invoices: List[Invoice] = []
    
    try:
        with open(file_path, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            
            for row_num, row in enumerate(reader, start=2):
                invoice = Invoice.from_dict(row, row_index=row_num)
                invoices.append(invoice)
    
    except UnicodeDecodeError:
        try:
            with open(file_path, "r", encoding="gbk") as f:
                reader = csv.DictReader(f)
                
                for row_num, row in enumerate(reader, start=2):
                    invoice = Invoice.from_dict(row, row_index=row_num)
                    invoices.append(invoice)
        except Exception as e:
            raise FileReadError(f"读取 CSV 文件失败: {str(e)}")
    
    except Exception as e:
        raise FileReadError(f"读取 CSV 文件失败: {str(e)}")
    
    return invoices


def read_json(file_path: str) -> List[Invoice]:
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        invoices: List[Invoice] = []
        
        if isinstance(data, list):
            for index, item in enumerate(data):
                invoice = Invoice.from_dict(item, row_index=index + 1)
                invoices.append(invoice)
        elif isinstance(data, dict):
            if "invoices" in data and isinstance(data["invoices"], list):
                for index, item in enumerate(data["invoices"]):
                    invoice = Invoice.from_dict(item, row_index=index + 1)
                    invoices.append(invoice)
            else:
                invoice = Invoice.from_dict(data, row_index=1)
                invoices.append(invoice)
        else:
            raise FileReadError(f"JSON 文件格式无效，期望数组或对象")
        
        return invoices
    
    except json.JSONDecodeError as e:
        raise FileReadError(f"JSON 解析错误: {str(e)}")
    except Exception as e:
        raise FileReadError(f"读取 JSON 文件失败: {str(e)}")


def validate_required_fields(data: Dict[str, Any], required_fields: List[str], row_index: int = 0) -> List[ValidationError]:
    errors: List[ValidationError] = []
    
    for field in required_fields:
        if field not in data or data[field] is None or (isinstance(data[field], str) and not data[field].strip()):
            errors.append(ValidationError(
                error_type=ErrorType.MISSING_REQUIRED_FIELD,
                message=f"缺少必填字段: {field}",
                row_index=row_index,
            ))
    
    return errors
