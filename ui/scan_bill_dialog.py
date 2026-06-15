from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, 
    QTableWidget, QTableWidgetItem, QFileDialog, QMessageBox,
    QComboBox, QHeaderView, QLineEdit, QFormLayout
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
import os
from datetime import datetime

from scanner import parse_bill_image
import db_manager

class ScanBillDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Scan Bill / Photo")
        self.resize(900, 700)
        
        self.image_path = None
        self.scanned_items = []
        
        self.init_ui()
        self.load_parties()
        
    def init_ui(self):
        main_layout = QVBoxLayout(self)
        
        # --- Top Section: Image Selection ---
        top_layout = QHBoxLayout()
        
        self.btn_select_image = QPushButton("Select Image")
        self.btn_select_image.setProperty("class", "primary_btn")
        self.btn_select_image.clicked.connect(self.select_image)
        
        self.lbl_image_path = QLabel("No image selected")
        self.btn_scan = QPushButton("Scan Image")
        self.btn_scan.setProperty("class", "primary_btn")
        self.btn_scan.clicked.connect(self.scan_image)
        self.btn_scan.setEnabled(False)
        
        top_layout.addWidget(self.btn_select_image)
        top_layout.addWidget(self.lbl_image_path)
        top_layout.addStretch()
        top_layout.addWidget(self.btn_scan)
        
        main_layout.addLayout(top_layout)
        
        # --- Middle Section: Preview & Table ---
        mid_layout = QHBoxLayout()
        
        # Image Preview
        self.lbl_preview = QLabel("Image Preview")
        self.lbl_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_preview.setFixedSize(300, 400)
        self.lbl_preview.setStyleSheet("border: 1px solid #ccc; background-color: #f0f0f0;")
        mid_layout.addWidget(self.lbl_preview)
        
        # Table Layout
        table_layout = QVBoxLayout()
        
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Product Code / Name", "Quantity", "Unit Price", "Total"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.itemChanged.connect(self.on_table_item_changed)
        
        table_layout.addWidget(self.table)
        
        btn_layout = QHBoxLayout()
        self.btn_add_row = QPushButton("+ Add Row")
        self.btn_add_row.clicked.connect(self.add_row)
        self.btn_remove_row = QPushButton("- Remove Row")
        self.btn_remove_row.clicked.connect(self.remove_row)
        btn_layout.addWidget(self.btn_add_row)
        btn_layout.addWidget(self.btn_remove_row)
        btn_layout.addStretch()
        
        table_layout.addLayout(btn_layout)
        mid_layout.addLayout(table_layout)
        
        main_layout.addLayout(mid_layout)
        
        # --- Bottom Section: Transaction Details ---
        bottom_layout = QFormLayout()
        
        self.combo_type = QComboBox()
        self.combo_type.addItems(["Sale", "Purchase"])
        self.combo_type.currentTextChanged.connect(self.on_type_changed)
        
        self.combo_party = QComboBox()
        
        self.input_invoice = QLineEdit()
        self.input_invoice.setPlaceholderText("Invoice No. (Auto for Sale)")
        
        self.input_paid = QLineEdit("0")
        self.input_paid.setPlaceholderText("Amount Paid")
        
        bottom_layout.addRow("Transaction Type:", self.combo_type)
        bottom_layout.addRow("Party (Customer/Supplier):", self.combo_party)
        bottom_layout.addRow("Invoice/Bill No:", self.input_invoice)
        bottom_layout.addRow("Payment Paid/Received:", self.input_paid)
        
        main_layout.addLayout(bottom_layout)
        
        # Total Label and Save
        action_layout = QHBoxLayout()
        self.lbl_total = QLabel("Total Amount: 0.00")
        self.lbl_total.setStyleSheet("font-weight: bold; font-size: 16px;")
        
        self.btn_save = QPushButton("Save Transaction")
        self.btn_save.setProperty("class", "primary_btn")
        self.btn_save.clicked.connect(self.save_transaction)
        
        action_layout.addWidget(self.lbl_total)
        action_layout.addStretch()
        action_layout.addWidget(self.btn_save)
        
        main_layout.addLayout(action_layout)
        
    def select_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select Bill Image", "", "Images (*.png *.jpg *.jpeg)")
        if path:
            self.image_path = path
            self.lbl_image_path.setText(os.path.basename(path))
            
            pixmap = QPixmap(path)
            self.lbl_preview.setPixmap(pixmap.scaled(self.lbl_preview.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
            self.btn_scan.setEnabled(True)
            
    def scan_image(self):
        if not self.image_path:
            return
            
        self.btn_scan.setText("Scanning...")
        self.btn_scan.setEnabled(False)
        self.repaint()
        
        self.scanned_items = parse_bill_image(self.image_path)
        
        self.table.blockSignals(True)
        self.table.setRowCount(0)
        for item in self.scanned_items:
            self.add_row(item['name'], item['quantity'], item['price'])
        self.table.blockSignals(False)
        
        self.calculate_total()
        
        self.btn_scan.setText("Scan Image")
        self.btn_scan.setEnabled(True)
        
        if not self.scanned_items:
            QMessageBox.information(self, "Scan Result", "No items could be extracted automatically. Please add rows manually.")
            
    def add_row(self, name="", qty=1, price=0.0):
        row = self.table.rowCount()
        self.table.insertRow(row)
        
        self.table.setItem(row, 0, QTableWidgetItem(str(name)))
        self.table.setItem(row, 1, QTableWidgetItem(str(qty)))
        self.table.setItem(row, 2, QTableWidgetItem(str(price)))
        
        total = qty * price
        item_total = QTableWidgetItem(f"{total:.2f}")
        item_total.setFlags(item_total.flags() & ~Qt.ItemFlag.ItemIsEditable)
        self.table.setItem(row, 3, item_total)
        
    def remove_row(self):
        current_row = self.table.currentRow()
        if current_row >= 0:
            self.table.removeRow(current_row)
            self.calculate_total()
            
    def on_table_item_changed(self, item):
        self.calculate_total()
        
    def calculate_total(self):
        total = 0.0
        self.table.blockSignals(True)
        for row in range(self.table.rowCount()):
            try:
                qty = float(self.table.item(row, 1).text() or 0)
                price = float(self.table.item(row, 2).text() or 0)
                row_total = qty * price
                self.table.setItem(row, 3, QTableWidgetItem(f"{row_total:.2f}"))
                total += row_total
            except ValueError:
                pass
        self.table.blockSignals(False)
        self.lbl_total.setText(f"Total Amount: {total:.2f}")
        return total
        
    def load_parties(self):
        self.combo_party.clear()
        if self.combo_type.currentText() == "Sale":
            parties = db_manager.get_customers()
        else:
            parties = db_manager.get_suppliers()
            
        for party in parties:
            self.combo_party.addItem(party['name'], party['id'])
            
    def on_type_changed(self, text):
        self.load_parties()
        if text == "Sale":
            self.input_invoice.setPlaceholderText("Invoice No. (Auto)")
        else:
            self.input_invoice.setPlaceholderText("Supplier Bill No.")
            
    def save_transaction(self):
        if self.table.rowCount() == 0:
            QMessageBox.warning(self, "Error", "No items to save.")
            return
            
        party_id = self.combo_party.currentData()
        if not party_id:
            QMessageBox.warning(self, "Error", "Please select a party.")
            return
            
        total = self.calculate_total()
        try:
            paid = float(self.input_paid.text() or 0)
        except ValueError:
            QMessageBox.warning(self, "Error", "Invalid payment amount.")
            return
            
        balance = total - paid
        date_str = datetime.now().strftime("%Y-%m-%d")
        inv_no = self.input_invoice.text().strip()
        
        items = []
        for row in range(self.table.rowCount()):
            name_or_code = self.table.item(row, 0).text()
            try:
                qty = int(self.table.item(row, 1).text() or 0)
                price = float(self.table.item(row, 2).text() or 0)
            except ValueError:
                QMessageBox.warning(self, "Error", "Invalid quantity or price in table.")
                return
            items.append({"product_code": name_or_code, "name": name_or_code, "quantity": qty, "unit_price": price})
            
        trans_type = self.combo_type.currentText()
        
        try:
            if trans_type == "Sale":
                if not inv_no:
                    # Generate simple invoice number
                    inv_no = f"INV-{datetime.now().strftime('%Y%m%d%H%M%S')}"
                    
                # Note: For sales, DB requires exact product_code.
                # If product_code is a name and not found, add_sale will fail.
                # In a real scenario, user should select existing product codes or we create them.
                # Here we assume the user corrected the Product Code column to match inventory.
                db_manager.add_sale(inv_no, date_str, party_id, total, paid, balance, "Scanned Sale", items)
                
                # Sync Excel
                import excel_manager
                excel_manager.sync_sale_to_excel(inv_no)
                
            else:
                if not inv_no:
                    QMessageBox.warning(self, "Error", "Please provide the supplier bill number.")
                    return
                # Add bulk purchase
                db_manager.add_purchase_bulk(inv_no, date_str, party_id, total, paid, balance, "Scanned Purchase", items)
                
            QMessageBox.information(self, "Success", f"{trans_type} saved successfully.")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Database Error", str(e))
