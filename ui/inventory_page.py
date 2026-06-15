from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidgetItem,
    QMessageBox, QDialog, QDialogButtonBox, QGridLayout, QLineEdit,
    QComboBox, QDoubleSpinBox, QSpinBox, QLabel, QTreeWidget, QTreeWidgetItem, QHeaderView, QFrame
)
from PyQt6.QtCore import Qt, pyqtSignal
import db_manager
from ui.components import ModernTable, create_form_group
import random
from datetime import datetime

class ProductDialog(QDialog):
    """
    Contextual dialog for adding/editing products.
    Dynamically adjusts fields based on selected category, metal, costing methods, and selling criteria.
    """
    def __init__(self, product_code=None, parent=None):
        super().__init__(parent)
        self.product_code = product_code
        self.init_ui()
        if product_code:
            self.setWindowTitle("Edit Product")
            self.load_product_data()
        else:
            self.setWindowTitle("Add Product")
            self.generate_product_code()
            
    def init_ui(self):
        self.resize(720, 720)
        main_layout = QVBoxLayout(self)
        
        # Grid layout for general product parameters
        grid = QGridLayout()
        grid.setSpacing(10)
        
        # 1. Product Code
        self.code_input = QLineEdit()
        self.code_input.setPlaceholderText("e.g. PRD1002")
        self.gen_btn = QPushButton("Generate")
        self.gen_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.gen_btn.setProperty("class", "secondary_btn")
        self.gen_btn.clicked.connect(self.generate_product_code)
        
        code_layout = QHBoxLayout()
        code_layout.addWidget(self.code_input)
        code_layout.addWidget(self.gen_btn)
        
        # 2. Name
        self.name_input = QLineEdit()
        
        # 3. Category
        self.category_input = QComboBox()
        self.category_input.addItems(["Rings", "Necklaces", "Bracelets", "Earrings", "Pendants", "Loose Stones", "Other"])
        self.category_input.currentTextChanged.connect(self.on_category_changed)
        
        # 4. Metal
        self.metal_input = QComboBox()
        self.metal_input.addItems(["Gold", "Silver", "Platinum", "Other", "None"])
        self.metal_input.currentTextChanged.connect(self.on_metal_changed)
        
        # 5. Purity
        self.purity_input = QComboBox()
        self.purity_input.setEditable(True)
        self.purity_input.currentTextChanged.connect(self.on_purity_changed)
        
        # 5b. Purity Ratio
        self.purity_ratio_input = QDoubleSpinBox()
        self.purity_ratio_input.setRange(0.0, 1.0)
        self.purity_ratio_input.setDecimals(4)
        self.purity_ratio_input.setValue(1.0)
        self.purity_ratio_input.setSingleStep(0.01)
        self.purity_ratio_input.valueChanged.connect(self.calculate_cost_price)
        
        # 6. Weight (in grams)
        self.weight_input = QDoubleSpinBox()
        self.weight_input.setRange(0.0, 9999.99)
        self.weight_input.setDecimals(3)
        self.weight_input.setSuffix(" g")
        self.weight_input.valueChanged.connect(self.calculate_cost_price)
        
        # 6b. Fine Metal Weight (Calculated)
        self.fine_weight_input = QDoubleSpinBox()
        self.fine_weight_input.setRange(0.0, 9999.99)
        self.fine_weight_input.setDecimals(3)
        self.fine_weight_input.setSuffix(" g")
        self.fine_weight_input.setEnabled(False)
        
        # 6c. Metal Rate (per gram)
        self.metal_rate_input = QDoubleSpinBox()
        self.metal_rate_input.setRange(0.0, 999999.0)
        self.metal_rate_input.setPrefix("Rs ")
        self.metal_rate_input.valueChanged.connect(self.calculate_cost_price)
        
        # 7. Quantity
        self.quantity_input = QSpinBox()
        self.quantity_input.setRange(0, 99999)
        self.quantity_input.setValue(1)
        self.quantity_input.valueChanged.connect(self.calculate_supplier_balance)
        
        # 11. Supplier
        self.supplier_input = QComboBox()
        self.load_suppliers()
        self.supplier_input.currentIndexChanged.connect(self.on_supplier_changed)
        
        # Packaging General Inputs into Grid
        grid.addWidget(create_form_group("Product Code", code_layout), 0, 0)
        grid.addWidget(create_form_group("Product Name", self.name_input), 0, 1)
        grid.addWidget(create_form_group("Category", self.category_input), 0, 2)
        
        grid.addWidget(create_form_group("Metal Type", self.metal_input), 1, 0)
        self.purity_group = create_form_group("Purity / Grade", self.purity_input)
        self.purity_ratio_group = create_form_group("Purity Ratio (0-1)", self.purity_ratio_input)
        grid.addWidget(self.purity_group, 1, 1)
        grid.addWidget(self.purity_ratio_group, 1, 2)
        
        self.weight_group = create_form_group("Product Weight", self.weight_input)
        self.fine_weight_group = create_form_group("Fine Metal Weight", self.fine_weight_input)
        self.metal_rate_group = create_form_group("Metal Rate /g", self.metal_rate_input)
        grid.addWidget(self.weight_group, 2, 0)
        grid.addWidget(self.fine_weight_group, 2, 1)
        grid.addWidget(self.metal_rate_group, 2, 2)
        
        grid.addWidget(create_form_group("Quantity in Stock", self.quantity_input), 3, 0)
        grid.addWidget(create_form_group("Supplier / Vendor", self.supplier_input), 3, 1, 1, 2)
        
        main_layout.addLayout(grid)
        main_layout.addSpacing(10)
        
        # --- Panels for Costing and Selling ---
        panels_layout = QHBoxLayout()
        panels_layout.setSpacing(15)
        
        # A. Supplier Costing Panel
        self.cost_frame = QFrame()
        self.cost_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.cost_frame.setObjectName("cost_frame")
        self.cost_frame.setStyleSheet("QFrame#cost_frame { background-color: rgba(255, 255, 255, 0.02); border-radius: 8px; border: 1px solid #334155; }")
        
        cost_layout = QVBoxLayout(self.cost_frame)
        cost_layout.setContentsMargins(12, 12, 12, 12)
        cost_layout.setSpacing(10)
        
        cost_title = QLabel("Supplier Cost Calculations")
        cost_title.setStyleSheet("font-weight: bold; color: #D4AF37; font-size: 13px; text-transform: uppercase;")
        cost_layout.addWidget(cost_title)
        
        self.cost_costing_method_input = QComboBox()
        self.cost_costing_method_input.currentTextChanged.connect(self.on_cost_costing_method_changed)
        cost_layout.addWidget(create_form_group("Cost Costing Method", self.cost_costing_method_input))
        
        self.cost_labour_input = QDoubleSpinBox()
        self.cost_labour_input.setRange(0.0, 9999999.0)
        self.cost_labour_input.valueChanged.connect(self.calculate_cost_price)
        
        self.cost_labour_label_txt = QLabel("Cost Labour")
        self.cost_labour_label_txt.setStyleSheet("font-weight: 600; font-size: 11px; color: #888888; text-transform: uppercase;")
        cost_labour_group = QWidget()
        cost_labour_lay = QVBoxLayout(cost_labour_group)
        cost_labour_lay.setContentsMargins(0, 0, 0, 0)
        cost_labour_lay.setSpacing(4)
        cost_labour_lay.addWidget(self.cost_labour_label_txt)
        cost_labour_lay.addWidget(self.cost_labour_input)
        cost_layout.addWidget(cost_labour_group)
        
        self.cost_price_input = QDoubleSpinBox()
        self.cost_price_input.setRange(0.0, 9999999.0)
        self.cost_price_input.setPrefix("Rs ")
        self.cost_price_input.valueChanged.connect(self.calculate_selling_price)
        self.cost_price_input.valueChanged.connect(self.calculate_supplier_balance)
        cost_layout.addWidget(create_form_group("Total Cost Price (Supplier)", self.cost_price_input))
        
        # Supplier Payment Fields
        self.supplier_payment_input = QDoubleSpinBox()
        self.supplier_payment_input.setRange(0.0, 9999999.0)
        self.supplier_payment_input.setPrefix("Rs ")
        self.supplier_payment_input.valueChanged.connect(self.calculate_supplier_balance)
        cost_layout.addWidget(create_form_group("Payment Made to Supplier", self.supplier_payment_input))
        
        self.supplier_balance_due_input = QDoubleSpinBox()
        self.supplier_balance_due_input.setRange(0.0, 9999999.0)
        self.supplier_balance_due_input.setPrefix("Rs ")
        self.supplier_balance_due_input.setEnabled(False) # Read-only
        cost_layout.addWidget(create_form_group("Supplier Balance Due", self.supplier_balance_due_input))
        
        status_group = QWidget()
        status_lay = QHBoxLayout(status_group)
        status_lay.setContentsMargins(0, 0, 0, 0)
        status_lbl = QLabel("Supplier Pay Status:")
        status_lbl.setStyleSheet("font-weight: 600; font-size: 11px; color: #888888; text-transform: uppercase;")
        self.supplier_status_tag = QLabel("Unpaid")
        self.supplier_status_tag.setStyleSheet("font-weight: bold; font-size: 12px; color: #F44336;")
        status_lay.addWidget(status_lbl)
        status_lay.addWidget(self.supplier_status_tag)
        status_lay.addStretch()
        cost_layout.addWidget(status_group)
        
        panels_layout.addWidget(self.cost_frame, 1)
        
        # B. Selling Costing Panel
        self.sell_frame = QFrame()
        self.sell_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.sell_frame.setObjectName("sell_frame")
        self.sell_frame.setStyleSheet("QFrame#sell_frame { background-color: rgba(255, 255, 255, 0.02); border-radius: 8px; border: 1px solid #334155; }")
        
        sell_layout = QVBoxLayout(self.sell_frame)
        sell_layout.setContentsMargins(12, 12, 12, 12)
        sell_layout.setSpacing(10)
        
        sell_title = QLabel("Customer Selling Calculations")
        sell_title.setStyleSheet("font-weight: bold; color: #D4AF37; font-size: 13px; text-transform: uppercase;")
        sell_layout.addWidget(sell_title)
        
        self.costing_method_input = QComboBox()
        self.costing_method_input.currentTextChanged.connect(self.on_selling_costing_method_changed)
        sell_layout.addWidget(create_form_group("Selling Costing Method", self.costing_method_input))
        
        self.labour_input = QDoubleSpinBox()
        self.labour_input.setRange(0.0, 9999999.0)
        self.labour_input.valueChanged.connect(self.calculate_selling_price)
        
        self.selling_labour_label_txt = QLabel("Selling Labour")
        self.selling_labour_label_txt.setStyleSheet("font-weight: 600; font-size: 11px; color: #888888; text-transform: uppercase;")
        selling_labour_group = QWidget()
        selling_labour_lay = QVBoxLayout(selling_labour_group)
        selling_labour_lay.setContentsMargins(0, 0, 0, 0)
        selling_labour_lay.setSpacing(4)
        selling_labour_lay.addWidget(self.selling_labour_label_txt)
        selling_labour_lay.addWidget(self.labour_input)
        sell_layout.addWidget(selling_labour_group)
        
        self.margin_input = QDoubleSpinBox()
        self.margin_input.setRange(-100.0, 1000.0)
        self.margin_input.setSuffix(" %")
        self.margin_input.setValue(10.0)
        self.margin_input.valueChanged.connect(self.calculate_selling_price)
        self.margin_group = create_form_group("Profit Margin % (for Fixed)", self.margin_input)
        sell_layout.addWidget(self.margin_group)
        
        self.selling_input = QDoubleSpinBox()
        self.selling_input.setRange(0.0, 9999999.0)
        self.selling_input.setPrefix("Rs ")
        self.selling_input.valueChanged.connect(self.update_profit_display)
        sell_layout.addWidget(create_form_group("Final Selling Price", self.selling_input))
        
        panels_layout.addWidget(self.sell_frame, 1)
        main_layout.addLayout(panels_layout)
        
        # Profit and Margin Summary Card
        self.profit_summary_card = QFrame()
        self.profit_summary_card.setStyleSheet("background-color: rgba(234, 179, 8, 0.05); border-radius: 6px; border: 1px solid rgba(234, 179, 8, 0.2);")
        summary_lay = QHBoxLayout(self.profit_summary_card)
        summary_lay.setContentsMargins(15, 10, 15, 10)
        
        summary_lbl_title = QLabel("Profitability Summary:")
        summary_lbl_title.setStyleSheet("font-weight: bold; font-size: 12px; color: #D4AF37; border: none;")
        self.profit_lbl = QLabel("Profit: Rs 0.00 (0.00%)")
        self.profit_lbl.setStyleSheet("font-size: 13px; font-weight: bold; color: #4CAF50; border: none;")
        
        summary_lay.addWidget(summary_lbl_title)
        summary_lay.addWidget(self.profit_lbl)
        summary_lay.addStretch()
        
        main_layout.addWidget(self.profit_summary_card)
        
        # Dialog buttons
        self.button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        self.button_box.accepted.connect(self.save_product)
        self.button_box.rejected.connect(self.reject)
        
        self.button_box.button(QDialogButtonBox.StandardButton.Save).setProperty("class", "primary_btn")
        self.button_box.button(QDialogButtonBox.StandardButton.Cancel).setProperty("class", "secondary_btn")
        
        main_layout.addWidget(self.button_box)
        
        # Trigger contextual setups
        self.on_metal_changed(self.metal_input.currentText())
        self.on_category_changed(self.category_input.currentText())
        self.on_supplier_changed()
        
    def generate_product_code(self):
        """Generates a unique product code prefixing PRD."""
        rand_num = random.randint(1000, 9999)
        self.code_input.setText(f"PRD{rand_num}")
        
    def load_suppliers(self):
        self.supplier_input.clear()
        self.supplier_input.addItem("None", None)
        suppliers = db_manager.get_suppliers()
        for sup in suppliers:
            self.supplier_input.addItem(sup['name'], sup['id'])
            
    def on_supplier_changed(self):
        has_supplier = self.supplier_input.currentData() is not None
        self.supplier_payment_input.setEnabled(has_supplier)
        if not has_supplier:
            self.supplier_payment_input.setValue(0.0)
            self.supplier_balance_due_input.setValue(0.0)
            self.supplier_status_tag.setText("N/A")
            self.supplier_status_tag.setStyleSheet("font-weight: bold; font-size: 12px; color: #888888;")
        else:
            self.calculate_supplier_balance()
            
    def calculate_supplier_balance(self):
        cost = self.cost_price_input.value()
        qty = self.quantity_input.value()
        total_cost = cost * qty
        payment_made = self.supplier_payment_input.value()
        
        balance_due = total_cost - payment_made
        self.supplier_balance_due_input.setValue(max(0.0, balance_due))
        
        if balance_due <= 0.0:
            self.supplier_status_tag.setText("Paid")
            self.supplier_status_tag.setStyleSheet("font-weight: bold; font-size: 12px; color: #4CAF50;")
        elif payment_made == 0.0:
            self.supplier_status_tag.setText("Unpaid")
            self.supplier_status_tag.setStyleSheet("font-weight: bold; font-size: 12px; color: #F44336;")
        else:
            self.supplier_status_tag.setText("Partial")
            self.supplier_status_tag.setStyleSheet("font-weight: bold; font-size: 12px; color: #FF9800;")
            
    def get_default_metal_rate(self, metal, purity_text):
        if metal == "Gold":
            if "24K" in purity_text or "999" in purity_text:
                return db_manager.get_setting("rate_gold24", 7500.0)
            else:
                return db_manager.get_setting("rate_gold22", 6900.0)
        elif metal == "Silver":
            return db_manager.get_setting("rate_silver", 90.0)
        elif metal == "Platinum":
            return db_manager.get_setting("rate_platinum", 4500.0)
        return 0.0
        
    def get_default_purity_ratio(self, metal, purity_text):
        if not purity_text:
            return 1.0
        purity_text = purity_text.upper().strip()
        if metal == "Gold":
            if "24K" in purity_text or "999" in purity_text:
                return 1.0
            elif "22K" in purity_text or "916" in purity_text:
                return 22.0 / 24.0
            elif "958" in purity_text:
                return 0.958
            elif "18K" in purity_text or "750" in purity_text:
                return 0.75
            elif "14K" in purity_text or "585" in purity_text:
                return 14.0 / 24.0
            elif "10K" in purity_text:
                return 10.0 / 24.0
        elif metal == "Silver":
            if "999" in purity_text:
                return 0.999
            elif "925" in purity_text:
                return 0.925
            elif "958" in purity_text:
                return 0.958
        elif metal == "Platinum":
            if "999" in purity_text:
                return 0.999
            elif "950" in purity_text:
                return 0.950
            elif "900" in purity_text:
                return 0.900
        return 1.0

    def on_metal_changed(self, metal):
        """Contextually updates the purity combobox and costing methods for both supplier & selling."""
        self.purity_input.blockSignals(True)
        self.purity_input.clear()
        
        self.cost_costing_method_input.blockSignals(True)
        self.cost_costing_method_input.clear()
        
        self.costing_method_input.blockSignals(True)
        self.costing_method_input.clear()
        
        if metal in ["Gold", "Silver", "Platinum"]:
            if metal == "Gold":
                self.purity_input.addItems(["18K", "22K", "24K", "14K", "10K"])
                methods = ["Percentage Labour", "Fixed Price Labour"]
            else:
                self.purity_input.addItems(["925", "999", "958"] if metal == "Silver" else ["Pt950", "Pt900", "Pt999"])
                methods = ["Labour Per Gram", "Percentage Labour", "Fixed Price Labour"]
                
            self.cost_costing_method_input.addItems(methods)
            self.costing_method_input.addItems(methods)
            
            self.purity_group.show()
            self.purity_ratio_group.show()
            self.fine_weight_group.show()
            self.metal_rate_group.show()
            self.cost_frame.show()
            self.sell_frame.show()
        else:
            self.purity_input.addItems(["N/A"])
            self.cost_costing_method_input.addItems(["Fixed Price"])
            self.costing_method_input.addItems(["Fixed Price"])
            
            self.purity_group.hide()
            self.purity_ratio_group.hide()
            self.fine_weight_group.hide()
            self.metal_rate_group.hide()
            # Still show panels, they will fall back to Fixed Price
            self.cost_frame.show()
            self.sell_frame.show()
            
        self.purity_input.blockSignals(False)
        self.cost_costing_method_input.blockSignals(False)
        self.costing_method_input.blockSignals(False)
        
        self.on_purity_changed(self.purity_input.currentText())
        self.on_cost_costing_method_changed(self.cost_costing_method_input.currentText())
        self.on_selling_costing_method_changed(self.costing_method_input.currentText())
        
    def on_purity_changed(self, purity_text):
        metal = self.metal_input.currentText()
        ratio = self.get_default_purity_ratio(metal, purity_text)
        
        self.purity_ratio_input.blockSignals(True)
        self.purity_ratio_input.setValue(ratio)
        self.purity_ratio_input.blockSignals(False)
        
        rate = self.get_default_metal_rate(metal, purity_text)
        self.metal_rate_input.blockSignals(True)
        self.metal_rate_input.setValue(rate)
        self.metal_rate_input.blockSignals(False)
        
        self.calculate_cost_price()

    def on_cost_costing_method_changed(self, method):
        self.cost_labour_input.blockSignals(True)
        self.cost_labour_input.setEnabled(True)
        self.cost_price_input.blockSignals(True)
        
        if method == "Percentage Labour":
            self.cost_labour_label_txt.setText("Cost Labour Percentage")
            self.cost_labour_input.setPrefix("")
            self.cost_labour_input.setSuffix(" %")
            self.cost_labour_input.setRange(0.0, 100.0)
            self.cost_price_input.setEnabled(False) # Auto-calculated
        elif method == "Labour Per Gram":
            self.cost_labour_label_txt.setText("Cost Labour per Gram")
            self.cost_labour_input.setPrefix("Rs ")
            self.cost_labour_input.setSuffix(" /g")
            self.cost_labour_input.setRange(0.0, 999999.0)
            self.cost_price_input.setEnabled(False)
        elif method == "Fixed Price Labour":
            self.cost_labour_label_txt.setText("Cost Labour Flat")
            self.cost_labour_input.setPrefix("Rs ")
            self.cost_labour_input.setSuffix("")
            self.cost_labour_input.setRange(0.0, 9999999.0)
            self.cost_price_input.setEnabled(False)
        elif method == "Fixed Price":
            self.cost_labour_label_txt.setText("Cost Labour (N/A)")
            self.cost_labour_input.setPrefix("Rs ")
            self.cost_labour_input.setSuffix("")
            self.cost_labour_input.setValue(0.0)
            self.cost_labour_input.setEnabled(False)
            self.cost_price_input.setEnabled(True) # Direct entry enabled
            
        self.cost_labour_input.blockSignals(False)
        self.cost_price_input.blockSignals(False)
        self.calculate_cost_price()

    def on_selling_costing_method_changed(self, method):
        self.labour_input.blockSignals(True)
        self.labour_input.setEnabled(True)
        self.selling_input.blockSignals(True)
        
        if method == "Percentage Labour":
            self.selling_labour_label_txt.setText("Selling Labour Percentage")
            self.labour_input.setPrefix("")
            self.labour_input.setSuffix(" %")
            self.labour_input.setRange(0.0, 100.0)
            self.margin_group.hide()
            self.selling_input.setEnabled(True) # Can override
        elif method == "Labour Per Gram":
            self.selling_labour_label_txt.setText("Selling Labour per Gram")
            self.labour_input.setPrefix("Rs ")
            self.labour_input.setSuffix(" /g")
            self.labour_input.setRange(0.0, 999999.0)
            self.margin_group.hide()
            self.selling_input.setEnabled(True)
        elif method == "Fixed Price Labour":
            self.selling_labour_label_txt.setText("Selling Labour Flat")
            self.labour_input.setPrefix("Rs ")
            self.labour_input.setSuffix("")
            self.labour_input.setRange(0.0, 9999999.0)
            self.margin_group.hide()
            self.selling_input.setEnabled(True)
        elif method == "Fixed Price":
            self.selling_labour_label_txt.setText("Selling Labour (N/A)")
            self.labour_input.setPrefix("Rs ")
            self.labour_input.setSuffix("")
            self.labour_input.setValue(0.0)
            self.labour_input.setEnabled(False)
            self.margin_group.show()
            self.selling_input.setEnabled(True)
            
        self.labour_input.blockSignals(False)
        self.selling_input.blockSignals(False)
        self.calculate_selling_price()

    def on_category_changed(self, category):
        """Contextually hides/shows weight/purity fields if Loose Stones are chosen."""
        if category == "Loose Stones":
            self.purity_group.hide()
            self.purity_ratio_group.hide()
            self.fine_weight_group.hide()
            self.metal_rate_group.hide()
            self.weight_group.hide()
            self.metal_input.setCurrentText("None")
            self.metal_input.setEnabled(False)
        else:
            self.purity_group.show()
            self.purity_ratio_group.show()
            self.fine_weight_group.show()
            self.metal_rate_group.show()
            self.weight_group.show()
            self.metal_input.setEnabled(True)
            
    def calculate_cost_price(self):
        weight = self.weight_input.value()
        ratio = self.purity_ratio_input.value()
        rate = self.metal_rate_input.value()
        cost_labour = self.cost_labour_input.value()
        method = self.cost_costing_method_input.currentText()
        
        # Calculate fine metal weight
        fine_weight = weight * ratio
        self.fine_weight_input.setValue(fine_weight)
        
        # If method is Fixed Price, we do not calculate cost_price; the user types it.
        if method == "Fixed Price":
            self.calculate_selling_price()
            return
            
        cost_price = 0.0
        if method == "Percentage Labour":
            fine_gold_price = fine_weight * rate
            cost_price = fine_gold_price * (1.0 + cost_labour / 100.0)
        elif method == "Labour Per Gram":
            metal_price = rate * ratio
            cost_price = (metal_price + cost_labour) * weight
        elif method == "Fixed Price Labour":
            fine_metal_price = fine_weight * rate
            cost_price = fine_metal_price + cost_labour
            
        self.cost_price_input.blockSignals(True)
        self.cost_price_input.setValue(cost_price)
        self.cost_price_input.blockSignals(False)
        
        self.calculate_selling_price()
        
    def calculate_selling_price(self):
        weight = self.weight_input.value()
        ratio = self.purity_ratio_input.value()
        rate = self.metal_rate_input.value()
        labour = self.labour_input.value()
        method = self.costing_method_input.currentText()
        cost_price = self.cost_price_input.value()
        margin = self.margin_input.value()
        
        fine_weight = weight * ratio
        self.fine_weight_input.setValue(fine_weight)
        
        suggested_selling = 0.0
        
        if method == "Percentage Labour":
            fine_metal_price = fine_weight * rate
            suggested_selling = fine_metal_price * (1.0 + labour / 100.0)
        elif method == "Labour Per Gram":
            silver_price = rate * ratio
            suggested_selling = (silver_price + labour) * weight
        elif method == "Fixed Price Labour":
            fine_metal_price = fine_weight * rate
            suggested_selling = fine_metal_price + labour
        elif method == "Fixed Price":
            suggested_selling = cost_price * (1.0 + margin / 100.0)
            
        self.selling_input.blockSignals(True)
        self.selling_input.setValue(suggested_selling)
        self.selling_input.blockSignals(False)
        
        self.update_profit_display()
        
    def update_profit_display(self):
        cost = self.cost_price_input.value()
        selling = self.selling_input.value()
        profit = selling - cost
        pct = (profit / cost * 100.0) if cost > 0.0 else 0.0
        self.profit_lbl.setText(f"Profit: Rs {profit:,.2f} ({pct:.2f}%)")
        if profit >= 0:
            self.profit_lbl.setStyleSheet("color: #4CAF50; font-weight: bold; font-size: 13px; border: none;")
        else:
            self.profit_lbl.setStyleSheet("color: #F44336; font-weight: bold; font-size: 13px; border: none;")
            
    def load_product_data(self):
        """Pre-populates values during edits."""
        prod = db_manager.get_product(self.product_code)
        if not prod:
            return
            
        self.code_input.setText(prod['product_code'])
        self.code_input.setEnabled(False)
        self.gen_btn.hide()
        
        self.name_input.setText(prod['name'])
        self.category_input.setCurrentText(prod['category'])
        self.metal_input.setCurrentText(prod['metal'])
        self.on_metal_changed(prod['metal'])
        self.purity_input.setCurrentText(prod['purity'])
        self.weight_input.setValue(prod['weight'])
        self.quantity_input.setValue(prod['quantity'])
        
        # Load supplier and selling costing fields
        ratio = prod.get('purity_ratio', 1.0)
        sell_method = prod.get('costing_method', 'Fixed Price Labour')
        sell_lab_val = prod.get('labour_value', 0.0)
        m_rate = prod.get('metal_rate', 0.0)
        f_weight = prod.get('fine_weight', 0.0)
        
        cost_method = prod.get('cost_costing_method', 'Fixed Price Labour')
        cost_lab_val = prod.get('cost_labour_value', 0.0)
        
        if ratio is None: ratio = 1.0
        if sell_method is None: sell_method = 'Fixed Price Labour'
        if sell_lab_val is None: sell_lab_val = 0.0
        if m_rate is None: m_rate = 0.0
        if f_weight is None: f_weight = 0.0
        if cost_method is None: cost_method = 'Fixed Price Labour'
        if cost_lab_val is None: cost_lab_val = 0.0
        
        self.purity_ratio_input.setValue(float(ratio))
        self.cost_costing_method_input.setCurrentText(cost_method)
        self.cost_labour_input.setValue(float(cost_lab_val))
        
        self.costing_method_input.setCurrentText(sell_method)
        self.labour_input.setValue(float(sell_lab_val))
        
        if m_rate > 0.0:
            self.metal_rate_input.setValue(float(m_rate))
        else:
            self.metal_rate_input.setValue(self.get_default_metal_rate(prod['metal'], prod['purity']))
            
        cost_val = prod.get('cost_price', 0.0)
        self.cost_price_input.setValue(float(cost_val) if cost_val is not None else 0.0)
        
        self.selling_input.setValue(prod['selling_price'])
        
        margin = prod.get('margin_percent', 0.0)
        self.margin_input.setValue(float(margin) if margin is not None else 10.0)
        
        idx = self.supplier_input.findData(prod['supplier_id'])
        if idx >= 0:
            self.supplier_input.setCurrentIndex(idx)
            pay_made = prod.get('payment_made', 0.0)
            self.supplier_payment_input.setValue(float(pay_made))
            self.calculate_supplier_balance()
            
    def save_product(self):
        code = self.code_input.text().strip()
        name = self.name_input.text().strip()
        category = self.category_input.currentText()
        metal = self.metal_input.currentText()
        purity = self.purity_input.currentText()
        weight = self.weight_input.value()
        qty = self.quantity_input.value()
        
        ratio = self.purity_ratio_input.value()
        sell_method = self.costing_method_input.currentText()
        sell_lab_val = self.labour_input.value()
        m_rate = self.metal_rate_input.value()
        f_weight = self.fine_weight_input.value()
        
        cost_method = self.cost_costing_method_input.currentText()
        cost_lab_val = self.cost_labour_input.value()
        
        cost = self.cost_price_input.value()
        selling = self.selling_input.value()
        supplier_id = self.supplier_input.currentData()
        
        if not code or not name:
            QMessageBox.warning(self, "Validation Error", "Product Code and Name are required.")
            return
            
        # Backward compatibility translation for flat labour charge field in database
        labour_flat_charge = sell_lab_val
        if sell_method == "Percentage Labour":
            labour_flat_charge = (weight * ratio * m_rate) * (sell_lab_val / 100.0)
        elif sell_method == "Labour Per Gram":
            labour_flat_charge = sell_lab_val * weight
            
        margin = self.margin_input.value()
        if cost > 0.0:
            margin = ((selling - cost) / cost) * 100.0
            
        try:
            payment_made = self.supplier_payment_input.value() if supplier_id else 0.0
            if self.product_code:
                db_manager.update_product(
                    code, name, category, metal, purity, weight, qty, cost, selling, supplier_id,
                    labour_charge=labour_flat_charge, margin_percent=margin,
                    purity_ratio=ratio, costing_method=sell_method, labour_value=sell_lab_val,
                    metal_rate=m_rate, fine_weight=f_weight,
                    cost_costing_method=cost_method, cost_labour_value=cost_lab_val,
                    payment_made=payment_made
                )
            else:
                if db_manager.get_product(code):
                    QMessageBox.warning(self, "Validation Error", "Product Code already exists.")
                    return
                db_manager.add_product(
                    code, name, category, metal, purity, weight, qty, cost, selling, supplier_id,
                    labour_charge=labour_flat_charge, margin_percent=margin,
                    purity_ratio=ratio, costing_method=sell_method, labour_value=sell_lab_val,
                    metal_rate=m_rate, fine_weight=f_weight,
                    cost_costing_method=cost_method, cost_labour_value=cost_lab_val,
                    payment_made=payment_made
                )
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Database Error", f"Error saving product: {e}")

class InventoryPage(QWidget):
    """
    Inventory Management Screen listing all products.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        # Action Toolbar
        toolbar = QHBoxLayout()
        self.add_btn = QPushButton("Add Product")
        self.add_btn.setProperty("class", "primary_btn")
        self.add_btn.clicked.connect(self.open_add_dialog)
        
        self.edit_btn = QPushButton("Edit")
        self.edit_btn.setProperty("class", "secondary_btn")
        self.edit_btn.clicked.connect(self.open_edit_dialog)
        
        self.delete_btn = QPushButton("Delete")
        self.delete_btn.setProperty("class", "danger_btn")
        self.delete_btn.clicked.connect(self.delete_selected_product)
        
        toolbar.addWidget(self.add_btn)
        toolbar.addWidget(self.edit_btn)
        toolbar.addWidget(self.delete_btn)
        toolbar.addStretch()
        
        layout.addLayout(toolbar)
        
        # Product Tree
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels([
            "Item Details", "Purity", "Weight", "Stock Qty", "Cost Price", "Selling Price", "Profit %", "Supplier", "Status"
        ])
        self.tree.setAlternatingRowColors(True)
        
        # Adjust header behavior
        header = self.tree.header()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for i in range(1, 9):
            header.setSectionResizeMode(i, QHeaderView.ResizeMode.ResizeToContents)
            
        layout.addWidget(self.tree)
        
        self.refresh_data()
        
    def refresh_data(self, search_query=None):
        self.tree.clear()
        products = db_manager.get_inventory(search_query)
        
        # Organize data: Metal -> Category -> [Products]
        tree_data = {}
        for prod in products:
            metal = prod['metal'] or "Other"
            cat = prod['category'] or "Uncategorized"
            
            if metal not in tree_data:
                tree_data[metal] = {}
            if cat not in tree_data[metal]:
                tree_data[metal][cat] = []
                
            tree_data[metal][cat].append(prod)
            
        # Build tree
        for metal, categories in tree_data.items():
            metal_node = QTreeWidgetItem(self.tree)
            metal_node.setText(0, f"Metal: {metal}")
            metal_node.setFont(0, self.font())
            metal_node.setFlags(Qt.ItemFlag.ItemIsEnabled)
            
            for cat, items in categories.items():
                cat_node = QTreeWidgetItem(metal_node)
                cat_node.setText(0, f"Category: {cat} ({len(items)} items)")
                cat_node.setFont(0, self.font())
                cat_node.setFlags(Qt.ItemFlag.ItemIsEnabled)
                
                for prod in items:
                    prod_node = QTreeWidgetItem(cat_node)
                    
                    # Columns: Item Details(0), Purity(1), Weight(2), Stock(3), Cost(4), Sell(5), Profit %(6), Sup(7), Status(8)
                    prod_node.setText(0, f"{prod['name']} ({prod['product_code']})")
                    prod_node.setData(0, Qt.ItemDataRole.UserRole, prod['product_code']) # Store code for edits
                    
                    prod_node.setText(1, prod['purity'])
                    
                    weight_val = f"{prod['weight']:.3f} g" if prod['category'] != "Loose Stones" else "N/A"
                    prod_node.setText(2, weight_val)
                    prod_node.setTextAlignment(2, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    
                    prod_node.setText(3, str(prod['quantity']))
                    prod_node.setTextAlignment(3, Qt.AlignmentFlag.AlignCenter)
                    
                    prod_node.setText(4, f"Rs{prod['cost_price']:,.2f}")
                    prod_node.setTextAlignment(4, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    
                    prod_node.setText(5, f"Rs{prod['selling_price']:,.2f}")
                    prod_node.setTextAlignment(5, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    
                    cost_val = prod['cost_price']
                    sell_val = prod['selling_price']
                    profit_val = ((sell_val - cost_val) / cost_val * 100.0) if cost_val > 0.0 else 0.0
                    prod_node.setText(6, f"{profit_val:.1f}%")
                    prod_node.setTextAlignment(6, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    
                    prod_node.setText(7, prod['supplier_name'] or "-")
                    
                    status_text = prod['status']
                    prod_node.setText(8, status_text)
                    prod_node.setTextAlignment(8, Qt.AlignmentFlag.AlignCenter)
                    
                    if status_text == "Out of Stock":
                        prod_node.setForeground(8, Qt.GlobalColor.red)
                    else:
                        prod_node.setForeground(8, Qt.GlobalColor.green)
            
            metal_node.setExpanded(True)
            for i in range(metal_node.childCount()):
                metal_node.child(i).setExpanded(True)
        
    def set_search_filter(self, text):
        """Triggers local data refresh with search keyword filtering."""
        self.refresh_data(text)
        
    def open_add_dialog(self):
        dlg = ProductDialog(parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.refresh_data()
        dlg.deleteLater()
            
    def open_edit_dialog(self):
        selected_items = self.tree.selectedItems()
        if not selected_items:
            QMessageBox.information(self, "Selection Required", "Please select a product to edit.")
            return
            
        item = selected_items[0]
        code = item.data(0, Qt.ItemDataRole.UserRole)
        if not code:
            return # Probably selected a metal or category node
            
        dlg = ProductDialog(product_code=code, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.refresh_data()
        dlg.deleteLater()
            
    def delete_selected_product(self):
        selected_items = self.tree.selectedItems()
        if not selected_items:
            QMessageBox.information(self, "Selection Required", "Please select a product to delete.")
            return
            
        item = selected_items[0]
        code = item.data(0, Qt.ItemDataRole.UserRole)
        if not code:
            return # Probably selected a metal or category node
            
        name_with_code = item.text(0)
        
        reply = QMessageBox.question(
            self, "Confirm Delete", 
            f"Are you sure you want to delete product '{name_with_code}'?\nWarning: This will also remove associated supplier ledger entries.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                db_manager.delete_product(code)
                self.refresh_data()
            except Exception as e:
                QMessageBox.critical(self, "Database Error", f"Could not delete product: {e}")
