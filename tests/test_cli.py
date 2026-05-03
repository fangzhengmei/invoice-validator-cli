"""
测试 CLI 模块
"""

import os
import tempfile
import json
from click.testing import CliRunner
import pytest
from invoice_validator.cli import main


class TestCLIMain:
    def setup_method(self):
        self.runner = CliRunner()

    def test_help_command(self):
        result = self.runner.invoke(main, ["--help"])
        assert result.exit_code == 0
        assert "发票批量校验工具" in result.output

    def test_version_command(self):
        result = self.runner.invoke(main, ["--version"])
        assert result.exit_code == 0
        assert "invoice-validator" in result.output

    def test_validate_help(self):
        result = self.runner.invoke(main, ["validate", "--help"])
        assert result.exit_code == 0
        assert "校验发票文件" in result.output


class TestCLIValidate:
    def setup_method(self):
        self.runner = CliRunner()

    def test_validate_valid_csv_file(self):
        csv_content = """invoice_id,amount,tax_amount,tax_rate,total_amount
INV001,1000.00,130.00,0.13,1130.00
INV002,500.00,30.00,0.06,530.00
"""
        
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False, mode="w", encoding="utf-8") as f:
            f.write(csv_content)
            temp_path = f.name
        
        try:
            result = self.runner.invoke(main, ["validate", temp_path])
            
            assert result.exit_code == 0
            assert "所有发票校验通过" in result.output
        finally:
            os.unlink(temp_path)

    def test_validate_invalid_csv_file(self):
        csv_content = """invoice_id,amount,tax_amount,tax_rate,total_amount
INV001,1000.00,100.00,0.13,1130.00
"""
        
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False, mode="w", encoding="utf-8") as f:
            f.write(csv_content)
            temp_path = f.name
        
        try:
            result = self.runner.invoke(main, ["validate", temp_path])
            
            assert result.exit_code == 0
            assert "发现" in result.output
            assert "税额计算错误" in result.output
            assert "INV001" in result.output
        finally:
            os.unlink(temp_path)

    def test_validate_with_exit_on_error(self):
        csv_content = """invoice_id,amount,tax_amount
INV001,-1000.00,130.00
"""
        
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False, mode="w", encoding="utf-8") as f:
            f.write(csv_content)
            temp_path = f.name
        
        try:
            result = self.runner.invoke(main, ["validate", "--exit-on-error", temp_path])
            
            assert result.exit_code == 1
            assert "负数" in result.output
        finally:
            os.unlink(temp_path)

    def test_validate_valid_json_file(self):
        json_data = [
            {
                "invoice_id": "INV001",
                "amount": 1000.00,
                "tax_amount": 130.00,
                "tax_rate": 0.13,
                "total_amount": 1130.00,
            }
        ]
        
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w", encoding="utf-8") as f:
            json.dump(json_data, f)
            temp_path = f.name
        
        try:
            result = self.runner.invoke(main, ["validate", temp_path])
            
            assert result.exit_code == 0
            assert "所有发票校验通过" in result.output
        finally:
            os.unlink(temp_path)

    def test_validate_nonexistent_file(self):
        result = self.runner.invoke(main, ["validate", "/nonexistent/path.csv"])
        
        assert result.exit_code != 0
        assert "Error" in result.output or "does not exist" in result.output

    def test_validate_verbose_mode(self):
        csv_content = """invoice_id,amount,tax_amount
INV001,1000.00,130.00
"""
        
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False, mode="w", encoding="utf-8") as f:
            f.write(csv_content)
            temp_path = f.name
        
        try:
            result = self.runner.invoke(main, ["validate", "-v", temp_path])
            
            assert result.exit_code == 0
            assert "正在读取文件" in result.output
            assert "成功读取" in result.output
            assert "正在校验" in result.output
        finally:
            os.unlink(temp_path)

    def test_validate_output_to_file(self):
        csv_content = """invoice_id,amount,tax_amount,tax_rate
INV001,1000.00,100.00,0.13
"""
        
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False, mode="w", encoding="utf-8") as f:
            f.write(csv_content)
            temp_path = f.name
        
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
            output_path = f.name
        
        try:
            result = self.runner.invoke(main, ["validate", "-o", output_path, temp_path])
            
            assert result.exit_code == 0
            assert "报告已保存到" in result.output
            
            with open(output_path, "r", encoding="utf-8") as f:
                content = f.read()
            
            assert "税额计算错误" in content
        finally:
            os.unlink(temp_path)
            os.unlink(output_path)


class TestCLICheckFormat:
    def setup_method(self):
        self.runner = CliRunner()

    def test_check_format_valid_file(self):
        csv_content = """invoice_id,amount,tax_amount
INV001,1000.00,130.00
"""
        
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False, mode="w", encoding="utf-8") as f:
            f.write(csv_content)
            temp_path = f.name
        
        try:
            result = self.runner.invoke(main, ["check-format", temp_path])
            
            assert result.exit_code == 0
            assert "文件格式正确" in result.output
            assert "1 条记录" in result.output
            assert "第一条记录示例" in result.output
        finally:
            os.unlink(temp_path)

    def test_check_format_invalid_file(self):
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w", encoding="utf-8") as f:
            f.write("{invalid json}")
            temp_path = f.name
        
        try:
            result = self.runner.invoke(main, ["check-format", temp_path])
            
            assert result.exit_code == 1
            assert "格式错误" in result.output
        finally:
            os.unlink(temp_path)


class TestCLISample:
    def setup_method(self):
        self.runner = CliRunner()

    def test_sample_csv_default(self):
        result = self.runner.invoke(main, ["sample"])
        
        assert result.exit_code == 0
        assert "invoice_id" in result.output
        assert "INV001" in result.output

    def test_sample_json(self):
        result = self.runner.invoke(main, ["sample", "--format", "json"])
        
        assert result.exit_code == 0
        assert "invoice_id" in result.output
        assert "INV001" in result.output
        assert "[" in result.output or "{" in result.output

    def test_sample_to_file(self):
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f:
            output_path = f.name
        
        try:
            result = self.runner.invoke(main, ["sample", "-o", output_path])
            
            assert result.exit_code == 0
            assert "示例文件已保存到" in result.output
            
            with open(output_path, "r", encoding="utf-8") as f:
                content = f.read()
            
            assert "invoice_id" in content
            assert "INV001" in content
        finally:
            os.unlink(output_path)
