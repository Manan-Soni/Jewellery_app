from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidgetItem,
    QMessageBox, QDialog, QDialogButtonBox, QGridLayout, QLineEdit,
    QLabel, QSplitter, QFrame, QComboBox, QSpinBox, QDoubleSpinBox
)
from PyQt6.QtCore import Qt
import db_manager
from ui.components import ModernTable, create_form_group
from ui.customers_page import RecordPaymentDialog

class PurchaseDialog(QDialog):
    """Dialog to manually register a purchase / restock from a supplier."""
    def __init__(self, supplier_id, parent=None):
        super().__init__(parent)
        self.supplier_id = supplier_id
        self.setWindowTitle("Register Purchase")
        self.resize(350, 420)
        self.init_ui()
        self.load_inventory()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        grid = QGridLayout()
        
        self.prod_input = QComboBox()
        self.qty_input = QSpinBox()
        self.qty_input.setRange(1, 99999)
        
        self.cost_input = QDoubleSpinBox()
        self.cost_input.setRange(0.0, 9999999.0)
        self.cost_input.setPrefix("Rs ")
        self.cost_input.valueChanged.connect(self.calculate_balance)
        
        self.payment_input = QDoubleSpinBox()
        self.payment_input.setRange(0.0, 9999999.0)
        self.payment_input.setPrefix("Rs ")
        self.payment_input.valueChanged.connect(self.calculate_balance)
        
        self.balance_input = QDoubleSpinBox()
        self.balance_input.setRange(0.0, 9999999.0)
        self.balance_input.setPrefix("Rs ")
        self.balance_input.setEnabled(False)
        
        self.status_tag = QLabel("Unpaid")
        self.status_tag.setStyleSheet("font-weight: bold; color: #F44336;")
        
        grid.addWidget(create_form_group("Select Product", self.prod_input), 0, 0)
        grid.addWidget(create_form_group("Quantity", self.qty_input), 1, 0)
        grid.addWidget(create_form_group("Total Cost (For all qty)", self.cost_input), 2, 0)
        grid.addWidget(create_form_group("Payment Made", self.payment_input), 3, 0)
        grid.addWidget(create_form_group("Balance Due", self.balance_input), 4, 0)
        
        status_group = QWidget()
        status_lay = QHBoxLayout(status_group)
        status_lay.setContentsMargins(0, 0, 0, 0)
        status_lbl = QLabel("Payment Status:")
        status_lbl.setStyleSheet("font-weight: 600; font-size: 11px; color: #888888; text-transform: uppercase;")
        status_lay.addWidget(status_lbl)
        status_lay.addWidget(self.status_tag)
        status_lay.addStretch()
        grid.addWidget(status_group, 5, 0)
        
        layout.addLayout(grid)
        
        self.button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        self.button_box.accepted.connect(self.save)
        self.button_box.rejected.connect(self.reject)
        self.button_box.button(QDialogButtonBox.StandardButton.Save).setProperty("class", "primary_btn")
        self.button_box.button(QDialogButtonBox.StandardButton.Cancel).setProperty("class", "secondary_btn")
        layout.addWidget(self.button_box)
        
    def calculate_balance(self):
        total_cost = self.cost_input.value()
        payment_made = self.payment_input.value()
        balance_due = total_cost - payment_made
        self.balance_input.setValue(max(0.0, balance_due))
        
        if balance_due <= 0.0:
            self.status_tag.setText("Paid")
            self.status_tag.setStyleSheet("font-weight: bold; color: #4CAF50;")
        elif payment_made == 0.0:
            self.status_tag.setText("Unpaid")
            self.status_tag.setStyleSheet("font-weight: bold; color: #F44336;")
        else:
            self.status_tag.setText("Partial")
            self.status_tag.setStyleSheet("font-weight: bold; color: #FF9800;")
            
    def load_inventory(self):
        products = db_manager.get_inventory()
        for p in products:
            self.prod_input.addItem(f"{p['name']} ({p['product_code']})", p['product_code'])
            
    def save(self):
        code = self.prod_input.currentData()
        qty = self.qty_input.value()
        total_cost = self.cost_input.value()
        payment_made = self.payment_input.value()
        
        if not code:
            QMessageBox.warning(self, "Error", "Please select a product.")
            return
            
        try:
            # We ask for total cost to make it easier, but we need cost_price per unit for DB
            cost_price = total_cost / qty if qty > 0 else 0
            db_manager.record_supplier_purchase(self.supplier_id, code, qty, cost_price, payment_made)
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Database Error", f"Failed to record purchase: {e}")

class SupplierDetailsDialog(QDialog):
    """Add/Edit Supplier information."""
    def __init__(self, supplier_id=None, parent=None):
        super().__init__(parent)
        self.supplier_id = supplier_id
        self.setWindowTitle("Add Supplier" if not supplier_id else "Edit Supplier Details")
        self.resize(350, 320)
        self.init_ui()
        if supplier_id:
            self.load_supplier_data()
            
    def init_ui(self):
        layout = QVBoxLayout(self)
        grid = QGridLayout()
        
        self.name_input = QLineEdit()
        self.phone_input = QLineEdit()
        self.email_input = QLineEdit()
        self.address_input = QLineEdit()
        
        grid.addWidget(create_form_group("Supplier Name *", self.name_input), 0, 0)
        grid.addWidget(create_form_group("Phone Number", self.phone_input), 1, 0)
        grid.addWidget(create_form_group("Email Address", self.email_input), 2, 0)
        grid.addWidget(create_form_group("Address", self.address_input), 3, 0)
        
        layout.addLayout(grid)
        
        self.button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        self.button_box.accepted.connect(self.save)
        self.button_box.rejected.connect(self.reject)
        
        self.button_box.button(QDialogButtonBox.StandardButton.Save).setProperty("class", "primary_btn")
        self.button_box.button(QDialogButtonBox.StandardButton.Cancel).setProperty("class", "secondary_btn")
        
        layout.addWidget(self.button_box)
        
    def load_supplier_data(self):
        sup = db_manager.get_supplier(self.supplier_id)
        if sup:
            self.name_input.setText(sup['name'])
            self.phone_input.setText(sup['phone'] or "")
            self.email_input.setText(sup['email'] or "")
            self.address_input.setText(sup['address'] or "")
            
    def save(self):
        name = self.name_input.text().strip()
        phone = self.phone_input.text().strip()
        email = self.email_input.text().strip()
        address = self.address_input.text().strip()
        
        if not name:
            QMessageBox.warning(self, "Validation Error", "Name is required.")
            return
            
        try:
            if self.supplier_id:
                db_manager.update_supplier(self.supplier_id, name, phone, email, address)
            else:
                db_manager.add_supplier(name, phone, email, address)
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Database Error", f"Error saving supplier: {e}")


class SuppliersPage(QWidget):
    """
    Suppliers management layout with ledger tracking.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.selected_sup_id = None
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        # Splitter to divide Supplier List and Details Ledger
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # --- LEFT PANEL: Supplier List ---
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 10, 0)
        
        list_toolbar = QHBoxLayout()
        self.add_btn = QPushButton("Add Supplier")
        self.add_btn.setProperty("class", "primary_btn")
        self.add_btn.clicked.connect(self.open_add_dialog)
        list_toolbar.addWidget(self.add_btn)
        list_toolbar.addStretch()
        left_layout.addLayout(list_toolbar)
        
        self.sup_table = ModernTable(["ID", "Supplier Name", "Phone", "Outstanding Payables"])
        self.sup_table.itemSelectionChanged.connect(self.on_supplier_selected)
        left_layout.addWidget(self.sup_table)
        
        splitter.addWidget(left_widget)
        
        # --- RIGHT PANEL: Ledger & Actions ---
        right_frame = QFrame()
        right_frame.setFrameShape(QFrame.Shape.StyledPanel)
        right_frame.setStyleSheet("border-radius: 8px;")
        
        self.right_layout = QVBoxLayout(right_frame)
        self.right_layout.setContentsMargins(15, 15, 15, 15)
        self.right_layout.setSpacing(15)
        
        # Placeholders
        self.no_selection_lbl = QLabel("Select a Supplier to view purchase ledgers.")
        self.no_selection_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.right_layout.addWidget(self.no_selection_lbl)
        
        # Detail controls container (initially hidden)
        self.details_container = QWidget()
        details_layout = QVBoxLayout(self.details_container)
        details_layout.setContentsMargins(0, 0, 0, 0)
        details_layout.setSpacing(12)
        
        # Info summary label
        self.info_card = QFrame()
        self.info_card.setObjectName("stat_card")
        self.info_card.setProperty("class", "stat_card")
        info_card_layout = QGridLayout(self.info_card)
        
        self.sup_name_lbl = QLabel("Name:")
        self.sup_name_lbl.setStyleSheet("font-size: 16px; font-weight: bold; color: #D4AF37;")
        self.sup_phone_lbl = QLabel("Phone:")
        self.sup_bal_lbl = QLabel("Outstanding Payables: Rs0.00")
        self.sup_bal_lbl.setStyleSheet("font-weight: bold;")
        
        info_card_layout.addWidget(self.sup_name_lbl, 0, 0)
        info_card_layout.addWidget(self.sup_phone_lbl, 0, 1)
        info_card_layout.addWidget(self.sup_bal_lbl, 1, 0, 1, 2)
        
        details_layout.addWidget(self.info_card)
        
        # Action buttons
        actions_layout = QHBoxLayout()
        self.pay_btn = QPushButton("Record Payment")
        self.pay_btn.setProperty("class", "primary_btn")
        self.pay_btn.clicked.connect(self.record_payment)
        
        self.add_purchase_btn = QPushButton("Add Purchase")
        self.add_purchase_btn.setProperty("class", "primary_btn")
        self.add_purchase_btn.clicked.connect(self.add_direct_purchase)
        
        self.edit_btn = QPushButton("Edit Info")
        self.edit_btn.setProperty("class", "secondary_btn")
        self.edit_btn.clicked.connect(self.open_edit_dialog)
        
        self.delete_btn = QPushButton("Delete")
        self.delete_btn.setProperty("class", "danger_btn")
        self.delete_btn.clicked.connect(self.delete_supplier)
        
        actions_layout.addWidget(self.pay_btn)
        actions_layout.addWidget(self.add_purchase_btn)
        actions_layout.addWidget(self.edit_btn)
        actions_layout.addWidget(self.delete_btn)
        actions_layout.addStretch()
        
        details_layout.addLayout(actions_layout)
        
        # Ledger Table
        ledger_title = QLabel("Account Ledger (Statement)")
        ledger_title.setStyleSheet("font-weight: bold; margin-top: 10px; font-size: 13px;")
        details_layout.addWidget(ledger_title)
        
        self.ledger_table = ModernTable(["Date", "Type", "Reference", "Dr (Payment Made)", "Cr (Purchase)", "Balance", "Notes"])
        details_layout.addWidget(self.ledger_table)
        
        self.right_layout.addWidget(self.details_container)
        self.details_container.hide()
        
        splitter.addWidget(right_frame)
        splitter.setSizes([350, 600])
        
        layout.addWidget(splitter)
        self.refresh_data()
        
    def refresh_data(self, search_query=None):
        self.sup_table.setRowCount(0)
        suppliers = db_manager.get_suppliers(search_query)
        
        for row_idx, s in enumerate(suppliers):
            self.sup_table.insertRow(row_idx)
            
            id_item = QTableWidgetItem(str(s['id']))
            id_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            
            name_item = QTableWidgetItem(s['name'])
            phone_item = QTableWidgetItem(s['phone'] or "-")
            phone_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            
            bal_item = QTableWidgetItem(f"Rs{s['outstanding_balance']:,.2f}")
            bal_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            
            if s['outstanding_balance'] > 0:
                bal_item.setForeground(Qt.GlobalColor.red)
                
            self.sup_table.setItem(row_idx, 0, id_item)
            self.sup_table.setItem(row_idx, 1, name_item)
            self.sup_table.setItem(row_idx, 2, phone_item)
            self.sup_table.setItem(row_idx, 3, bal_item)
            
        self.sup_table.resizeColumnsToContents()
        
        if self.selected_sup_id:
            self.load_supplier_details(self.selected_sup_id)
            
    def set_search_filter(self, text):
        self.refresh_data(text)
        
    def on_supplier_selected(self):
        selected_rows = self.sup_table.selectedItems()
        if not selected_rows:
            self.selected_sup_id = None
            self.details_container.hide()
            self.no_selection_lbl.show()
            return
            
        sup_id = int(self.sup_table.item(self.sup_table.currentRow(), 0).text())
        self.selected_sup_id = sup_id
        self.load_supplier_details(sup_id)
        
    def load_supplier_details(self, sup_id):
        self.no_selection_lbl.hide()
        self.details_container.show()
        
        sup = db_manager.get_supplier(sup_id)
        if not sup:
            return
            
        self.sup_name_lbl.setText(f"Name: {sup['name']}")
        self.sup_phone_lbl.setText(f"Phone: {sup['phone'] or 'N/A'}")
        
        bal_text = f"Outstanding Payables: Rs{sup['outstanding_balance']:,.2f}"
        self.sup_bal_lbl.setText(bal_text)
        if sup['outstanding_balance'] > 0:
            self.sup_bal_lbl.setStyleSheet("font-size: 13px; font-weight: bold; color: #E63946;")
        else:
            self.sup_bal_lbl.setStyleSheet("font-size: 13px; font-weight: bold; color: #2e7d32;")
            
        # Load Ledger
        self.ledger_table.setRowCount(0)
        ledger = db_manager.get_supplier_ledger(sup_id)
        
        for row_idx, r in enumerate(ledger):
            self.ledger_table.insertRow(row_idx)
            
            date_item = QTableWidgetItem(r['date'])
            date_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            
            type_item = QTableWidgetItem(r['type'])
            type_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            
            ref_item = QTableWidgetItem(r['ref'])
            ref_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            
            dr_item = QTableWidgetItem(f"Rs{r['debit']:,.2f}" if r['debit'] > 0 else "-")
            dr_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            if r['debit'] > 0:
                dr_item.setForeground(Qt.GlobalColor.green)
                
            cr_item = QTableWidgetItem(f"Rs{r['credit']:,.2f}" if r['credit'] > 0 else "-")
            cr_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            
            bal_item = QTableWidgetItem(f"Rs{r['balance']:,.2f}")
            bal_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            if r['balance'] > 0:
                bal_item.setForeground(Qt.GlobalColor.red)
                
            notes_item = QTableWidgetItem(r['notes'] or "")
            
            self.ledger_table.setItem(row_idx, 0, date_item)
            self.ledger_table.setItem(row_idx, 1, type_item)
            self.ledger_table.setItem(row_idx, 2, ref_item)
            self.ledger_table.setItem(row_idx, 3, dr_item)
            self.ledger_table.setItem(row_idx, 4, cr_item)
            self.ledger_table.setItem(row_idx, 5, bal_item)
            self.ledger_table.setItem(row_idx, 6, notes_item)
            
        self.ledger_table.resizeColumnsToContents()
        
    def open_add_dialog(self):
        dlg = SupplierDetailsDialog(parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.refresh_data()
            
    def open_edit_dialog(self):
        if not self.selected_sup_id:
            return
        dlg = SupplierDetailsDialog(supplier_id=self.selected_sup_id, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.refresh_data()
            
    def delete_supplier(self):
        if not self.selected_sup_id:
            return
            
        sup = db_manager.get_supplier(self.selected_sup_id)
        if not sup:
            return
            
        reply = QMessageBox.question(
            self, "Confirm Delete",
            f"Are you sure you want to delete supplier '{sup['name']}'?\nAll linked transactions will lose supplier mapping.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                db_manager.delete_supplier(self.selected_sup_id)
                self.selected_sup_id = None
                self.refresh_data()
            except Exception as e:
                QMessageBox.critical(self, "Database Error", f"Could not delete supplier: {e}")
                
    def record_payment(self):
        if not self.selected_sup_id:
            return
        sup = db_manager.get_supplier(self.selected_sup_id)
        dlg = RecordPaymentDialog('supplier', self.selected_sup_id, sup['name'], parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.refresh_data()
            
    def add_direct_purchase(self):
        if not self.selected_sup_id:
            return
        dlg = PurchaseDialog(self.selected_sup_id, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.refresh_data()
        dlg.deleteLater()
