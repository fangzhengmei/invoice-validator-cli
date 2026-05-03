"""
CLI 入口模块 - 使用 click
"""

import click
import sys
from pathlib import Path
from .validator import InvoiceValidator, generate_error_report, Invoice
from .file_reader import read_file, FileReadError


@click.group()
@click.version_option(version="0.1.0", prog_name="invoice-validator")
def main():
    """
    发票批量校验工具
    
    支持读取 CSV 和 JSON 格式的发票数据，校验金额、税额计算是否正确，
    并输出错误分组报告。
    """
    pass


@main.command("validate")
@click.argument("file_path", type=click.Path(exists=True, dir_okay=False))
@click.option(
    "-v", "--verbose",
    is_flag=True,
    help="显示详细的校验信息"
)
@click.option(
    "-o", "--output",
    type=click.Path(),
    help="将报告输出到指定文件"
)
@click.option(
    "--exit-on-error",
    is_flag=True,
    help="发现错误时以非零退出码退出"
)
def validate(file_path: str, verbose: bool, output: str = None, exit_on_error: bool = False):
    """
    校验发票文件
    
    FILE_PATH: 要校验的发票文件路径（支持 .csv 和 .json 格式）
    """
    try:
        if verbose:
            click.echo(f"📂 正在读取文件: {file_path}")
        
        invoices = read_file(file_path)
        
        if verbose:
            click.echo(f"✅ 成功读取 {len(invoices)} 条发票记录")
            click.echo(f"🔍 正在校验...")
        
        validator = InvoiceValidator()
        errors = validator.validate(invoices)
        
        report = generate_error_report(errors)
        
        if output:
            with open(output, "w", encoding="utf-8") as f:
                f.write(report)
            click.echo(f"📄 报告已保存到: {output}")
        else:
            click.echo(report)
        
        if exit_on_error and errors:
            sys.exit(1)
    
    except FileReadError as e:
        click.echo(f"❌ 错误: {str(e)}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"❌ 未知错误: {str(e)}", err=True)
        sys.exit(1)


@main.command("check-format")
@click.argument("file_path", type=click.Path(exists=True, dir_okay=False))
def check_format(file_path: str):
    """
    检查文件格式是否正确
    
    FILE_PATH: 要检查的文件路径
    """
    try:
        invoices = read_file(file_path)
        click.echo(f"✅ 文件格式正确，共 {len(invoices)} 条记录")
        
        if invoices:
            sample = invoices[0]
            click.echo(f"\n📋 第一条记录示例:")
            click.echo(f"  发票ID: {sample.invoice_id}")
            click.echo(f"  金额: {sample.amount}")
            click.echo(f"  税额: {sample.tax_amount}")
            if sample.tax_rate is not None:
                click.echo(f"  税率: {sample.tax_rate}")
            if sample.total_amount is not None:
                click.echo(f"  价税合计: {sample.total_amount}")
    
    except FileReadError as e:
        click.echo(f"❌ 格式错误: {str(e)}", err=True)
        sys.exit(1)


@main.command("sample")
@click.option(
    "--format",
    type=click.Choice(["csv", "json"]),
    default="csv",
    help="输出格式 (默认: csv)"
)
@click.option(
    "-o", "--output",
    type=click.Path(),
    help="将示例保存到指定文件"
)
def generate_sample(format: str, output: str = None):
    """
    生成示例发票文件
    """
    if format == "csv":
        sample_content = """invoice_id,amount,tax_amount,tax_rate,total_amount
INV001,1000.00,130.00,0.13,1130.00
INV002,500.00,30.00,0.06,530.00
INV003,2000.00,180.00,0.09,2180.00
"""
    else:
        sample_content = """[
  {
    "invoice_id": "INV001",
    "amount": 1000.00,
    "tax_amount": 130.00,
    "tax_rate": 0.13,
    "total_amount": 1130.00
  },
  {
    "invoice_id": "INV002",
    "amount": 500.00,
    "tax_amount": 30.00,
    "tax_rate": 0.06,
    "total_amount": 530.00
  },
  {
    "invoice_id": "INV003",
    "amount": 2000.00,
    "tax_amount": 180.00,
    "tax_rate": 0.09,
    "total_amount": 2180.00
  }
]
"""
    
    if output:
        with open(output, "w", encoding="utf-8") as f:
            f.write(sample_content)
        click.echo(f"📄 示例文件已保存到: {output}")
    else:
        click.echo(sample_content)


if __name__ == "__main__":
    main()
