from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidgetItem,
    QMessageBox, QDialog, QDialogButtonBox, QGridLayout, QLineEdit,
    QComboBox, QDoubleSpinBox, QLabel, QTextEdit, QSplitter, QFrame, QDateEdit
)
from PyQt6.QtCore import Qt, QDate
import db_manager
from ui.components import ModernTable, create_form_group
from ui.sales_page import SaleDialog

class RecordPaymentDialog(QDialog):
    """Dialog to manually record a payment from a customer."""
    def __init__(self, party_type, party_id, party_name, parent=None):
        super().__init__(parent)
        self.party_type = party_type # 'customer' or 'supplier'
        self.party_id = party_id
        self.setWindowTitle(f"Record Payment - {party_name}")
        self.resize(350, 300)
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        grid = QGridLayout()
        
        self.date_input = QDateEdit()
        self.date_input.setCalendarPopup(True)
        self.date_input.setDate(QDate.currentDate())
        
        self.amount_input = QDoubleSpinBox()
        self.amount_input.setRange(0.01, 9999999.0)
        self.amount_input.setPrefix("Rs")
        
        self.method_input = QComboBox()
        self.method_input.addItems(["Cash", "Bank Transfer", "Credit/Debit Card", "Check", "UPI/Online"])
        
        self.notes_input = QTextEdit()
        self.notes_input.setPlaceholderText("Optional payment notes...")
        self.notes_input.setMaximumHeight(85)
        
        grid.addWidget(create_form_group("Payment Date", self.date_input), 0, 0)
        grid.addWidget(create_form_group("Amount", self.amount_input), 1, 0)
        grid.addWidget(create_form_group("Payment Method", self.method_input), 2, 0)
        grid.addWidget(create_form_group("Notes", self.notes_input), 3, 0)
        
        layout.addLayout(grid)
        
        self.button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        self.button_box.accepted.connect(self.save_payment)
        self.button_box.rejected.connect(self.reject)
        
        self.button_box.button(QDialogButtonBox.StandardButton.Save).setProperty("class", "primary_btn")
        self.button_box.button(QDialogButtonBox.StandardButton.Cancel).setProperty("class", "secondary_btn")
        
        layout.addWidget(self.button_box)
        
    def save_payment(self):
        date_str = self.date_input.date().toString("yyyy-MM-dd")
        amount = self.amount_input.value()
        method = self.method_input.currentText()
        notes = self.notes_input.toPlainText().strip()
        
        try:
            db_manager.add_payment(date_str, self.party_type, self.party_id, amount, method, None, notes)
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Database Error", f"Failed to save payment: {e}")


class CustomerDetailsDialog(QDialog):
    """Add/Edit Customer information."""
    def __init__(self, customer_id=None, parent=None):
        super().__init__(parent)
        self.customer_id = customer_id
        self.setWindowTitle("Add Customer" if not customer_id else "Edit Customer Details")
        self.resize(350, 320)
        self.init_ui()
        if customer_id:
            self.load_customer_data()
            
    def init_ui(self):
        layout = QVBoxLayout(self)
        grid = QGridLayout()
        
        self.name_input = QLineEdit()
        self.phone_input = QLineEdit()
        self.email_input = QLineEdit()
        self.address_input = QLineEdit()
        
        grid.addWidget(create_form_group("Customer Name *", self.name_input), 0, 0)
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
        
    def load_customer_data(self):
        cust = db_manager.get_customer(self.customer_id)
        if cust:
            self.name_input.setText(cust['name'])
            self.phone_input.setText(cust['phone'] or "")
            self.email_input.setText(cust['email'] or "")
            self.address_input.setText(cust['address'] or "")
            
    def save(self):
        name = self.name_input.text().strip()
        phone = self.phone_input.text().strip()
        email = self.email_input.text().strip()
        address = self.address_input.text().strip()
        
        if not name:
            QMessageBox.warning(self, "Validation Error", "Name is required.")
            return
            
        try:
            if self.customer_id:
                db_manager.update_customer(self.customer_id, name, phone, email, address)
            else:
                db_manager.add_customer(name, phone, email, address)
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Database Error", f"Error saving customer: {e}")


class CustomersPage(QWidget):
    """
    Customers management layout with dual-panel layout.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.selected_cust_id = None
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        # Splitter to divide Customer List and Details Ledger
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # --- LEFT PANEL: Customer List ---
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 10, 0)
        
        list_toolbar = QHBoxLayout()
        self.add_btn = QPushButton("Add Customer")
        self.add_btn.setProperty("class", "primary_btn")
        self.add_btn.clicked.connect(self.open_add_dialog)
        list_toolbar.addWidget(self.add_btn)
        list_toolbar.addStretch()
        left_layout.addLayout(list_toolbar)
        
        self.cust_table = ModernTable(["ID", "Customer Name", "Phone", "Outstanding Bal"])
        self.cust_table.itemSelectionChanged.connect(self.on_customer_selected)
        left_layout.addWidget(self.cust_table)
        
        splitter.addWidget(left_widget)
        
        # --- RIGHT PANEL: Ledger & Actions ---
        right_frame = QFrame()
        right_frame.setFrameShape(QFrame.Shape.StyledPanel)
        right_frame.setStyleSheet("border-radius: 8px;")
        
        self.right_layout = QVBoxLayout(right_frame)
        self.right_layout.setContentsMargins(15, 15, 15, 15)
        self.right_layout.setSpacing(15)
        
        # Placeholders
        self.no_selection_lbl = QLabel("Select a Customer to view ledger transactions.")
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
        
        self.cust_name_lbl = QLabel("Name:")
        self.cust_name_lbl.setStyleSheet("font-size: 16px; font-weight: bold; color: #D4AF37;")
        self.cust_phone_lbl = QLabel("Phone:")
        self.cust_bal_lbl = QLabel("Outstanding Bal: Rs0.00")
        self.cust_bal_lbl.setStyleSheet("font-weight: bold;")
        
        info_card_layout.addWidget(self.cust_name_lbl, 0, 0)
        info_card_layout.addWidget(self.cust_phone_lbl, 0, 1)
        info_card_layout.addWidget(self.cust_bal_lbl, 1, 0, 1, 2)
        
        details_layout.addWidget(self.info_card)
        
        # Action buttons
        actions_layout = QHBoxLayout()
        self.pay_btn = QPushButton("Record Payment")
        self.pay_btn.setProperty("class", "primary_btn")
        self.pay_btn.clicked.connect(self.record_payment)
        
        self.add_sale_btn = QPushButton("Add Sale")
        self.add_sale_btn.setProperty("class", "primary_btn")
        self.add_sale_btn.clicked.connect(self.add_direct_sale)
        
        self.edit_btn = QPushButton("Edit Info")
        self.edit_btn.setProperty("class", "secondary_btn")
        self.edit_btn.clicked.connect(self.open_edit_dialog)
        
        self.delete_btn = QPushButton("Delete")
        self.delete_btn.setProperty("class", "danger_btn")
        self.delete_btn.clicked.connect(self.delete_customer)
        
        actions_layout.addWidget(self.pay_btn)
        actions_layout.addWidget(self.add_sale_btn)
        actions_layout.addWidget(self.edit_btn)
        actions_layout.addWidget(self.delete_btn)
        actions_layout.addStretch()
        
        details_layout.addLayout(actions_layout)
        
        # Ledger Table
        ledger_title = QLabel("Account Ledger (Statement)")
        ledger_title.setStyleSheet("font-weight: bold; margin-top: 10px; font-size: 13px;")
        details_layout.addWidget(ledger_title)
        
        self.ledger_table = ModernTable(["Date", "Type", "Reference", "Dr (Sale)", "Cr (Payment)", "Balance", "Notes"])
        details_layout.addWidget(self.ledger_table)
        
        self.right_layout.addWidget(self.details_container)
        self.details_container.hide()
        
        splitter.addWidget(right_frame)
        splitter.setSizes([350, 600])
        
        layout.addWidget(splitter)
        self.refresh_data()
        
    def refresh_data(self, search_query=None):
        self.cust_table.setRowCount(0)
        customers = db_manager.get_customers(search_query)
        
        for row_idx, c in enumerate(customers):
            self.cust_table.insertRow(row_idx)
            
            id_item = QTableWidgetItem(str(c['id']))
            id_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            
            name_item = QTableWidgetItem(c['name'])
            phone_item = QTableWidgetItem(c['phone'] or "-")
            phone_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            
            bal_item = QTableWidgetItem(f"Rs{c['outstanding_balance']:,.2f}")
            bal_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            
            if c['outstanding_balance'] > 0:
                bal_item.setForeground(Qt.GlobalColor.red)
                
            self.cust_table.setItem(row_idx, 0, id_item)
            self.cust_table.setItem(row_idx, 1, name_item)
            self.cust_table.setItem(row_idx, 2, phone_item)
            self.cust_table.setItem(row_idx, 3, bal_item)
            
        self.cust_table.resizeColumnsToContents()
        
        # If a customer was previously selected, reload details
        if self.selected_cust_id:
            self.load_customer_details(self.selected_cust_id)
            
    def set_search_filter(self, text):
        self.refresh_data(text)
        
    def on_customer_selected(self):
        selected_rows = self.cust_table.selectedItems()
        if not selected_rows:
            self.selected_cust_id = None
            self.details_container.hide()
            self.no_selection_lbl.show()
            return
            
        # First column is ID
        cust_id = int(self.cust_table.item(self.cust_table.currentRow(), 0).text())
        self.selected_cust_id = cust_id
        self.load_customer_details(cust_id)
        
    def load_customer_details(self, cust_id):
        self.no_selection_lbl.hide()
        self.details_container.show()
        
        cust = db_manager.get_customer(cust_id)
        if not cust:
            return
            
        self.cust_name_lbl.setText(f"Name: {cust['name']}")
        self.cust_phone_lbl.setText(f"Phone: {cust['phone'] or 'N/A'}")
        
        bal_text = f"Outstanding Balance: Rs{cust['outstanding_balance']:,.2f}"
        self.cust_bal_lbl.setText(bal_text)
        if cust['outstanding_balance'] > 0:
            self.cust_bal_lbl.setStyleSheet("font-size: 13px; font-weight: bold; color: #E63946;")
        else:
            self.cust_bal_lbl.setStyleSheet("font-size: 13px; font-weight: bold; color: #2e7d32;")
            
        # Load Ledger Table
        self.ledger_table.setRowCount(0)
        ledger = db_manager.get_customer_ledger(cust_id)
        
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
            
            cr_item = QTableWidgetItem(f"Rs{r['credit']:,.2f}" if r['credit'] > 0 else "-")
            cr_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            if r['credit'] > 0:
                cr_item.setForeground(Qt.GlobalColor.green)
                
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
        dlg = CustomerDetailsDialog(parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.refresh_data()
            
    def open_edit_dialog(self):
        if not self.selected_cust_id:
            return
        dlg = CustomerDetailsDialog(customer_id=self.selected_cust_id, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.refresh_data()
            
    def delete_customer(self):
        if not self.selected_cust_id:
            return
            
        cust = db_manager.get_customer(self.selected_cust_id)
        if not cust:
            return
            
        reply = QMessageBox.question(
            self, "Confirm Delete",
            f"Are you sure you want to delete customer '{cust['name']}'?\nAll linked transactions will lose customer mapping.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                db_manager.delete_customer(self.selected_cust_id)
                self.selected_cust_id = None
                self.refresh_data()
            except Exception as e:
                QMessageBox.critical(self, "Database Error", f"Could not delete customer: {e}")
                
    def record_payment(self):
        if not self.selected_cust_id:
            return
        cust = db_manager.get_customer(self.selected_cust_id)
        dlg = RecordPaymentDialog('customer', self.selected_cust_id, cust['name'], parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.refresh_data()
            
    def add_direct_sale(self):
        if not self.selected_cust_id:
            return
        dlg = SaleDialog(pre_selected_customer_id=self.selected_cust_id, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.refresh_data()
        dlg.deleteLater()
