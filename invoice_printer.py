import os
from datetime import datetime
from PyQt6.QtGui import QTextDocument, QPageSize
from PyQt6.QtPrintSupport import QPrinter, QPrintPreviewDialog

def generate_invoice_html(sale, items):
    """
    Generates a clean, professional HTML/CSS page for the invoice.
    """
    date_str = sale['date']
    invoice_no = sale['invoice_no']
    customer_name = sale['customer_name'] or "Walk-in Customer"
    customer_phone = sale['customer_phone'] or "N/A"
    customer_address = sale['customer_address'] or "N/A"
    total_amount = sale['total_amount']
    payment_received = sale['payment_received']
    balance_due = sale['balance_due']
    notes = sale['notes'] or "Thank you for your business!"

    # Render items rows
    items_rows = ""
    for idx, item in enumerate(items, 1):
        item_dict = dict(item)
        prod_name = item_dict.get('product_name') or item_dict.get('product_code', '')
        category = item_dict.get('category') or ""
        purity_suffix = f" {item_dict.get('purity')}" if item_dict.get('purity') else ""
        metal_purity = f"{item_dict.get('metal')}{purity_suffix}" if item_dict.get('metal') else category
        weight_str = f"{item_dict.get('weight')}g" if item_dict.get('weight') else "N/A"
        
        rate_info = ""
        metal_rate = item_dict.get('metal_rate')
        if metal_rate and metal_rate > 0.0:
            rate_info = f" | Metal Rate: Rs{metal_rate:,.2f}/g"
            
        items_rows += f"""
        <tr>
            <td style="text-align: center;">{idx}</td>
            <td><strong>{prod_name}</strong><br><span style="font-size: 10px; color: #666;">Code: {item_dict.get('product_code', '')}{rate_info}</span></td>
            <td style="text-align: center;">{metal_purity}</td>
            <td style="text-align: right;">{weight_str}</td>
            <td style="text-align: center;">{item_dict.get('quantity', 0)}</td>
            <td style="text-align: right;">Rs{item_dict.get('unit_price', 0):.2f}</td>
            <td style="text-align: right;">Rs{item_dict.get('total_price', 0):.2f}</td>
        </tr>
        """

    # Balance due color alert
    balance_color = "#d32f2f" if balance_due > 0 else "#2e7d32"

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <style>
            body {{
                font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
                color: #333;
                margin: 0;
                padding: 20px;
                font-size: 12px;
                line-height: 1.4;
            }}
            .header-table {{
                width: 100%;
                border-collapse: collapse;
                margin-bottom: 30px;
            }}
            .logo-text {{
                font-size: 24px;
                font-weight: bold;
                color: #B8860B; /* Dark Goldenrod */
                letter-spacing: 1px;
            }}
            .invoice-title {{
                font-size: 20px;
                font-weight: bold;
                color: #333;
                text-align: right;
                text-transform: uppercase;
            }}
            .meta-table {{
                width: 100%;
                border-collapse: collapse;
                margin-bottom: 25px;
            }}
            .meta-table td {{
                vertical-align: top;
                width: 50%;
            }}
            .card {{
                background-color: #fafafa;
                border: 1px solid #e0e0e0;
                border-radius: 6px;
                padding: 12px;
                margin-bottom: 10px;
            }}
            .card-title {{
                font-size: 11px;
                text-transform: uppercase;
                color: #777;
                margin-bottom: 6px;
                font-weight: bold;
                border-bottom: 1px solid #eee;
                padding-bottom: 4px;
            }}
            .items-table {{
                width: 100%;
                border-collapse: collapse;
                margin-bottom: 30px;
            }}
            .items-table th {{
                background-color: #f5f5f5;
                color: #333;
                font-weight: bold;
                padding: 8px;
                border-bottom: 2px solid #ddd;
                font-size: 11px;
                text-transform: uppercase;
            }}
            .items-table td {{
                padding: 10px 8px;
                border-bottom: 1px solid #eee;
                vertical-align: middle;
            }}
            .totals-table {{
                width: 40%;
                margin-left: 60%;
                border-collapse: collapse;
                margin-bottom: 30px;
            }}
            .totals-table td {{
                padding: 6px 8px;
                font-size: 12px;
            }}
            .totals-table tr.total-row td {{
                font-weight: bold;
                font-size: 14px;
                border-top: 2px solid #333;
                border-bottom: 2px solid #333;
            }}
            .footer {{
                margin-top: 50px;
                text-align: center;
                color: #777;
                font-size: 10px;
                border-top: 1px solid #eee;
                padding-top: 15px;
            }}
            .signature-section {{
                width: 100%;
                margin-top: 40px;
            }}
            .signature-box {{
                width: 200px;
                float: right;
                text-align: center;
                border-top: 1px solid #333;
                padding-top: 5px;
                font-size: 11px;
            }}
        </style>
    </head>
    <body>

        <!-- Header -->
        <table class="header-table">
            <tr>
                <td>
                    <span class="logo-text">[Company Name]</span><br>
                    <span style="color: #666; font-size: 10px;">Exquisite Gold, Silver & Diamonds</span>
                </td>
                <td class="invoice-title">
                    INVOICE
                </td>
            </tr>
        </table>

        <!-- Metadata -->
        <table class="meta-table">
            <tr>
                <td style="padding-right: 10px;">
                    <div class="card">
                        <div class="card-title">Billed To</div>
                        <strong>{customer_name}</strong><br>
                        Phone: {customer_phone}<br>
                        Address: {customer_address}
                    </div>
                </td>
                <td style="padding-left: 10px;">
                    <div class="card">
                        <div class="card-title">Invoice Details</div>
                        <strong>Invoice No:</strong> {invoice_no}<br>
                        <strong>Date:</strong> {date_str}<br>
                        <strong>Payment Type:</strong> Cash/Online
                    </div>
                </td>
            </tr>
        </table>

        <!-- Items Table -->
        <table class="items-table">
            <thead>
                <tr>
                    <th style="width: 5%; text-align: center;">#</th>
                    <th style="width: 35%; text-align: left;">Product</th>
                    <th style="width: 15%; text-align: center;">Metal/Purity</th>
                    <th style="width: 12%; text-align: right;">Weight</th>
                    <th style="width: 8%; text-align: center;">Qty</th>
                    <th style="width: 12%; text-align: right;">Rate</th>
                    <th style="width: 13%; text-align: right;">Total</th>
                </tr>
            </thead>
            <tbody>
                {items_rows}
            </tbody>
        </table>

        <!-- Summary Totals -->
        <table class="totals-table">
            <tr>
                <td>Subtotal:</td>
                <td style="text-align: right;">Rs{total_amount:.2f}</td>
            </tr>
            <tr>
                <td>Amount Paid:</td>
                <td style="text-align: right; color: #2e7d32; font-weight: bold;">Rs{payment_received:.2f}</td>
            </tr>
            <tr class="total-row">
                <td>Balance Due:</td>
                <td style="text-align: right; color: {balance_color};">Rs{balance_due:.2f}</td>
            </tr>
        </table>

        <div style="clear: both;"></div>

        <!-- Notes / T&C -->
        <div style="margin-top: 10px;">
            <strong>Notes:</strong><br>
            <span style="color: #555; font-size: 11px;">{notes}</span>
        </div>

        <!-- Signature -->
        <div class="signature-section">
            <div class="signature-box">
                Authorized Signature
            </div>
            <div style="clear: both;"></div>
        </div>

        <!-- Footer -->
        <div class="footer">
            Thank you for shopping with [Company Name]!<br>
            For inquiries, call [Company Phone] or email [Company Email]
        </div>

    </body>
    </html>
    """
    return html

from PyQt6.QtWidgets import QDialog, QVBoxLayout, QTextBrowser, QPushButton, QHBoxLayout
from PyQt6.QtCore import Qt

def print_invoice(parent_widget, sale, items):
    """
    Displays the generated HTML invoice in a digital dialog window.
    """
    html_content = generate_invoice_html(sale, items)
    
    dialog = QDialog(parent_widget)
    dialog.setWindowTitle(f"Digital Invoice - {sale['invoice_no']}")
    dialog.resize(850, 750)
    
    layout = QVBoxLayout(dialog)
    layout.setContentsMargins(10, 10, 10, 10)
    
    # TextBrowser to render the HTML
    browser = QTextBrowser()
    browser.setHtml(html_content)
    browser.setStyleSheet("background-color: white; color: black; border-radius: 4px;")
    layout.addWidget(browser)
    
    # Close button
    btn_layout = QHBoxLayout()
    btn_layout.addStretch()
    close_btn = QPushButton("Close Preview")
    close_btn.setFixedWidth(150)
    close_btn.setProperty("class", "secondary_btn")
    close_btn.clicked.connect(dialog.accept)
    btn_layout.addWidget(close_btn)
    
    layout.addLayout(btn_layout)
    
    dialog.exec()
