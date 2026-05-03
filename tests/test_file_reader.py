"""
测试文件读取模块
"""

import os
import tempfile
import json
import pytest
from decimal import Decimal
from invoice_validator.file_reader import (
    read_file,
    read_csv,
    read_json,
    FileReadError,
)


class TestReadFile:
    def test_read_file_unsupported_format(self):
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
            f.write(b"test")
            temp_path = f.name
        
        try:
            with pytest.raises(FileReadError) as exc_info:
                read_file(temp_path)
            assert "不支持的文件格式" in str(exc_info.value)
        finally:
            os.unlink(temp_path)

    def test_read_file_nonexistent(self):
        with pytest.raises(FileReadError) as exc_info:
            read_file("/nonexistent/path/file.csv")
        assert "文件不存在" in str(exc_info.value)


class TestReadCSV:
    def test_read_csv_basic(self):
        csv_content = """invoice_id,amount,tax_amount
INV001,1000.00,130.00
INV002,500.00,30.00
"""
        
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False, mode="w", encoding="utf-8") as f:
            f.write(csv_content)
            temp_path = f.name
        
        try:
            invoices = read_csv(temp_path)
            
            assert len(invoices) == 2
            assert invoices[0].invoice_id == "INV001"
            assert invoices[0].amount == Decimal("1000.00")
            assert invoices[0].tax_amount == Decimal("130.00")
            assert invoices[1].invoice_id == "INV002"
        finally:
            os.unlink(temp_path)

    def test_read_csv_with_all_fields(self):
        csv_content = """invoice_id,amount,tax_amount,tax_rate,total_amount
INV001,1000.00,130.00,0.13,1130.00
"""
        
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False, mode="w", encoding="utf-8") as f:
            f.write(csv_content)
            temp_path = f.name
        
        try:
            invoices = read_csv(temp_path)
            
            assert len(invoices) == 1
            assert invoices[0].tax_rate == Decimal("0.13")
            assert invoices[0].total_amount == Decimal("1130.00")
        finally:
            os.unlink(temp_path)

    def test_read_csv_with_commas_in_numbers(self):
        csv_content = """invoice_id,amount,tax_amount
INV001,"2,000.00","180.00"
"""
        
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False, mode="w", encoding="utf-8") as f:
            f.write(csv_content)
            temp_path = f.name
        
        try:
            invoices = read_csv(temp_path)
            
            assert invoices[0].amount == Decimal("2000.00")
        finally:
            os.unlink(temp_path)

    def test_read_csv_empty_file(self):
        csv_content = """invoice_id,amount,tax_amount
"""
        
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False, mode="w", encoding="utf-8") as f:
            f.write(csv_content)
            temp_path = f.name
        
        try:
            invoices = read_csv(temp_path)
            assert len(invoices) == 0
        finally:
            os.unlink(temp_path)

    def test_read_file_with_csv(self):
        csv_content = """invoice_id,amount,tax_amount
INV001,1000.00,130.00
"""
        
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False, mode="w", encoding="utf-8") as f:
            f.write(csv_content)
            temp_path = f.name
        
        try:
            invoices = read_file(temp_path)
            assert len(invoices) == 1
            assert invoices[0].invoice_id == "INV001"
        finally:
            os.unlink(temp_path)

    def test_read_csv_with_invalid_amount(self):
        csv_content = """invoice_id,amount,tax_amount
INV001,abc,130.00
INV002,500.00,invalid
"""
        
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False, mode="w", encoding="utf-8") as f:
            f.write(csv_content)
            temp_path = f.name
        
        try:
            invoices = read_csv(temp_path)
            
            assert len(invoices) == 2
            assert invoices[0].amount_parse_error is True
            assert invoices[0].amount_raw == "abc"
            assert invoices[0].tax_amount_parse_error is False
            assert invoices[1].tax_amount_parse_error is True
            assert invoices[1].tax_amount_raw == "invalid"
        finally:
            os.unlink(temp_path)

    def test_read_csv_with_invalid_tax_rate(self):
        csv_content = """invoice_id,amount,tax_amount,tax_rate,total_amount
INV001,1000.00,130.00,xyz,bad
"""
        
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False, mode="w", encoding="utf-8") as f:
            f.write(csv_content)
            temp_path = f.name
        
        try:
            invoices = read_csv(temp_path)
            
            assert len(invoices) == 1
            assert invoices[0].tax_rate_parse_error is True
            assert invoices[0].tax_rate_raw == "xyz"
            assert invoices[0].total_amount_parse_error is True
            assert invoices[0].total_amount_raw == "bad"
        finally:
            os.unlink(temp_path)


class TestReadJSON:
    def test_read_json_array(self):
        json_data = [
            {
                "invoice_id": "INV001",
                "amount": 1000.00,
                "tax_amount": 130.00,
            },
            {
                "invoice_id": "INV002",
                "amount": 500.00,
                "tax_amount": 30.00,
            },
        ]
        
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w", encoding="utf-8") as f:
            json.dump(json_data, f)
            temp_path = f.name
        
        try:
            invoices = read_json(temp_path)
            
            assert len(invoices) == 2
            assert invoices[0].invoice_id == "INV001"
            assert invoices[0].amount == Decimal("1000.00")
            assert invoices[1].invoice_id == "INV002"
        finally:
            os.unlink(temp_path)

    def test_read_json_single_object(self):
        json_data = {
            "invoice_id": "INV001",
            "amount": 1000.00,
            "tax_amount": 130.00,
        }
        
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w", encoding="utf-8") as f:
            json.dump(json_data, f)
            temp_path = f.name
        
        try:
            invoices = read_json(temp_path)
            
            assert len(invoices) == 1
            assert invoices[0].invoice_id == "INV001"
        finally:
            os.unlink(temp_path)

    def test_read_json_with_invoices_key(self):
        json_data = {
            "invoices": [
                {
                    "invoice_id": "INV001",
                    "amount": 1000.00,
                    "tax_amount": 130.00,
                },
                {
                    "invoice_id": "INV002",
                    "amount": 500.00,
                    "tax_amount": 30.00,
                },
            ]
        }
        
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w", encoding="utf-8") as f:
            json.dump(json_data, f)
            temp_path = f.name
        
        try:
            invoices = read_json(temp_path)
            
            assert len(invoices) == 2
            assert invoices[0].invoice_id == "INV001"
            assert invoices[1].invoice_id == "INV002"
        finally:
            os.unlink(temp_path)

    def test_read_json_with_all_fields(self):
        json_data = [
            {
                "invoice_id": "INV001",
                "amount": "1000.00",
                "tax_amount": "130.00",
                "tax_rate": 0.13,
                "total_amount": "1130.00",
            }
        ]
        
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w", encoding="utf-8") as f:
            json.dump(json_data, f)
            temp_path = f.name
        
        try:
            invoices = read_json(temp_path)
            
            assert len(invoices) == 1
            assert invoices[0].tax_rate == Decimal("0.13")
            assert invoices[0].total_amount == Decimal("1130.00")
        finally:
            os.unlink(temp_path)

    def test_read_json_invalid_json(self):
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w", encoding="utf-8") as f:
            f.write("{invalid json}")
            temp_path = f.name
        
        try:
            with pytest.raises(FileReadError) as exc_info:
                read_json(temp_path)
            assert "JSON 解析错误" in str(exc_info.value)
        finally:
            os.unlink(temp_path)

    def test_read_file_with_json(self):
        json_data = [
            {
                "invoice_id": "INV001",
                "amount": 1000.00,
                "tax_amount": 130.00,
            }
        ]
        
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w", encoding="utf-8") as f:
            json.dump(json_data, f)
            temp_path = f.name
        
        try:
            invoices = read_file(temp_path)
            assert len(invoices) == 1
            assert invoices[0].invoice_id == "INV001"
        finally:
            os.unlink(temp_path)

    def test_read_json_with_id_field(self):
        json_data = [
            {
                "id": "INV001",
                "amount": 1000.00,
                "tax": 130.00,
            }
        ]
        
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w", encoding="utf-8") as f:
            json.dump(json_data, f)
            temp_path = f.name
        
        try:
            invoices = read_json(temp_path)
            
            assert len(invoices) == 1
            assert invoices[0].invoice_id == "INV001"
            assert invoices[0].tax_amount == Decimal("130.00")
        finally:
            os.unlink(temp_path)

    def test_read_json_with_invalid_amount(self):
        json_data = [
            {
                "invoice_id": "INV001",
                "amount": "abc",
                "tax_amount": "130.00",
            },
            {
                "invoice_id": "INV002",
                "amount": "500.00",
                "tax_amount": "invalid",
            }
        ]
        
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w", encoding="utf-8") as f:
            json.dump(json_data, f)
            temp_path = f.name
        
        try:
            invoices = read_json(temp_path)
            
            assert len(invoices) == 2
            assert invoices[0].amount_parse_error is True
            assert invoices[0].amount_raw == "abc"
            assert invoices[0].tax_amount_parse_error is False
            assert invoices[1].tax_amount_parse_error is True
            assert invoices[1].tax_amount_raw == "invalid"
        finally:
            os.unlink(temp_path)

    def test_read_json_with_invalid_tax_rate_and_total(self):
        json_data = [
            {
                "invoice_id": "INV001",
                "amount": "1000.00",
                "tax_amount": "130.00",
                "tax_rate": "xyz",
                "total_amount": "bad",
            }
        ]
        
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w", encoding="utf-8") as f:
            json.dump(json_data, f)
            temp_path = f.name
        
        try:
            invoices = read_json(temp_path)
            
            assert len(invoices) == 1
            assert invoices[0].tax_rate_parse_error is True
            assert invoices[0].tax_rate_raw == "xyz"
            assert invoices[0].total_amount_parse_error is True
            assert invoices[0].total_amount_raw == "bad"
        finally:
            os.unlink(temp_path)
