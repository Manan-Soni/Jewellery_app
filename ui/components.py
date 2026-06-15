from PyQt6.QtWidgets import (
    QFrame, QLabel, QVBoxLayout, QHBoxLayout, QTableWidget, 
    QHeaderView, QAbstractItemView, QWidget, QLineEdit, QLayout
)
from PyQt6.QtCore import Qt

class StatCard(QFrame):
    """
    A rounded card widget showing a metric title and value.
    """
    def __init__(self, title, value_str, parent=None):
        super().__init__(parent)
        self.setObjectName("stat_card")
        self.setProperty("class", "stat_card")
        
        layout = QVBoxLayout(self)
        layout.setSpacing(6)
        layout.setContentsMargins(15, 15, 15, 15)
        
        self.title_lbl = QLabel(title)
        self.title_lbl.setObjectName("stat_title")
        self.title_lbl.setProperty("class", "stat_title")
        
        self.value_lbl = QLabel(value_str)
        self.value_lbl.setObjectName("stat_value")
        self.value_lbl.setProperty("class", "stat_value")
        
        layout.addWidget(self.title_lbl)
        layout.addWidget(self.value_lbl)
        
    def set_value(self, value_str):
        self.value_lbl.setText(value_str)

class ModernTable(QTableWidget):
    """
    A modern styled table widget with hover states and neat headers.
    """
    def __init__(self, headers, parent=None):
        super().__init__(parent)
        self.setColumnCount(len(headers))
        self.setHorizontalHeaderLabels(headers)
        self.setAlternatingRowColors(True)
        self.setShowGrid(False)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        
        # Style horizontal header
        header = self.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        header.setHighlightSections(False)
        
        # Hide vertical header (row numbers)
        self.verticalHeader().setVisible(False)
        self.verticalHeader().setDefaultSectionSize(42)

def create_form_group(label_text, input_widget):
    """
    Creates a widget wrapping a label and an input field in a neat vertical layout.
    """
    group = QWidget()
    layout = QVBoxLayout(group)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(4)
    
    label = QLabel(label_text)
    label.setStyleSheet("font-weight: 600; font-size: 11px; color: #888888; text-transform: uppercase;")
    
    layout.addWidget(label)
    if isinstance(input_widget, QLayout):
        layout.addLayout(input_widget)
    else:
        layout.addWidget(input_widget)
    
    return group
