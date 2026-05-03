from setuptools import setup, find_packages

setup(
    name="invoice-validator",
    version="0.1.0",
    packages=find_packages(),
    include_package_data=True,
    install_requires=[
        "click>=8.0.0",
    ],
    entry_points={
        "console_scripts": [
            "invoice-validator=invoice_validator.cli:main",
        ],
    },
    author="Your Name",
    description="A CLI tool for validating invoices in batch",
    python_requires=">=3.7",
)
