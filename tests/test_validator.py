"""
测试核心校验逻辑
"""

import pytest
from decimal import Decimal
from invoice_validator.validator import (
    Invoice,
    InvoiceValidator,
    ValidationError,
    ErrorType,
    group_errors_by_type,
    generate_error_report,
)


class TestInvoice:
    def test_from_dict_basic(self):
        data = {
            "invoice_id": "INV001",
            "amount": "1000.00",
            "tax_amount": "130.00",
        }
        invoice = Invoice.from_dict(data, row_index=2)
        
        assert invoice.invoice_id == "INV001"
        assert invoice.amount == Decimal("1000.00")
        assert invoice.tax_amount == Decimal("130.00")
        assert invoice.row_index == 2

    def test_from_dict_with_id_field(self):
        data = {
            "id": "INV002",
            "amount": 500,
            "tax": 30,
        }
        invoice = Invoice.from_dict(data)
        
        assert invoice.invoice_id == "INV002"
        assert invoice.amount == Decimal("500")
        assert invoice.tax_amount == Decimal("30")

    def test_from_dict_with_full_data(self):
        data = {
            "invoice_id": "INV003",
            "amount": "2,000.00",
            "tax_amount": "180.00",
            "tax_rate": "0.09",
            "total_amount": "2180.00",
        }
        invoice = Invoice.from_dict(data)
        
        assert invoice.amount == Decimal("2000.00")
        assert invoice.tax_rate == Decimal("0.09")
        assert invoice.total_amount == Decimal("2180.00")

    def test_parse_decimal_edge_cases(self):
        assert Invoice._parse_decimal(None) == (Decimal("0"), False)
        assert Invoice._parse_decimal("") == (Decimal("0"), False)
        assert Invoice._parse_decimal("   ") == (Decimal("0"), False)
        assert Invoice._parse_decimal(123) == (Decimal("123"), False)
        assert Invoice._parse_decimal(123.45) == (Decimal("123.45"), False)
        assert Invoice._parse_decimal("1,234.56") == (Decimal("1234.56"), False)

    def test_parse_decimal_invalid_strings(self):
        assert Invoice._parse_decimal("abc") == (Decimal("0"), True)
        assert Invoice._parse_decimal("invalid") == (Decimal("0"), True)
        assert Invoice._parse_decimal("100.00.00") == (Decimal("0"), True)
        assert Invoice._parse_decimal("--100") == (Decimal("0"), True)
        assert Invoice._parse_decimal("1,000.00.00") == (Decimal("0"), True)

    def test_from_dict_with_invalid_amount(self):
        data = {
            "invoice_id": "INV001",
            "amount": "abc",
            "tax_amount": "130.00",
        }
        invoice = Invoice.from_dict(data, row_index=2)
        
        assert invoice.amount_parse_error is True
        assert invoice.amount_raw == "abc"
        assert invoice.tax_amount_parse_error is False

    def test_from_dict_with_invalid_tax_amount(self):
        data = {
            "invoice_id": "INV001",
            "amount": "1000.00",
            "tax_amount": "invalid",
        }
        invoice = Invoice.from_dict(data, row_index=2)
        
        assert invoice.tax_amount_parse_error is True
        assert invoice.tax_amount_raw == "invalid"
        assert invoice.amount_parse_error is False

    def test_from_dict_with_invalid_tax_rate(self):
        data = {
            "invoice_id": "INV001",
            "amount": "1000.00",
            "tax_amount": "130.00",
            "tax_rate": "xyz",
        }
        invoice = Invoice.from_dict(data, row_index=2)
        
        assert invoice.tax_rate_parse_error is True
        assert invoice.tax_rate_raw == "xyz"

    def test_from_dict_with_invalid_total_amount(self):
        data = {
            "invoice_id": "INV001",
            "amount": "1000.00",
            "tax_amount": "130.00",
            "total_amount": "invalid",
        }
        invoice = Invoice.from_dict(data, row_index=2)
        
        assert invoice.total_amount_parse_error is True
        assert invoice.total_amount_raw == "invalid"

    def test_from_dict_with_multiple_parse_errors(self):
        data = {
            "invoice_id": "INV001",
            "amount": "abc",
            "tax_amount": "invalid",
            "tax_rate": "xyz",
            "total_amount": "bad",
        }
        invoice = Invoice.from_dict(data, row_index=2)
        
        assert invoice.amount_parse_error is True
        assert invoice.tax_amount_parse_error is True
        assert invoice.tax_rate_parse_error is True
        assert invoice.total_amount_parse_error is True


class TestInvoiceValidator:
    def setup_method(self):
        self.validator = InvoiceValidator()

    def test_validate_valid_invoice(self):
        invoice = Invoice(
            invoice_id="INV001",
            amount=Decimal("1000.00"),
            tax_amount=Decimal("130.00"),
            tax_rate=Decimal("0.13"),
            total_amount=Decimal("1130.00"),
        )
        
        errors = self.validator.validate([invoice])
        assert len(errors) == 0

    def test_validate_negative_amount(self):
        invoice = Invoice(
            invoice_id="INV001",
            amount=Decimal("-100.00"),
            tax_amount=Decimal("13.00"),
        )
        
        errors = self.validator.validate([invoice])
        assert len(errors) == 1
        assert errors[0].error_type == ErrorType.NEGATIVE_AMOUNT
        assert "-100" in errors[0].message

    def test_validate_negative_tax_amount(self):
        invoice = Invoice(
            invoice_id="INV001",
            amount=Decimal("100.00"),
            tax_amount=Decimal("-13.00"),
        )
        
        errors = self.validator.validate([invoice])
        assert len(errors) == 1
        assert errors[0].error_type == ErrorType.NEGATIVE_AMOUNT
        assert "-13" in errors[0].message

    def test_validate_tax_mismatch(self):
        invoice = Invoice(
            invoice_id="INV001",
            amount=Decimal("1000.00"),
            tax_amount=Decimal("100.00"),
            tax_rate=Decimal("0.13"),
        )
        
        errors = self.validator.validate([invoice])
        assert len(errors) == 1
        assert errors[0].error_type == ErrorType.TAX_MISMATCH
        assert "100" in errors[0].message
        assert "130" in errors[0].message

    def test_validate_total_amount_mismatch(self):
        invoice = Invoice(
            invoice_id="INV001",
            amount=Decimal("1000.00"),
            tax_amount=Decimal("130.00"),
            total_amount=Decimal("1200.00"),
        )
        
        errors = self.validator.validate([invoice])
        assert len(errors) == 1
        assert errors[0].error_type == ErrorType.TAX_MISMATCH
        assert "1200" in errors[0].message
        assert "1130" in errors[0].message

    def test_validate_invalid_tax_rate(self):
        invoice = Invoice(
            invoice_id="INV001",
            amount=Decimal("1000.00"),
            tax_amount=Decimal("130.00"),
            tax_rate=Decimal("1.3"),
        )
        
        errors = self.validator.validate([invoice])
        assert len(errors) == 1
        assert errors[0].error_type == ErrorType.INVALID_TAX_RATE

    def test_validate_invalid_tax_rate_zero(self):
        invoice = Invoice(
            invoice_id="INV001",
            amount=Decimal("1000.00"),
            tax_amount=Decimal("0.00"),
            tax_rate=Decimal("0.00"),
        )
        
        errors = self.validator.validate([invoice])
        assert len(errors) == 1
        assert errors[0].error_type == ErrorType.INVALID_TAX_RATE

    def test_validate_without_tax_rate(self):
        invoice = Invoice(
            invoice_id="INV001",
            amount=Decimal("1000.00"),
            tax_amount=Decimal("130.00"),
            tax_rate=None,
        )
        
        errors = self.validator.validate([invoice])
        assert len(errors) == 0

    def test_validate_without_total_amount(self):
        invoice = Invoice(
            invoice_id="INV001",
            amount=Decimal("1000.00"),
            tax_amount=Decimal("130.00"),
            total_amount=None,
        )
        
        errors = self.validator.validate([invoice])
        assert len(errors) == 0

    def test_decimals_equal(self):
        assert InvoiceValidator._decimals_equal(Decimal("100.00"), Decimal("100"))
        assert InvoiceValidator._decimals_equal(Decimal("100.123"), Decimal("100.12"))
        assert not InvoiceValidator._decimals_equal(Decimal("100.123"), Decimal("100.13"))

    def test_multiple_invoices_with_errors(self):
        invoices = [
            Invoice(
                invoice_id="INV001",
                amount=Decimal("1000.00"),
                tax_amount=Decimal("130.00"),
                row_index=1,
            ),
            Invoice(
                invoice_id="INV002",
                amount=Decimal("-500.00"),
                tax_amount=Decimal("-30.00"),
                row_index=2,
            ),
            Invoice(
                invoice_id="INV003",
                amount=Decimal("2000.00"),
                tax_amount=Decimal("180.00"),
                tax_rate=Decimal("0.09"),
                row_index=3,
            ),
        ]
        
        errors = self.validator.validate(invoices)
        assert len(errors) == 2
        assert all(e.error_type == ErrorType.NEGATIVE_AMOUNT for e in errors)
        assert any(e.invoice_id == "INV002" for e in errors)

    def test_validate_invalid_amount_format(self):
        invoice = Invoice.from_dict({
            "invoice_id": "INV001",
            "amount": "abc",
            "tax_amount": "130.00",
        }, row_index=2)
        
        errors = self.validator.validate([invoice])
        assert len(errors) == 1
        assert errors[0].error_type == ErrorType.INVALID_AMOUNT
        assert "abc" in errors[0].message
        assert errors[0].row_index == 2
        assert errors[0].invoice_id == "INV001"

    def test_validate_invalid_tax_amount_format(self):
        invoice = Invoice.from_dict({
            "invoice_id": "INV001",
            "amount": "1000.00",
            "tax_amount": "invalid",
        }, row_index=2)
        
        errors = self.validator.validate([invoice])
        assert len(errors) == 1
        assert errors[0].error_type == ErrorType.INVALID_TAX_AMOUNT
        assert "invalid" in errors[0].message

    def test_validate_invalid_tax_rate_format(self):
        invoice = Invoice.from_dict({
            "invoice_id": "INV001",
            "amount": "1000.00",
            "tax_amount": "130.00",
            "tax_rate": "xyz",
        }, row_index=2)
        
        errors = self.validator.validate([invoice])
        assert len(errors) == 1
        assert errors[0].error_type == ErrorType.INVALID_TAX_RATE
        assert "xyz" in errors[0].message

    def test_validate_invalid_total_amount_format(self):
        invoice = Invoice.from_dict({
            "invoice_id": "INV001",
            "amount": "1000.00",
            "tax_amount": "130.00",
            "total_amount": "bad",
        }, row_index=2)
        
        errors = self.validator.validate([invoice])
        assert len(errors) == 1
        assert errors[0].error_type == ErrorType.TAX_MISMATCH
        assert "bad" in errors[0].message

    def test_validate_multiple_parse_errors(self):
        invoice = Invoice.from_dict({
            "invoice_id": "INV001",
            "amount": "abc",
            "tax_amount": "invalid",
            "tax_rate": "xyz",
            "total_amount": "bad",
        }, row_index=5)
        
        errors = self.validator.validate([invoice])
        assert len(errors) == 4
        
        error_types = [e.error_type for e in errors]
        assert ErrorType.INVALID_AMOUNT in error_types
        assert ErrorType.INVALID_TAX_AMOUNT in error_types
        assert ErrorType.INVALID_TAX_RATE in error_types
        assert ErrorType.TAX_MISMATCH in error_types

    def test_validate_parse_errors_in_report(self):
        invoice1 = Invoice.from_dict({
            "invoice_id": "INV001",
            "amount": "abc",
            "tax_amount": "130.00",
        }, row_index=2)
        
        invoice2 = Invoice.from_dict({
            "invoice_id": "INV002",
            "amount": "500.00",
            "tax_amount": "invalid",
        }, row_index=3)
        
        invoice3 = Invoice.from_dict({
            "invoice_id": "INV003",
            "amount": "2000.00",
            "tax_amount": "180.00",
            "tax_rate": "0.09",
        }, row_index=4)
        
        errors = self.validator.validate([invoice1, invoice2, invoice3])
        assert len(errors) == 2
        
        report = generate_error_report(errors)
        
        assert "发现 2 个错误" in report
        assert "invalid_amount" in report
        assert "invalid_tax_amount" in report
        assert "INV001" in report
        assert "INV002" in report
        assert "abc" in report
        assert "invalid" in report


class TestErrorReporting:
    def test_group_errors_by_type(self):
        errors = [
            ValidationError(
                error_type=ErrorType.NEGATIVE_AMOUNT,
                message="金额为负",
                row_index=1,
                invoice_id="INV001",
            ),
            ValidationError(
                error_type=ErrorType.NEGATIVE_AMOUNT,
                message="税额为负",
                row_index=1,
                invoice_id="INV001",
            ),
            ValidationError(
                error_type=ErrorType.TAX_MISMATCH,
                message="税额计算错误",
                row_index=2,
                invoice_id="INV002",
            ),
        ]
        
        grouped = group_errors_by_type(errors)
        
        assert len(grouped) == 2
        assert ErrorType.NEGATIVE_AMOUNT in grouped
        assert ErrorType.TAX_MISMATCH in grouped
        assert len(grouped[ErrorType.NEGATIVE_AMOUNT]) == 2
        assert len(grouped[ErrorType.TAX_MISMATCH]) == 1

    def test_generate_error_report_no_errors(self):
        report = generate_error_report([])
        assert "所有发票校验通过" in report

    def test_generate_error_report_with_errors(self):
        errors = [
            ValidationError(
                error_type=ErrorType.NEGATIVE_AMOUNT,
                message="金额不能为负数: -100.00",
                row_index=2,
                invoice_id="INV001",
            ),
            ValidationError(
                error_type=ErrorType.TAX_MISMATCH,
                message="税额计算错误",
                row_index=3,
                invoice_id="INV002",
            ),
        ]
        
        report = generate_error_report(errors)
        
        assert "发现 2 个错误" in report
        assert "NEGATIVE_AMOUNT" in report or "negative_amount" in report
        assert "INV001" in report
        assert "INV002" in report
