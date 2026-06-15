from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QPushButton, 
    QLabel, QStackedWidget, QLineEdit, QSpacerItem, QSizePolicy, QApplication
)
from PyQt6.QtCore import Qt
from ui.styles import DARK_THEME, LIGHT_THEME
from ui.dashboard_page import DashboardPage
from ui.inventory_page import InventoryPage
from ui.sales_page import SalesPage
from ui.customers_page import CustomersPage
from ui.suppliers_page import SuppliersPage
from ui.settings_page import SettingsPage
from ui.scan_bill_dialog import ScanBillDialog

class MainWindow(QMainWindow):
    """
    Main Application Window holding sidebar and page layouts.
    """
    def __init__(self):
        super().__init__()
        self.setWindowTitle("[Company Name] - Ledger & Inventory")
        self.resize(1150, 750)
        
        self.theme_mode = "dark" # Start in premium dark mode by default
        self.nav_buttons = []
        
        self.init_ui()
        self.apply_theme()
        
    def init_ui(self):
        # Main central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # --- 1. SIDEBAR PANEL ---
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(220)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(0, 20, 0, 20)
        sidebar_layout.setSpacing(5)
        
        # Brand Logo Text
        logo_lbl = QLabel("💎 [Company Name]")
        logo_lbl.setObjectName("logo_text")
        logo_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sidebar_layout.addWidget(logo_lbl)
        sidebar_layout.addSpacing(20)
        
        # Navigation Buttons
        self.btn_dashboard = QPushButton("📊  Dashboard")
        self.btn_inventory = QPushButton("💎  Inventory")
        self.btn_sales = QPushButton("🛒  Sales Invoices")
        self.btn_customers = QPushButton("👥  Customers Ledger")
        self.btn_suppliers = QPushButton("🚚  Suppliers Ledger")
        self.btn_settings = QPushButton("⚙️  System Settings")
        
        self.nav_buttons = [
            self.btn_dashboard, self.btn_inventory, self.btn_sales,
            self.btn_customers, self.btn_suppliers, self.btn_settings
        ]
        
        for idx, btn in enumerate(self.nav_buttons):
            btn.setObjectName("nav_btn")
            btn.setProperty("class", "nav_btn")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda checked, i=idx: self.switch_page(i))
            sidebar_layout.addWidget(btn)
            
        sidebar_layout.addSpacing(20)
        self.btn_scan_bill = QPushButton("📸  Scan Bill")
        self.btn_scan_bill.setProperty("class", "primary_btn")
        self.btn_scan_bill.setStyleSheet("margin: 0px 10px; padding: 10px; font-weight: bold; background-color: #2196F3; color: white;")
        self.btn_scan_bill.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_scan_bill.clicked.connect(self.open_scan_dialog)
        sidebar_layout.addWidget(self.btn_scan_bill)
            
        sidebar_layout.addStretch()
        
        # Theme Toggle in Sidebar Bottom
        self.theme_btn = QPushButton("☀️  Light Mode")
        self.theme_btn.setProperty("class", "secondary_btn")
        self.theme_btn.setStyleSheet("margin: 15px; padding: 10px;")
        self.theme_btn.clicked.connect(self.toggle_theme)
        sidebar_layout.addWidget(self.theme_btn)
        
        main_layout.addWidget(sidebar)
        
        # --- 2. RIGHT WORKSPACE ---
        workspace = QWidget()
        workspace_layout = QVBoxLayout(workspace)
        workspace_layout.setContentsMargins(0, 0, 0, 0)
        workspace_layout.setSpacing(0)
        
        # Header Strip
        header = QWidget()
        header.setObjectName("header")
        header.setFixedHeight(65)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(20, 0, 20, 0)
        
        self.title_lbl = QLabel("Dashboard")
        self.title_lbl.setObjectName("header_title")
        header_layout.addWidget(self.title_lbl)
        
        header_layout.addStretch()
        
        # Search Bar
        self.search_bar = QLineEdit()
        self.search_bar.setObjectName("search_bar")
        self.search_bar.setPlaceholderText("Search...")
        self.search_bar.textChanged.connect(self.on_search_changed)
        header_layout.addWidget(self.search_bar)
        
        workspace_layout.addWidget(header)
        
        # Stacked Pages
        self.pages_stack = QStackedWidget()
        
        # Instantiate pages
        self.page_dashboard = DashboardPage(self)
        self.page_inventory = InventoryPage(self)
        self.page_sales = SalesPage(self)
        self.page_customers = CustomersPage(self)
        self.page_suppliers = SuppliersPage(self)
        self.page_settings = SettingsPage(self)
        
        self.pages_stack.addWidget(self.page_dashboard)
        self.pages_stack.addWidget(self.page_inventory)
        self.pages_stack.addWidget(self.page_sales)
        self.pages_stack.addWidget(self.page_customers)
        self.pages_stack.addWidget(self.page_suppliers)
        self.pages_stack.addWidget(self.page_settings)
        
        workspace_layout.addWidget(self.pages_stack)
        main_layout.addWidget(workspace)
        
        # Default Page
        self.switch_page(0)
        
    def switch_page(self, index):
        """Switches the visible stacked page and updates sidebar navigation styles."""
        self.pages_stack.setCurrentIndex(index)
        
        # Clear search bar on page change to avoid residual filter confusion
        self.search_bar.blockSignals(True)
        self.search_bar.clear()
        self.search_bar.blockSignals(False)
        
        # Update Nav Styles
        for idx, btn in enumerate(self.nav_buttons):
            if idx == index:
                btn.setProperty("active", True)
            else:
                btn.setProperty("active", False)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
            
        # Update Title & Search Placeholder
        pages_meta = [
            ("Dashboard Overview", False),
            ("Inventory Ledger", "Search Product code, Name, Category..."),
            ("Sales Invoices", "Search Invoice, Customer, Date..."),
            ("Customers Directory", "Search Customer name, phone..."),
            ("Suppliers Directory", "Search Supplier name, phone..."),
            ("System Settings", False)
        ]
        
        title, search_placeholder = pages_meta[index]
        self.title_lbl.setText(title)
        
        if search_placeholder:
            self.search_bar.show()
            self.search_bar.setPlaceholderText(search_placeholder)
        else:
            self.search_bar.hide()
            
        # Trigger page data refreshes
        self.refresh_active_page()
        
    def refresh_active_page(self):
        """Forces the current active widget to reload data from SQLite."""
        active_page = self.pages_stack.currentWidget()
        if hasattr(active_page, "refresh_data"):
            active_page.refresh_data()
            
    def on_search_changed(self, text):
        """Routes search queries to the current page widget."""
        active_page = self.pages_stack.currentWidget()
        if hasattr(active_page, "set_search_filter"):
            active_page.set_search_filter(text)
            
    def toggle_theme(self):
        """Toggles between premium Dark Mode and Light Mode."""
        if self.theme_mode == "dark":
            self.theme_mode = "light"
            self.theme_btn.setText("🌙  Dark Mode")
        else:
            self.theme_mode = "dark"
            self.theme_btn.setText("☀️  Light Mode")
            
        self.apply_theme()
        
    def apply_theme(self):
        """Applies stylesheet globally across the application layout."""
        style = DARK_THEME if self.theme_mode == "dark" else LIGHT_THEME
        QApplication.instance().setStyleSheet(style)

    def open_scan_dialog(self):
        """Opens the Scan Bill dialog."""
        dialog = ScanBillDialog(self)
        if dialog.exec():
            # Refresh active page (e.g. inventory or sales/purchases)
            self.refresh_active_page()
