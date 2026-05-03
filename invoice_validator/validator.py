"""
核心发票校验逻辑模块
"""

from decimal import Decimal, InvalidOperation
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from enum import Enum


class ErrorType(Enum):
    INVALID_AMOUNT = "invalid_amount"
    INVALID_TAX_AMOUNT = "invalid_tax_amount"
    TAX_MISMATCH = "tax_mismatch"
    MISSING_REQUIRED_FIELD = "missing_required_field"
    INVALID_TAX_RATE = "invalid_tax_rate"
    NEGATIVE_AMOUNT = "negative_amount"


@dataclass
class ValidationError:
    error_type: ErrorType
    message: str
    row_index: Optional[int] = None
    invoice_id: Optional[str] = None


@dataclass
class Invoice:
    invoice_id: str
    amount: Decimal
    tax_amount: Decimal
    tax_rate: Optional[Decimal] = None
    total_amount: Optional[Decimal] = None
    row_index: int = 0
    amount_raw: Optional[str] = None
    tax_amount_raw: Optional[str] = None
    tax_rate_raw: Optional[str] = None
    total_amount_raw: Optional[str] = None
    amount_parse_error: bool = False
    tax_amount_parse_error: bool = False
    tax_rate_parse_error: bool = False
    total_amount_parse_error: bool = False

    @classmethod
    def from_dict(cls, data: Dict[str, Any], row_index: int = 0) -> "Invoice":
        invoice_id = data.get("invoice_id", data.get("id", ""))
        
        amount_raw = data.get("amount")
        amount, amount_parse_error = cls._parse_decimal(amount_raw)
        
        tax_amount_raw = data.get("tax_amount", data.get("tax"))
        tax_amount, tax_amount_parse_error = cls._parse_decimal(tax_amount_raw)
        
        tax_rate_raw = data.get("tax_rate")
        if tax_rate_raw is not None and tax_rate_raw != "":
            tax_rate, tax_rate_parse_error = cls._parse_decimal(tax_rate_raw)
        else:
            tax_rate = None
            tax_rate_parse_error = False
        
        total_amount_raw = data.get("total_amount")
        if total_amount_raw is not None and total_amount_raw != "":
            total_amount, total_amount_parse_error = cls._parse_decimal(total_amount_raw)
        else:
            total_amount = None
            total_amount_parse_error = False

        return cls(
            invoice_id=invoice_id,
            amount=amount,
            tax_amount=tax_amount,
            tax_rate=tax_rate,
            total_amount=total_amount,
            row_index=row_index,
            amount_raw=str(amount_raw) if amount_raw is not None else None,
            tax_amount_raw=str(tax_amount_raw) if tax_amount_raw is not None else None,
            tax_rate_raw=str(tax_rate_raw) if tax_rate_raw is not None else None,
            total_amount_raw=str(total_amount_raw) if total_amount_raw is not None else None,
            amount_parse_error=amount_parse_error,
            tax_amount_parse_error=tax_amount_parse_error,
            tax_rate_parse_error=tax_rate_parse_error,
            total_amount_parse_error=total_amount_parse_error,
        )

    @staticmethod
    def _parse_decimal(value: Any) -> tuple[Decimal, bool]:
        if value is None:
            return Decimal("0"), False
        if isinstance(value, Decimal):
            return value, False
        if isinstance(value, (int, float)):
            return Decimal(str(value)), False
        if isinstance(value, str):
            value = value.strip()
            if not value:
                return Decimal("0"), False
            try:
                return Decimal(value.replace(",", "")), False
            except InvalidOperation:
                return Decimal("0"), True
        return Decimal("0"), True


class InvoiceValidator:
    REQUIRED_FIELDS = ["amount", "tax_amount"]

    def __init__(self):
        self.errors: List[ValidationError] = []

    def validate(self, invoices: List[Invoice]) -> List[ValidationError]:
        self.errors = []
        
        for invoice in invoices:
            self._validate_invoice(invoice)
        
        return self.errors

    def _validate_invoice(self, invoice: Invoice) -> None:
        self._validate_parse_errors(invoice)
        self._validate_positive_amounts(invoice)
        self._validate_tax_calculation(invoice)
        self._validate_total_amount(invoice)

    def _validate_parse_errors(self, invoice: Invoice) -> None:
        if invoice.amount_parse_error:
            raw_value = invoice.amount_raw if invoice.amount_raw is not None else "未知"
            self.errors.append(ValidationError(
                error_type=ErrorType.INVALID_AMOUNT,
                message=f"金额格式无效，无法解析为数字: '{raw_value}'",
                row_index=invoice.row_index,
                invoice_id=invoice.invoice_id,
            ))
        
        if invoice.tax_amount_parse_error:
            raw_value = invoice.tax_amount_raw if invoice.tax_amount_raw is not None else "未知"
            self.errors.append(ValidationError(
                error_type=ErrorType.INVALID_TAX_AMOUNT,
                message=f"税额格式无效，无法解析为数字: '{raw_value}'",
                row_index=invoice.row_index,
                invoice_id=invoice.invoice_id,
            ))
        
        if invoice.tax_rate_parse_error:
            raw_value = invoice.tax_rate_raw if invoice.tax_rate_raw is not None else "未知"
            self.errors.append(ValidationError(
                error_type=ErrorType.INVALID_TAX_RATE,
                message=f"税率格式无效，无法解析为数字: '{raw_value}'",
                row_index=invoice.row_index,
                invoice_id=invoice.invoice_id,
            ))
        
        if invoice.total_amount_parse_error:
            raw_value = invoice.total_amount_raw if invoice.total_amount_raw is not None else "未知"
            self.errors.append(ValidationError(
                error_type=ErrorType.TAX_MISMATCH,
                message=f"价税合计格式无效，无法解析为数字: '{raw_value}'",
                row_index=invoice.row_index,
                invoice_id=invoice.invoice_id,
            ))

    def _validate_positive_amounts(self, invoice: Invoice) -> None:
        if not invoice.amount_parse_error and invoice.amount < 0:
            self.errors.append(ValidationError(
                error_type=ErrorType.NEGATIVE_AMOUNT,
                message=f"金额不能为负数: {invoice.amount}",
                row_index=invoice.row_index,
                invoice_id=invoice.invoice_id,
            ))
        
        if not invoice.tax_amount_parse_error and invoice.tax_amount < 0:
            self.errors.append(ValidationError(
                error_type=ErrorType.NEGATIVE_AMOUNT,
                message=f"税额不能为负数: {invoice.tax_amount}",
                row_index=invoice.row_index,
                invoice_id=invoice.invoice_id,
            ))

    def _validate_tax_calculation(self, invoice: Invoice) -> None:
        if invoice.tax_rate is None:
            return
        
        if invoice.tax_rate_parse_error:
            return
        
        if invoice.tax_rate <= 0 or invoice.tax_rate >= 1:
            self.errors.append(ValidationError(
                error_type=ErrorType.INVALID_TAX_RATE,
                message=f"税率无效，应为 0 到 1 之间的小数: {invoice.tax_rate}",
                row_index=invoice.row_index,
                invoice_id=invoice.invoice_id,
            ))
            return

        expected_tax = invoice.amount * invoice.tax_rate
        if not self._decimals_equal(invoice.tax_amount, expected_tax):
            self.errors.append(ValidationError(
                error_type=ErrorType.TAX_MISMATCH,
                message=f"税额计算错误: 实际税额 {invoice.tax_amount}, 预期税额 {expected_tax} "
                        f"(金额 {invoice.amount} × 税率 {invoice.tax_rate})",
                row_index=invoice.row_index,
                invoice_id=invoice.invoice_id,
            ))

    def _validate_total_amount(self, invoice: Invoice) -> None:
        if invoice.total_amount is None:
            return
        
        if invoice.total_amount_parse_error:
            return
        
        expected_total = invoice.amount + invoice.tax_amount
        if not self._decimals_equal(invoice.total_amount, expected_total):
            self.errors.append(ValidationError(
                error_type=ErrorType.TAX_MISMATCH,
                message=f"价税合计计算错误: 实际合计 {invoice.total_amount}, 预期合计 {expected_total} "
                        f"(金额 {invoice.amount} + 税额 {invoice.tax_amount})",
                row_index=invoice.row_index,
                invoice_id=invoice.invoice_id,
            ))

    @staticmethod
    def _decimals_equal(d1: Decimal, d2: Decimal, precision: int = 2) -> bool:
        return round(d1, precision) == round(d2, precision)


def group_errors_by_type(errors: List[ValidationError]) -> Dict[ErrorType, List[ValidationError]]:
    grouped: Dict[ErrorType, List[ValidationError]] = {}
    for error in errors:
        if error.error_type not in grouped:
            grouped[error.error_type] = []
        grouped[error.error_type].append(error)
    return grouped


def generate_error_report(errors: List[ValidationError]) -> str:
    if not errors:
        return "✅ 所有发票校验通过，未发现错误。"
    
    grouped = group_errors_by_type(errors)
    
    report_lines = []
    report_lines.append(f"⚠️  发现 {len(errors)} 个错误:")
    report_lines.append("=" * 60)
    
    for error_type, error_list in sorted(grouped.items(), key=lambda x: x[0].value):
        report_lines.append(f"\n📋 错误类型: {error_type.value} ({len(error_list)} 个)")
        report_lines.append("-" * 60)
        
        for error in error_list:
            location = []
            if error.row_index is not None:
                location.append(f"行 {error.row_index}")
            if error.invoice_id:
                location.append(f"发票 {error.invoice_id}")
            
            location_str = " | ".join(location) if location else "未知位置"
            report_lines.append(f"  • [{location_str}] {error.message}")
    
    return "\n".join(report_lines)
