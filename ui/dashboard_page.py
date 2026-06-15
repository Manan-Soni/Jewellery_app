from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTableWidgetItem
from PyQt6.QtCore import Qt
import db_manager
from ui.components import StatCard, ModernTable

class DashboardPage(QWidget):
    """
    Dashboard Page showing overview statistics and recent transactions.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(25)
        
        # Stats Cards Layout (Grid / Horizontal Flow)
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(15)
        
        self.card_today = StatCard("Today's Sales", "Rs0.00")
        self.card_month = StatCard("Monthly Sales", "Rs0.00")
        self.card_receivables = StatCard("Receivables", "Rs0.00")
        self.card_payables = StatCard("Payables", "Rs0.00")
        self.card_inventory = StatCard("Inventory Value", "Rs0.00")
        
        stats_layout.addWidget(self.card_today)
        stats_layout.addWidget(self.card_month)
        stats_layout.addWidget(self.card_receivables)
        stats_layout.addWidget(self.card_payables)
        stats_layout.addWidget(self.card_inventory)
        
        layout.addLayout(stats_layout)
        
        # Recent Activity Section
        activity_title = QLabel("Recent Transactions")
        activity_title.setStyleSheet("font-size: 15px; font-weight: bold; margin-top: 10px; color: #D4AF37;")
        layout.addWidget(activity_title)
        
        # Table
        self.table = ModernTable([
            "Date", "Type", "Reference", "Party", "Amount", "Status"
        ])
        
        layout.addWidget(self.table)
        
        # Load Data
        self.refresh_data()
        
    def refresh_data(self):
        """Loads stats from database and updates widgets."""
        stats = db_manager.get_dashboard_stats()
        
        # Update Cards
        self.card_today.set_value(f"Rs{stats['today_sales']:,.2f}")
        self.card_month.set_value(f"Rs{stats['monthly_sales']:,.2f}")
        self.card_receivables.set_value(f"Rs{stats['receivables']:,.2f}")
        self.card_payables.set_value(f"Rs{stats['payables']:,.2f}")
        self.card_inventory.set_value(f"Rs{stats['inventory_val']:,.2f}")
        
        # Update Recent Transactions Table
        self.table.setRowCount(0)
        for row_idx, tx in enumerate(stats['recent_transactions']):
            self.table.insertRow(row_idx)
            
            # Format and set items
            date_item = QTableWidgetItem(tx['date'])
            date_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            
            type_item = QTableWidgetItem(tx['type'])
            type_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            
            ref_item = QTableWidgetItem(tx['ref'])
            ref_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            
            party_item = QTableWidgetItem(tx['party'])
            
            amount_item = QTableWidgetItem(f"Rs{tx['amount']:,.2f}")
            amount_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            
            status_item = QTableWidgetItem(tx['status'])
            status_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            
            # Highlight status
            if tx['status'] == "Pending":
                status_item.setForeground(Qt.GlobalColor.red)
            elif tx['status'] == "Paid":
                status_item.setForeground(Qt.GlobalColor.green)
            
            self.table.setItem(row_idx, 0, date_item)
            self.table.setItem(row_idx, 1, type_item)
            self.table.setItem(row_idx, 2, ref_item)
            self.table.setItem(row_idx, 3, party_item)
            self.table.setItem(row_idx, 4, amount_item)
            self.table.setItem(row_idx, 5, status_item)
            
        self.table.resizeColumnsToContents()
        
    def set_search_filter(self, text):
        """Dashboard search filters active table records if any matching names."""
        # Simple row hiding based on search query in the Recent Transactions table
        for r in range(self.table.rowCount()):
            match = False
            for c in range(self.table.columnCount()):
                item = self.table.item(r, c)
                if item and text.lower() in item.text().lower():
                    match = True
                    break
            self.table.setRowHidden(r, not match)
