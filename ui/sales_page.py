from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidgetItem,
    QMessageBox, QDialog, QDialogButtonBox, QGridLayout, QLineEdit,
    QComboBox, QDoubleSpinBox, QSpinBox, QLabel, QDateEdit, QTableWidget,
    QHeaderView, QAbstractItemView, QTextEdit
)
from PyQt6.QtCore import Qt, QDate
from datetime import datetime
import db_manager
import excel_manager
import invoice_printer
from ui.components import ModernTable, create_form_group
import random

class CustomItemDialog(QDialog):
    """Dialog to quickly add a custom product not in inventory."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Quick Custom Item")
        self.resize(300, 200)
        self.item_data = None
        
        layout = QVBoxLayout(self)
        
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("e.g. 10g Gold Chain")
        
        # Jewelry specific dynamics for custom items
        self.metal_input = QComboBox()
        self.metal_input.addItems(["Gold", "Silver", "Platinum", "Other"])
        
        self.price_input = QDoubleSpinBox()
        self.price_input.setRange(0.0, 9999999.0)
        self.price_input.setPrefix("Rs ")
        
        self.qty_input = QSpinBox()
        self.qty_input.setRange(1, 9999)
        
        layout.addWidget(create_form_group("Item Description", self.name_input))
        layout.addWidget(create_form_group("Metal Type", self.metal_input))
        layout.addWidget(create_form_group("Price (Rs)", self.price_input))
        layout.addWidget(create_form_group("Quantity", self.qty_input))
        
        btn_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btn_box.accepted.connect(self.accept_data)
        btn_box.rejected.connect(self.reject)
        layout.addWidget(btn_box)
        
    def accept_data(self):
        if not self.name_input.text().strip():
            return
        self.item_data = {
            'product_code': f"CUST-{random.randint(1000,9999)}",
            'product_name': self.name_input.text().strip(),
            'metal': self.metal_input.currentText(),
            'purity': "Custom",
            'quantity': self.qty_input.value(),
            'unit_price': self.price_input.value(),
            'weight': 0.0,
            'category': "Custom"
        }
        self.accept()

class QuickCustomerDialog(QDialog):
    """Inline customer creation dialog."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Quick Add Customer")
        self.resize(350, 250)
        self.cust_id = None
        self.cust_name = ""
        
        layout = QVBoxLayout(self)
        grid = QGridLayout()
        
        self.name_input = QLineEdit()
        self.phone_input = QLineEdit()
        self.address_input = QLineEdit()
        
        grid.addWidget(create_form_group("Customer Name *", self.name_input), 0, 0)
        grid.addWidget(create_form_group("Phone Number", self.phone_input), 1, 0)
        grid.addWidget(create_form_group("Address", self.address_input), 2, 0)
        
        layout.addLayout(grid)
        
        self.button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        self.button_box.accepted.connect(self.save)
        self.button_box.rejected.connect(self.reject)
        
        self.button_box.button(QDialogButtonBox.StandardButton.Save).setProperty("class", "primary_btn")
        self.button_box.button(QDialogButtonBox.StandardButton.Cancel).setProperty("class", "secondary_btn")
        
        layout.addWidget(self.button_box)
        
    def save(self):
        name = self.name_input.text().strip()
        phone = self.phone_input.text().strip()
        address = self.address_input.text().strip()
        
        if not name:
            QMessageBox.warning(self, "Validation Error", "Name is required.")
            return
            
        try:
            self.cust_id = db_manager.add_customer(name, phone, "", address)
            self.cust_name = name
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Database Error", f"Error adding customer: {e}")


class SaleDialog(QDialog):
    """
    Dialog to process a new sale or edit an existing one.
    """
    def __init__(self, invoice_no=None, pre_selected_customer_id=None, parent=None):
        super().__init__(parent)
        self.invoice_no = invoice_no
        self.pre_selected_customer_id = pre_selected_customer_id
        self.cart_items = []
        self.all_inventory = {}
        
        self.setWindowTitle("Process Sale" if not invoice_no else "Edit Sale")
        self.init_ui()
        
        if invoice_no:
            self.load_sale_data()
        elif self.pre_selected_customer_id:
            idx = self.cust_input.findData(self.pre_selected_customer_id)
            if idx >= 0:
                self.cust_input.setCurrentIndex(idx)
                self.cust_input.setEnabled(False) # Lock it to the ledger customer
            self.generate_invoice_no()
        else:
            self.setWindowTitle("New Sale Invoice")
            self.generate_invoice_no()
            
    def init_ui(self):
        self.resize(750, 600)
        main_layout = QVBoxLayout(self)
        
        # Upper Layout: Invoice metadata
        top_grid = QGridLayout()
        top_grid.setSpacing(10)
        
        self.inv_input = QLineEdit()
        self.inv_input.setPlaceholderText("INV-YYYYMMDD-XXXX")
        
        self.date_input = QDateEdit()
        self.date_input.setCalendarPopup(True)
        self.date_input.setDate(QDate.currentDate())
        
        # Customer selection + Inline add
        cust_layout = QHBoxLayout()
        self.cust_input = QComboBox()
        self.load_customers()
        self.add_cust_btn = QPushButton("+")
        self.add_cust_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.add_cust_btn.setProperty("class", "secondary_btn")
        self.add_cust_btn.clicked.connect(self.open_quick_customer)
        cust_layout.addWidget(self.cust_input, 1)
        cust_layout.addWidget(self.add_cust_btn)
        
        top_grid.addWidget(create_form_group("Invoice No.", self.inv_input), 0, 0)
        top_grid.addWidget(create_form_group("Date", self.date_input), 0, 1)
        top_grid.addWidget(create_form_group("Customer Name", cust_layout), 0, 2)
        
        main_layout.addLayout(top_grid)
        
        # Divider title
        cart_title = QLabel("Invoice Items / Cart")
        cart_title.setStyleSheet("font-size: 13px; font-weight: bold; margin-top: 10px; color: #D4AF37;")
        main_layout.addWidget(cart_title)
        
        # Product selector toolbar (inline add to cart)
        prod_layout = QHBoxLayout()
        prod_layout.setSpacing(8)
        
        self.prod_input = QComboBox()
        self.load_inventory()
        self.prod_input.currentIndexChanged.connect(self.on_product_selected)
        
        self.price_input = QDoubleSpinBox()
        self.price_input.setRange(0.0, 9999999.0)
        self.price_input.setPrefix("Rs")
        
        self.qty_input = QSpinBox()
        self.qty_input.setRange(1, 9999)
        
        self.add_item_btn = QPushButton("Add Item")
        self.add_item_btn.setProperty("class", "secondary_btn")
        self.add_item_btn.clicked.connect(self.add_item_to_cart)
        
        self.add_custom_btn = QPushButton("Custom Item")
        self.add_custom_btn.setProperty("class", "secondary_btn")
        self.add_custom_btn.clicked.connect(self.add_custom_to_cart)
        
        prod_layout.addWidget(create_form_group("Select Product (Stock)", self.prod_input), 3)
        prod_layout.addWidget(create_form_group("Selling Price", self.price_input), 1)
        prod_layout.addWidget(create_form_group("Quantity", self.qty_input), 1)
        
        btn_lyt = QVBoxLayout()
        btn_lyt.addWidget(self.add_item_btn)
        btn_lyt.addWidget(self.add_custom_btn)
        prod_layout.addLayout(btn_lyt)
        
        main_layout.addLayout(prod_layout)
        
        # Cart Table
        self.cart_table = QTableWidget()
        self.cart_table.setColumnCount(6)
        self.cart_table.setHorizontalHeaderLabels(["Product Code", "Product Name", "Weight/Purity", "Qty", "Unit Price", "Total"])
        self.cart_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.cart_table.verticalHeader().setVisible(False)
        self.cart_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.cart_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.cart_table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        main_layout.addWidget(self.cart_table)
        
        # Remove selected item button
        remove_layout = QHBoxLayout()
        self.remove_item_btn = QPushButton("Remove Selected Item")
        self.remove_item_btn.setProperty("class", "danger_btn")
        self.remove_item_btn.clicked.connect(self.remove_item_from_cart)
        remove_layout.addWidget(self.remove_item_btn)
        remove_layout.addStretch()
        
        main_layout.addLayout(remove_layout)
        
        # Summary Area: Total, Paid, Balance, Notes
        bottom_layout = QHBoxLayout()
        bottom_layout.setSpacing(20)
        
        # Left: Notes
        self.notes_input = QTextEdit()
        self.notes_input.setPlaceholderText("Invoice Notes...")
        self.notes_input.setMaximumHeight(80)
        bottom_layout.addWidget(create_form_group("Invoice Notes / Terms", self.notes_input), 1)
        
        # Right: Payment calculations
        calc_grid = QGridLayout()
        calc_grid.setSpacing(10)
        
        self.total_lbl = QLabel("Rs0.00")
        self.total_lbl.setStyleSheet("font-size: 16px; font-weight: bold;")
        
        self.est_profit_lbl = QLabel("Rs0.00 (0.0%)")
        self.est_profit_lbl.setStyleSheet("font-size: 14px; font-weight: bold; color: #4CAF50;")
        
        self.cash_input = QDoubleSpinBox()
        self.cash_input.setRange(0.0, 9999999.0)
        self.cash_input.setPrefix("Rs ")
        self.cash_input.valueChanged.connect(self.calculate_balance)
        
        self.metal_input = QDoubleSpinBox()
        self.metal_input.setRange(0.0, 9999999.0)
        self.metal_input.setPrefix("Rs ")
        self.metal_input.valueChanged.connect(self.calculate_balance)
        
        self.balance_lbl = QLabel("Rs0.00")
        self.balance_lbl.setStyleSheet("font-size: 16px; font-weight: bold; color: #4CAF50;")
        
        calc_grid.addWidget(QLabel("Invoice Total:"), 0, 0)
        calc_grid.addWidget(self.total_lbl, 0, 1)
        calc_grid.addWidget(QLabel("Est. Profit:"), 1, 0)
        calc_grid.addWidget(self.est_profit_lbl, 1, 1)
        calc_grid.addWidget(QLabel("Cash/Online Paid:"), 2, 0)
        calc_grid.addWidget(self.cash_input, 2, 1)
        calc_grid.addWidget(QLabel("Old Metal Trade-In:"), 3, 0)
        calc_grid.addWidget(self.metal_input, 3, 1)
        calc_grid.addWidget(QLabel("Balance Due:"), 4, 0)
        calc_grid.addWidget(self.balance_lbl, 4, 1)
        
        bottom_layout.addLayout(calc_grid)
        main_layout.addLayout(bottom_layout)
        
        # Actions
        self.button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        self.button_box.accepted.connect(self.save_sale)
        self.button_box.rejected.connect(self.reject)
        self.button_box.button(QDialogButtonBox.StandardButton.Save).setProperty("class", "primary_btn")
        self.button_box.button(QDialogButtonBox.StandardButton.Cancel).setProperty("class", "secondary_btn")
        
        main_layout.addSpacing(10)
        main_layout.addWidget(self.button_box)
        
        # Initialize
        self.on_product_selected(self.prod_input.currentIndex())
        
    def generate_invoice_no(self):
        """Generates a dynamic invoice number."""
        import time
        date_part = datetime.now().strftime("%Y%m%d")
        millis_part = str(int(time.time() * 1000))[-4:]
        self.inv_input.setText(f"INV-{date_part}-{millis_part}")
        
    def load_customers(self):
        self.cust_input.clear()
        customers = db_manager.get_customers()
        for c in customers:
            self.cust_input.addItem(f"{c['name']} ({c['phone'] or 'No Phone'})", c['id'])
            
    def load_inventory(self):
        self.prod_input.clear()
        self.all_inventory = {}
        products = db_manager.get_inventory()
        for p in products:
            # For sales, we show in-stock items
            # However, during edits, we must allow items already in the invoice to be loaded even if current stock is 0.
            # We will handle stock queries dynamically
            self.all_inventory[p['product_code']] = dict(p)
            if p['quantity'] > 0:
                self.prod_input.addItem(f"{p['name']} ({p['product_code']}) - Stock: {p['quantity']}", p['product_code'])
                
    def open_quick_customer(self):
        dlg = QuickCustomerDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.load_customers()
            # Select the newly created customer
            idx = self.cust_input.findData(dlg.cust_id)
            if idx >= 0:
                self.cust_input.setCurrentIndex(idx)
                
    def on_product_selected(self, index):
        if index < 0:
            return
        code = self.prod_input.currentData()
        if code in self.all_inventory:
            prod = self.all_inventory[code]
            self.price_input.setValue(prod['selling_price'])
            self.qty_input.setRange(1, prod['quantity'])
            
    def add_custom_to_cart(self):
        dlg = CustomItemDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.item_data:
            self.cart_items.append(dlg.item_data)
            self.update_cart_table()

    def add_item_to_cart(self):
        code = self.prod_input.currentData()
        if not code:
            return
            
        qty = self.qty_input.value()
        price = self.price_input.value()
        prod = self.all_inventory[code]
        
        # Check if already in cart
        for item in self.cart_items:
            if item['product_code'] == code:
                # Add quantity
                # Allow exceeding stock? We probably should warn but allow, or just enforce. 
                # Since we want it dynamic, we'll just enforce stock unless it's Custom.
                if item['quantity'] + qty > prod['quantity'] and prod['category'] != "Custom":
                    QMessageBox.warning(self, "Quantity Exceeded", f"Cannot exceed available stock ({prod['quantity']})")
                    return
                item['quantity'] += qty
                item['unit_price'] = price
                self.update_cart_table()
                return
                
        # Append new
        self.cart_items.append({
            'product_code': code,
            'product_name': prod['name'],
            'metal': prod['metal'],
            'purity': prod['purity'],
            'quantity': qty,
            'unit_price': price,
            'weight': prod['weight'],
            'category': prod['category']
        })
        
        self.update_cart_table()
        
    def remove_item_from_cart(self):
        selected_row = self.cart_table.currentRow()
        if selected_row < 0:
            QMessageBox.information(self, "Selection Required", "Select an item to remove.")
            return
        self.cart_items.pop(selected_row)
        self.update_cart_table()
        
    def update_cart_table(self):
        self.cart_table.setRowCount(0)
        total_sum = 0.0
        
        for row_idx, item in enumerate(self.cart_items):
            self.cart_table.insertRow(row_idx)
            
            purity_val = f"{item['metal']} {item['purity']}" if item['metal'] != "None" else item['category']
            row_total = item['quantity'] * item['unit_price']
            total_sum += row_total
            
            code_item = QTableWidgetItem(item['product_code'])
            code_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            
            name_item = QTableWidgetItem(item['product_name'])
            pur_item = QTableWidgetItem(purity_val)
            pur_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            
            qty_item = QTableWidgetItem(str(item['quantity']))
            qty_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            
            price_item = QTableWidgetItem(f"Rs{item['unit_price']:,.2f}")
            price_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            
            total_item = QTableWidgetItem(f"Rs{row_total:,.2f}")
            total_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            
            self.cart_table.setItem(row_idx, 0, code_item)
            self.cart_table.setItem(row_idx, 1, name_item)
            self.cart_table.setItem(row_idx, 2, pur_item)
            self.cart_table.setItem(row_idx, 3, qty_item)
            self.cart_table.setItem(row_idx, 4, price_item)
            self.cart_table.setItem(row_idx, 5, total_item)
            
        self.total_lbl.setText(f"Rs{total_sum:,.2f}")
        
        # Calculate estimated profit
        total_cost = 0.0
        for item in self.cart_items:
            qty = item['quantity']
            unit_price = item['unit_price']
            code = item['product_code']
            # Find cost price from loaded inventory if available
            if code in self.all_inventory:
                cost_price = self.all_inventory[code].get('cost_price', unit_price)
            else:
                cost_price = unit_price
            
            if cost_price is None or cost_price == 0.0:
                cost_price = unit_price
                
            total_cost += cost_price * qty
            
        profit = total_sum - total_cost
        profit_pct = (profit / total_cost * 100.0) if total_cost > 0.0 else 0.0
        self.est_profit_lbl.setText(f"Rs{profit:,.2f} ({profit_pct:.1f}%)")
        
        # Default paid to total for new sale
        if not self.invoice_no and self.cash_input.value() == 0.0 and self.metal_input.value() == 0.0:
            self.cash_input.setValue(total_sum)
        self.calculate_balance()
        
    def calculate_balance(self):
        try:
            total_text = self.total_lbl.text().replace("Rs", "").replace(",", "")
            total = float(total_text)
        except ValueError:
            total = 0.0
            
        paid = self.cash_input.value() + self.metal_input.value()
        balance = total - paid
        
        self.balance_lbl.setText(f"Rs{balance:,.2f}")
        if balance > 0:
            self.balance_lbl.setStyleSheet("font-size: 16px; font-weight: bold; color: #E63946;") # Red balance due
        else:
            self.balance_lbl.setStyleSheet("font-size: 16px; font-weight: bold; color: #2e7d32;") # Green balance cleared
            
    def load_sale_data(self):
        """Loads and reverts inventory rules temporarily to load old sale details."""
        sale, items = db_manager.get_sale(self.invoice_no)
        if not sale:
            return
            
        self.inv_input.setText(sale['invoice_no'])
        self.inv_input.setEnabled(False)
        
        # Set Date
        self.date_input.setDate(QDate.fromString(sale['date'], "yyyy-MM-dd"))
        
        # Set Customer
        idx = self.cust_input.findData(sale['customer_id'])
        if idx >= 0:
            self.cust_input.setCurrentIndex(idx)
            
        note_text = sale['notes'] or ""
        import re
        match = re.search(r"^\[Cash:\s*Rs([\d\.]+),\s*Old\s*Metal:\s*Rs([\d\.]+)\]", note_text)
        if match:
            cash_val = float(match.group(1))
            metal_val = float(match.group(2))
            self.cash_input.setValue(cash_val)
            self.metal_input.setValue(metal_val)
            display_notes = note_text[match.end():].strip()
            self.notes_input.setPlainText(display_notes)
        else:
            self.cash_input.setValue(sale['payment_received'])
            self.metal_input.setValue(0.0)
            self.notes_input.setPlainText(note_text)
        
        # Re-populate cart items, increasing stock count virtual values temporarily in combos so it doesn't block loading
        self.cart_items = []
        for item in items:
            p_code = item['product_code']
            # Add to combo box if it's currently hidden because stock is 0
            if p_code in self.all_inventory:
                prod = self.all_inventory[p_code]
                # Adjust virtual quantity limit for this edit session
                prod['quantity'] = prod['quantity'] + item['quantity']
                
                # Re-add item to list if not in combo box
                idx_check = self.prod_input.findData(p_code)
                if idx_check < 0:
                    self.prod_input.addItem(f"{prod['name']} ({p_code}) - Stock: {prod['quantity']}", p_code)
            
            self.cart_items.append({
                'product_code': p_code,
                'product_name': item['product_name'] or p_code,
                'metal': item['metal'],
                'purity': item['purity'],
                'quantity': item['quantity'],
                'unit_price': item['unit_price'],
                'weight': item['weight'],
                'category': item['category']
            })
            
        self.update_cart_table()
        self.calculate_balance()
        
    def save_sale(self):
        invoice_no = self.inv_input.text().strip()
        date_str = self.date_input.date().toString("yyyy-MM-dd")
        customer_id = self.cust_input.currentData()
        notes = self.notes_input.toPlainText().strip()
        
        try:
            total_text = self.total_lbl.text().replace("Rs", "").replace(",", "")
            total_amount = float(total_text)
        except ValueError:
            total_amount = 0.0
            
        cash_amount = self.cash_input.value()
        metal_amount = self.metal_input.value()
        paid_amount = cash_amount + metal_amount
        balance_due = total_amount - paid_amount
        
        # Append breakdown to notes
        breakdown_note = f"[Cash: Rs{cash_amount}, Old Metal: Rs{metal_amount}]"
        notes = f"{breakdown_note} {notes}".strip()
        
        if not invoice_no:
            QMessageBox.warning(self, "Validation Error", "Invoice No is required.")
            return
            
        if not customer_id:
            QMessageBox.warning(self, "Validation Error", "Please select a Customer.")
            return
            
        if not self.cart_items:
            QMessageBox.warning(self, "Validation Error", "Cart is empty. Please add items.")
            return
            
        try:
            # Prep items format for db_manager
            db_items = []
            for item in self.cart_items:
                db_items.append({
                    'product_code': item['product_code'],
                    'quantity': item['quantity'],
                    'unit_price': item['unit_price']
                })
                
            if self.invoice_no:
                # Edit
                db_manager.update_sale(
                    invoice_no, date_str, customer_id, total_amount, paid_amount, balance_due, notes, db_items
                )
            else:
                # Add
                # Verify unique invoice
                existing_sale, _ = db_manager.get_sale(invoice_no)
                if existing_sale:
                    QMessageBox.warning(self, "Validation Error", "Invoice Number already exists.")
                    return
                db_manager.add_sale(
                    invoice_no, date_str, customer_id, total_amount, paid_amount, balance_due, notes, db_items
                )
                
            # Instant Excel Sync
            excel_manager.sync_sale_to_excel(invoice_no)
            
            # Offer Print Invoice
            reply = QMessageBox.question(
                self, "Sale Completed",
                "Invoice saved successfully. Would you like to view/print it?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                # Trigger printing (retrieve synced/created sale rows first)
                s_data, s_items = db_manager.get_sale(invoice_no)
                invoice_printer.print_invoice(self.parent(), s_data, s_items)
                
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Checkout Error", f"Failed to record sale: {e}")


class SalesPage(QWidget):
    """
    Sales Invoices screen.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        # Toolbar
        toolbar = QHBoxLayout()
        self.add_btn = QPushButton("New Sale")
        self.add_btn.setProperty("class", "primary_btn")
        self.add_btn.clicked.connect(self.open_add_dialog)
        
        self.edit_btn = QPushButton("Edit Sale")
        self.edit_btn.setProperty("class", "secondary_btn")
        self.edit_btn.clicked.connect(self.open_edit_dialog)
        
        self.delete_btn = QPushButton("Delete Sale")
        self.delete_btn.setProperty("class", "danger_btn")
        self.delete_btn.clicked.connect(self.delete_selected_sale)
        
        self.print_btn = QPushButton("Print/Preview")
        self.print_btn.setProperty("class", "secondary_btn")
        self.print_btn.clicked.connect(self.print_selected_invoice)
        
        toolbar.addWidget(self.add_btn)
        toolbar.addWidget(self.edit_btn)
        toolbar.addWidget(self.delete_btn)
        toolbar.addWidget(self.print_btn)
        toolbar.addStretch()
        
        layout.addLayout(toolbar)
        
        # Table
        self.table = ModernTable([
            "Invoice No.", "Date", "Customer Name", "Total Amount", "Amount Paid", "Balance Due", "Profit %", "Status"
        ])
        layout.addWidget(self.table)
        
        self.refresh_data()
        
    def refresh_data(self, search_query=None):
        self.table.setRowCount(0)
        sales = db_manager.get_sales(search_query)
        
        for row_idx, sale in enumerate(sales):
            self.table.insertRow(row_idx)
            
            inv_item = QTableWidgetItem(sale['invoice_no'])
            inv_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            
            date_item = QTableWidgetItem(sale['date'])
            date_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            
            cust_item = QTableWidgetItem(sale['customer_name'] or "Walk-in Customer")
            
            total_item = QTableWidgetItem(f"Rs{sale['total_amount']:,.2f}")
            total_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            
            paid_item = QTableWidgetItem(f"Rs{sale['payment_received']:,.2f}")
            paid_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            
            bal_item = QTableWidgetItem(f"Rs{sale['balance_due']:,.2f}")
            bal_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            
            # Calculate Profit % for this sale
            _, s_items = db_manager.get_sale(sale['invoice_no'])
            total_cost = 0.0
            for item in s_items:
                p_code = item['product_code']
                p_info = db_manager.get_product(p_code)
                cost_price = p_info['cost_price'] if (p_info and p_info['cost_price'] is not None) else item['unit_price']
                if cost_price == 0.0:
                    cost_price = item['unit_price']
                total_cost += cost_price * item['quantity']
                
            total_amount = sale['total_amount']
            profit = total_amount - total_cost
            profit_pct = (profit / total_cost * 100.0) if total_cost > 0.0 else 0.0
            profit_item = QTableWidgetItem(f"{profit_pct:.1f}%")
            profit_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            
            # Status text
            status_text = sale['payment_status'] if 'payment_status' in sale.keys() else ('Paid' if sale['balance_due'] <= 0 else ('Unpaid' if sale['payment_received'] == 0 else 'Partial'))
            status_item = QTableWidgetItem(status_text)
            status_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            
            from PyQt6.QtGui import QColor
            if status_text == "Paid":
                status_item.setForeground(QColor("#4CAF50"))
            elif status_text == "Unpaid":
                status_item.setForeground(QColor("#F44336"))
                bal_item.setForeground(QColor("#F44336"))
            else: # Partial
                status_item.setForeground(QColor("#FF9800"))
                bal_item.setForeground(QColor("#FF9800"))
                
            self.table.setItem(row_idx, 0, inv_item)
            self.table.setItem(row_idx, 1, date_item)
            self.table.setItem(row_idx, 2, cust_item)
            self.table.setItem(row_idx, 3, total_item)
            self.table.setItem(row_idx, 4, paid_item)
            self.table.setItem(row_idx, 5, bal_item)
            self.table.setItem(row_idx, 6, profit_item)
            self.table.setItem(row_idx, 7, status_item)
            
        self.table.resizeColumnsToContents()
        
    def set_search_filter(self, text):
        self.refresh_data(text)
        
    def open_add_dialog(self):
        dlg = SaleDialog(parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.refresh_data()
        dlg.deleteLater()
            
    def open_edit_dialog(self):
        selected_row = self.table.currentRow()
        if selected_row < 0:
            QMessageBox.information(self, "Selection Required", "Select an invoice to edit.")
            return
            
        inv_no = self.table.item(selected_row, 0).text()
        dlg = SaleDialog(invoice_no=inv_no, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.refresh_data()
        dlg.deleteLater()
            
    def delete_selected_sale(self):
        selected_row = self.table.currentRow()
        if selected_row < 0:
            QMessageBox.information(self, "Selection Required", "Select an invoice to delete.")
            return
            
        inv_no = self.table.item(selected_row, 0).text()
        date_str = self.table.item(selected_row, 1).text()
        
        reply = QMessageBox.question(
            self, "Confirm Delete",
            f"Are you sure you want to delete Invoice '{inv_no}'?\nWarning: This will restock inventory items, reduce the customer's balance, and delete Excel report row.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                db_manager.delete_sale(inv_no)
                excel_manager.delete_sale_from_excel(inv_no, date_str)
                self.refresh_data()
            except Exception as e:
                QMessageBox.critical(self, "Database Error", f"Could not delete sale: {e}")
                
    def print_selected_invoice(self):
        selected_row = self.table.currentRow()
        if selected_row < 0:
            QMessageBox.information(self, "Selection Required", "Select an invoice to print.")
            return
            
        inv_no = self.table.item(selected_row, 0).text()
        s_data, s_items = db_manager.get_sale(inv_no)
        if s_data:
            invoice_printer.print_invoice(self, s_data, s_items)
