import os
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from datetime import datetime
import db_manager

REPORTS_DIR = "excel_reports"

def get_monthly_excel_path(date_str):
    """
    Returns the path to the Excel file for the given date's month.
    Date format: YYYY-MM-DD
    """
    if not os.path.exists(REPORTS_DIR):
        os.makedirs(REPORTS_DIR)
    
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        # Fallback if format is different
        dt = datetime.now()
        
    filename = f"sales_{dt.strftime('%Y_%m')}.xlsx"
    return os.path.join(REPORTS_DIR, filename)

def init_excel_sheet(ws):
    """Initializes sheet headers with beautiful styling."""
    headers = [
        "Date", "Invoice No.", "Customer", "Product Details", 
        "Quantity", "Amount", "Payment Received", "Balance Due"
    ]
    ws.append(headers)
    
    # Styled Header
    header_fill = PatternFill(start_color="1F497D", end_color="1F497D", fill_type="solid") # Deep navy
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    center_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    left_align = Alignment(horizontal="left", vertical="center", wrap_text=True)
    
    # Apply styling
    for col_idx in range(1, 9):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = center_align if col_idx not in [3, 4] else left_align
    
    ws.row_dimensions[1].height = 25

def auto_fit_columns(ws):
    """Adjusts column widths dynamically to prevent truncated content."""
    thin_border = Border(
        left=Side(style='thin', color='D9D9D9'),
        right=Side(style='thin', color='D9D9D9'),
        top=Side(style='thin', color='D9D9D9'),
        bottom=Side(style='thin', color='D9D9D9')
    )
    
    for col in ws.columns:
        max_len = 0
        col_letter = openpyxl.utils.get_column_letter(col[0].column)
        
        # Determine alignments
        # Column 1, 2: Center
        # Column 3, 4: Left
        # Column 5: Right
        # Column 6, 7, 8: Right
        is_num = col[0].column in [5, 6, 7, 8]
        is_center = col[0].column in [1, 2]
        
        align = Alignment(
            horizontal="right" if is_num else ("center" if is_center else "left"),
            vertical="center",
            wrap_text=(col[0].column == 4) # Wrap text only for Product Details
        )
        
        for cell in col:
            # Skip header styling borders
            if cell.row > 1:
                cell.alignment = align
                cell.border = thin_border
                # Format numbers
                if col[0].column in [6, 7, 8]:
                    cell.number_format = '"Rs"#,##0.00'
                elif col[0].column == 5:
                    cell.number_format = "#,##0"
            
            val = str(cell.value or '')
            if len(val) > max_len:
                max_len = len(val)
                
        # Set column width with padding
        if col[0].column == 4:
            ws.column_dimensions[col_letter].width = 40 # Fixed width for product details
        else:
            ws.column_dimensions[col_letter].width = max(max_len + 3, 12)

def sync_sale_to_excel(invoice_no):
    """
    Syncs a sale to the monthly Excel file.
    Creates the row if it doesn't exist, updates it if it does.
    """
    sale, items = db_manager.get_sale(invoice_no)
    if not sale:
        return
        
    date_str = sale['date']
    excel_path = get_monthly_excel_path(date_str)
    
    # Load or Create Workbook
    if os.path.exists(excel_path):
        wb = openpyxl.load_workbook(excel_path)
        ws = wb.active
    else:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Sales Report"
        init_excel_sheet(ws)
        
    # Format Product Details
    prod_details_list = []
    total_qty = 0
    for item in items:
        prod_name = item['product_name'] or item['product_code']
        purity_suffix = f" {item['purity']}" if item['purity'] else ""
        metal_purity = f" ({item['metal']}{purity_suffix})" if item['metal'] else ""
        prod_details_list.append(f"{prod_name}{metal_purity} x{item['quantity']}")
        total_qty += item['quantity']
        
    prod_details = ", ".join(prod_details_list)
    
    row_data = [
        sale['date'],
        sale['invoice_no'],
        sale['customer_name'] or "Walk-in Customer",
        prod_details,
        total_qty,
        sale['total_amount'],
        sale['payment_received'],
        sale['balance_due']
    ]
    
    # Search for existing Invoice No. row (Invoice No is in column B / column index 2)
    invoice_row_idx = None
    for row in range(2, ws.max_row + 1):
        if ws.cell(row=row, column=2).value == invoice_no:
            invoice_row_idx = row
            break
            
    if invoice_row_idx:
        # Update row in place
        for col_idx, val in enumerate(row_data, 1):
            ws.cell(row=invoice_row_idx, column=col_idx, value=val)
    else:
        # Append as new row
        ws.append(row_data)
        
    auto_fit_columns(ws)
    wb.save(excel_path)
    wb.close()

def delete_sale_from_excel(invoice_no, date_str):
    """
    Deletes the row containing the invoice number from the corresponding monthly Excel sheet.
    """
    excel_path = get_monthly_excel_path(date_str)
    if not os.path.exists(excel_path):
        return
        
    wb = openpyxl.load_workbook(excel_path)
    ws = wb.active
    
    invoice_row_idx = None
    for row in range(2, ws.max_row + 1):
        if ws.cell(row=row, column=2).value == invoice_no:
            invoice_row_idx = row
            break
            
    if invoice_row_idx:
        ws.delete_rows(invoice_row_idx, 1)
        auto_fit_columns(ws)
        wb.save(excel_path)
        
    wb.close()
