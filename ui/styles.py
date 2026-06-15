# Style sheet configurations for Dark and Light themes

DARK_THEME = """
QMainWindow {
    background-color: #0f172a;
}

QWidget#sidebar {
    background-color: #1e293b;
    border-right: 1px solid #334155;
}

QWidget#header {
    background-color: #1e293b;
    border-bottom: 1px solid #334155;
}

QLabel {
    color: #f8fafc;
    font-family: "Segoe UI", Arial, sans-serif;
}

QLabel#header_title {
    font-size: 20px;
    font-weight: 800;
    color: #eab308;
    letter-spacing: 0.5px;
}

QLabel#logo_text {
    font-size: 18px;
    font-weight: 900;
    color: #eab308;
    margin-bottom: 15px;
    letter-spacing: 1px;
}

/* Sidebar Navigation Buttons */
QPushButton.nav_btn {
    background-color: transparent;
    border: none;
    border-left: 4px solid transparent;
    color: #94a3b8;
    text-align: left;
    padding: 12px 18px;
    font-size: 14px;
    font-weight: 600;
    margin: 2px 0px;
}

QPushButton.nav_btn:hover {
    background-color: #334155;
    color: #f8fafc;
    border-radius: 0px 6px 6px 0px;
}

QPushButton.nav_btn[active="true"] {
    background-color: rgba(234, 179, 8, 0.1);
    color: #eab308;
    border-left: 4px solid #eab308;
    border-radius: 0px 6px 6px 0px;
}

/* Cards */
QFrame.stat_card {
    background-color: #1e293b;
    border: 1px solid #334155;
    border-radius: 12px;
    padding: 18px;
}

QLabel.stat_title {
    color: #94a3b8;
    font-size: 12px;
    text-transform: uppercase;
    font-weight: 700;
    letter-spacing: 0.5px;
}

QLabel.stat_value {
    color: #f8fafc;
    font-size: 24px;
    font-weight: 800;
    margin-top: 5px;
}

/* Tables and Trees */
QTableWidget, QTreeWidget {
    background-color: #0f172a;
    alternate-background-color: #1e293b;
    color: #e2e8f0;
    border: 1px solid #334155;
    gridline-color: #334155;
    border-radius: 8px;
    font-size: 13px;
    outline: none;
}

QTableWidget::item, QTreeWidget::item {
    padding: 12px;
    border-bottom: 1px solid #1e293b;
}

QTableWidget::item:selected, QTreeWidget::item:selected {
    background-color: rgba(234, 179, 8, 0.15);
    color: #eab308;
}

QHeaderView::section {
    background-color: #1e293b;
    color: #94a3b8;
    padding: 12px 8px;
    border: none;
    border-bottom: 2px solid #334155;
    font-weight: 800;
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

/* Buttons */
QPushButton.primary_btn {
    background-color: #eab308;
    color: #0f172a;
    border: none;
    border-radius: 6px;
    padding: 10px 20px;
    font-weight: 800;
    font-size: 13px;
}

QPushButton.primary_btn:hover {
    background-color: #facc15;
}

QPushButton.primary_btn:pressed {
    background-color: #ca8a04;
}

QPushButton.secondary_btn {
    background-color: #1e293b;
    color: #e2e8f0;
    border: 1px solid #475569;
    border-radius: 6px;
    padding: 10px 20px;
    font-size: 13px;
    font-weight: 600;
}

QPushButton.secondary_btn:hover {
    background-color: #334155;
    border: 1px solid #64748b;
}

QPushButton.danger_btn {
    background-color: #ef4444;
    color: #ffffff;
    border: none;
    border-radius: 6px;
    padding: 10px 20px;
    font-weight: 800;
    font-size: 13px;
}

QPushButton.danger_btn:hover {
    background-color: #f87171;
}

QPushButton.danger_btn:pressed {
    background-color: #dc2626;
}

/* Inputs and Forms */
QLineEdit, QComboBox, QTextEdit, QDateEdit, QDoubleSpinBox, QSpinBox {
    background-color: #1e293b;
    color: #f8fafc;
    border: 1px solid #334155;
    border-radius: 6px;
    padding: 8px 12px;
    font-size: 13px;
}

QLineEdit:focus, QComboBox:focus, QTextEdit:focus, QDateEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus {
    border: 1.5px solid #eab308;
    background-color: #0f172a;
}

QLineEdit#search_bar {
    background-color: #1e293b;
    border-radius: 20px;
    padding: 10px 20px;
    border: 1px solid #334155;
    font-size: 13px;
    color: #f8fafc;
    min-width: 280px;
}

QLineEdit#search_bar:focus {
    border: 1.5px solid #eab308;
    background-color: #0f172a;
}

/* Dialogs */
QDialog {
    background-color: #0f172a;
}

/* Scrollbars */
QScrollBar:vertical {
    border: none;
    background: #0f172a;
    width: 10px;
    margin: 0px;
}

QScrollBar::handle:vertical {
    background: #334155;
    min-height: 30px;
    border-radius: 5px;
}

QScrollBar::handle:vertical:hover {
    background: #475569;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    border: none;
    background: none;
}
"""

LIGHT_THEME = """
QMainWindow {
    background-color: #f8fafc;
}

QWidget#sidebar {
    background-color: #ffffff;
    border-right: 1px solid #e2e8f0;
}

QWidget#header {
    background-color: #ffffff;
    border-bottom: 1px solid #e2e8f0;
}

QLabel {
    color: #0f172a;
    font-family: "Segoe UI", Arial, sans-serif;
}

QLabel#header_title {
    font-size: 20px;
    font-weight: 800;
    color: #d97706;
    letter-spacing: 0.5px;
}

QLabel#logo_text {
    font-size: 18px;
    font-weight: 900;
    color: #d97706;
    margin-bottom: 15px;
    letter-spacing: 1px;
}

/* Sidebar Navigation Buttons */
QPushButton.nav_btn {
    background-color: transparent;
    border: none;
    border-left: 4px solid transparent;
    color: #64748b;
    text-align: left;
    padding: 12px 18px;
    font-size: 14px;
    font-weight: 600;
    margin: 2px 0px;
}

QPushButton.nav_btn:hover {
    background-color: #f1f5f9;
    color: #0f172a;
    border-radius: 0px 6px 6px 0px;
}

QPushButton.nav_btn[active="true"] {
    background-color: rgba(217, 119, 6, 0.08);
    color: #d97706;
    border-left: 4px solid #d97706;
    border-radius: 0px 6px 6px 0px;
}

/* Cards */
QFrame.stat_card {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 18px;
}

QLabel.stat_title {
    color: #64748b;
    font-size: 12px;
    text-transform: uppercase;
    font-weight: 700;
    letter-spacing: 0.5px;
}

QLabel.stat_value {
    color: #0f172a;
    font-size: 24px;
    font-weight: 800;
    margin-top: 5px;
}

/* Tables and Trees */
QTableWidget, QTreeWidget {
    background-color: #ffffff;
    alternate-background-color: #f8fafc;
    color: #334155;
    border: 1px solid #e2e8f0;
    gridline-color: #e2e8f0;
    border-radius: 8px;
    font-size: 13px;
    outline: none;
}

QTableWidget::item, QTreeWidget::item {
    padding: 12px;
    border-bottom: 1px solid #f1f5f9;
}

QTableWidget::item:selected, QTreeWidget::item:selected {
    background-color: rgba(217, 119, 6, 0.1);
    color: #d97706;
}

QHeaderView::section {
    background-color: #f8fafc;
    color: #64748b;
    padding: 12px 8px;
    border: none;
    border-bottom: 2px solid #e2e8f0;
    font-weight: 800;
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

/* Buttons */
QPushButton.primary_btn {
    background-color: #d97706;
    color: #ffffff;
    border: none;
    border-radius: 6px;
    padding: 10px 20px;
    font-weight: 800;
    font-size: 13px;
}

QPushButton.primary_btn:hover {
    background-color: #f59e0b;
}

QPushButton.primary_btn:pressed {
    background-color: #b45309;
}

QPushButton.secondary_btn {
    background-color: #ffffff;
    color: #334155;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 10px 20px;
    font-size: 13px;
    font-weight: 600;
}

QPushButton.secondary_btn:hover {
    background-color: #f8fafc;
    border: 1px solid #94a3b8;
}

QPushButton.danger_btn {
    background-color: #ef4444;
    color: #ffffff;
    border: none;
    border-radius: 6px;
    padding: 10px 20px;
    font-weight: 800;
    font-size: 13px;
}

QPushButton.danger_btn:hover {
    background-color: #f87171;
}

QPushButton.danger_btn:pressed {
    background-color: #dc2626;
}

/* Inputs and Forms */
QLineEdit, QComboBox, QTextEdit, QDateEdit, QDoubleSpinBox, QSpinBox {
    background-color: #ffffff;
    color: #0f172a;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 8px 12px;
    font-size: 13px;
}

QLineEdit:focus, QComboBox:focus, QTextEdit:focus, QDateEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus {
    border: 1.5px solid #d97706;
    background-color: #ffffff;
}

QLineEdit#search_bar {
    background-color: #ffffff;
    border-radius: 20px;
    padding: 10px 20px;
    border: 1px solid #cbd5e1;
    font-size: 13px;
    color: #0f172a;
    min-width: 280px;
}

QLineEdit#search_bar:focus {
    border: 1.5px solid #d97706;
}

/* Dialogs */
QDialog {
    background-color: #f8fafc;
}

/* Scrollbars */
QScrollBar:vertical {
    border: none;
    background: #f8fafc;
    width: 10px;
    margin: 0px;
}

QScrollBar::handle:vertical {
    background: #cbd5e1;
    min-height: 30px;
    border-radius: 5px;
}

QScrollBar::handle:vertical:hover {
    background: #94a3b8;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    border: none;
    background: none;
}
"""
