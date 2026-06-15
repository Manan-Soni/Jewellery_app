from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QMessageBox, 
    QLabel, QFileDialog, QFrame, QGridLayout, QDoubleSpinBox
)
from PyQt6.QtCore import Qt
import db_manager
import os

class SettingsPage(QWidget):
    """
    Settings Panel handling Local Backups, DB Restores, and Theme descriptions.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        # Section A: Daily Metal Rates
        rates_title = QLabel("Daily Metal Rates (per gram)")
        rates_title.setStyleSheet("font-size: 15px; font-weight: bold; color: #D4AF37;")
        layout.addWidget(rates_title)
        
        rates_card = QFrame()
        rates_card.setObjectName("stat_card")
        rates_card.setProperty("class", "stat_card")
        rates_layout = QGridLayout(rates_card)
        rates_layout.setSpacing(12)
        
        # Inputs
        self.gold24_input = QDoubleSpinBox()
        self.gold24_input.setRange(0.0, 999999.0)
        self.gold24_input.setPrefix("Rs ")
        
        self.gold22_input = QDoubleSpinBox()
        self.gold22_input.setRange(0.0, 999999.0)
        self.gold22_input.setPrefix("Rs ")
        
        self.silver_input = QDoubleSpinBox()
        self.silver_input.setRange(0.0, 999999.0)
        self.silver_input.setPrefix("Rs ")
        
        self.platinum_input = QDoubleSpinBox()
        self.platinum_input.setRange(0.0, 999999.0)
        self.platinum_input.setPrefix("Rs ")
        
        rates_layout.addWidget(QLabel("Gold 24K Rate:"), 0, 0)
        rates_layout.addWidget(self.gold24_input, 0, 1)
        rates_layout.addWidget(QLabel("Gold 22K Rate:"), 0, 2)
        rates_layout.addWidget(self.gold22_input, 0, 3)
        
        rates_layout.addWidget(QLabel("Silver Rate:"), 1, 0)
        rates_layout.addWidget(self.silver_input, 1, 1)
        rates_layout.addWidget(QLabel("Platinum Rate:"), 1, 2)
        rates_layout.addWidget(self.platinum_input, 1, 3)
        
        self.save_rates_btn = QPushButton("Save Rates")
        self.save_rates_btn.setProperty("class", "primary_btn")
        self.save_rates_btn.clicked.connect(self.save_rates)
        rates_layout.addWidget(self.save_rates_btn, 2, 0, 1, 4, Qt.AlignmentFlag.AlignRight)
        
        layout.addWidget(rates_card)
        
        # Section B: Database Utilities
        db_title = QLabel("Database & Backup Manager")
        db_title.setStyleSheet("font-size: 15px; font-weight: bold; color: #D4AF37;")
        layout.addWidget(db_title)
        
        db_card = QFrame()
        db_card.setObjectName("stat_card")
        db_card.setProperty("class", "stat_card")
        db_card_layout = QVBoxLayout(db_card)
        db_card_layout.setSpacing(12)
        
        db_info_lbl = QLabel(
            "Safeguard your ledger data. You can back up your database file locally at any time, "
            "or restore it using a previously saved backup file (.db)."
        )
        db_info_lbl.setWordWrap(True)
        db_card_layout.addWidget(db_info_lbl)
        
        # Backup/Restore Buttons
        btn_layout = QHBoxLayout()
        
        self.backup_btn = QPushButton("Create Database Backup")
        self.backup_btn.setProperty("class", "primary_btn")
        self.backup_btn.clicked.connect(self.create_backup)
        
        self.restore_btn = QPushButton("Restore Database")
        self.restore_btn.setProperty("class", "secondary_btn")
        self.restore_btn.clicked.connect(self.restore_db)
        
        btn_layout.addWidget(self.backup_btn)
        btn_layout.addWidget(self.restore_btn)
        btn_layout.addStretch()
        
        db_card_layout.addLayout(btn_layout)
        layout.addWidget(db_card)
        
        # Section B: Excel Reports Info
        excel_title = QLabel("Excel Reports Directory")
        excel_title.setStyleSheet("font-size: 15px; font-weight: bold; color: #D4AF37;")
        layout.addWidget(excel_title)
        
        excel_card = QFrame()
        excel_card.setObjectName("stat_card")
        excel_card.setProperty("class", "stat_card")
        excel_card_layout = QVBoxLayout(excel_card)
        excel_card_layout.setSpacing(10)
        
        # Find path
        reports_abs_path = os.path.abspath("excel_reports")
        excel_info_lbl = QLabel(
            f"Excel files are automatically synchronized and sorted by month.\n"
            f"Directory Path: {reports_abs_path}\n\n"
            f"To access your monthly ledgers, browse the 'excel_reports' folder in your application root directory."
        )
        excel_info_lbl.setWordWrap(True)
        excel_card_layout.addWidget(excel_info_lbl)
        layout.addWidget(excel_card)
        
        # Section C: About / Credits
        about_title = QLabel("About Jewelry Ledger")
        about_title.setStyleSheet("font-size: 15px; font-weight: bold; color: #D4AF37;")
        layout.addWidget(about_title)
        
        about_card = QFrame()
        about_card.setObjectName("stat_card")
        about_card.setProperty("class", "stat_card")
        about_card_layout = QVBoxLayout(about_card)
        
        about_lbl = QLabel(
            "Jewelry Ledger v1.0.0\n"
            "An offline-first digital ledger built using Python, PyQt6, SQLite, and OpenPyXL.\n"
            "Designed to be fast, keyboard-friendly, and secure.\n\n"
            "Developed in 2026."
        )
        about_lbl.setWordWrap(True)
        about_card_layout.addWidget(about_lbl)
        layout.addWidget(about_card)
        
        layout.addStretch()
        self.load_rates()
        
    def load_rates(self):
        self.gold24_input.setValue(db_manager.get_setting("rate_gold24", 7500.0))
        self.gold22_input.setValue(db_manager.get_setting("rate_gold22", 6900.0))
        self.silver_input.setValue(db_manager.get_setting("rate_silver", 90.0))
        self.platinum_input.setValue(db_manager.get_setting("rate_platinum", 4500.0))
        
    def save_rates(self):
        db_manager.set_setting("rate_gold24", self.gold24_input.value())
        db_manager.set_setting("rate_gold22", self.gold22_input.value())
        db_manager.set_setting("rate_silver", self.silver_input.value())
        db_manager.set_setting("rate_platinum", self.platinum_input.value())
        QMessageBox.information(self, "Success", "Daily metal rates updated successfully.")
        
    def create_backup(self):
        """Creates a timed backup file or lets the user choose a location."""
        # Ask if they want automatic folder backup or select location
        reply = QMessageBox.question(
            self, "Backup Option",
            "Would you like to save this backup to a custom directory?\n"
            "(Click 'No' to save it automatically in the application backups folder)",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No | QMessageBox.StandardButton.Cancel
        )
        
        if reply == QMessageBox.StandardButton.Cancel:
            return
            
        if reply == QMessageBox.StandardButton.Yes:
            # Custom Save Dialog
            file_path, _ = QFileDialog.getSaveFileName(
                self, "Save Database Backup", 
                os.path.join(os.path.expanduser("~"), "Documents", "jewelry_ledger_backup.db"),
                "SQLite Databases (*.db)"
            )
            if file_path:
                try:
                    db_manager.backup_db(os.path.dirname(file_path), db_manager.DB_FILE)
                    # Rename generated file to matching file_path
                    shutil_backup_src = db_manager.backup_db(os.path.dirname(file_path), db_manager.DB_FILE)
                    if os.path.exists(file_path):
                        os.remove(file_path)
                    os.rename(shutil_backup_src, file_path)
                    QMessageBox.information(self, "Backup Success", f"Backup saved successfully at:\n{file_path}")
                except Exception as e:
                    QMessageBox.critical(self, "Backup Error", f"Failed to save backup: {e}")
        else:
            # Automatic Folder
            try:
                backup_file = db_manager.backup_db("backups", db_manager.DB_FILE)
                abs_backup_path = os.path.abspath(backup_file)
                QMessageBox.information(self, "Backup Success", f"Backup saved successfully at:\n{abs_backup_path}")
            except Exception as e:
                QMessageBox.critical(self, "Backup Error", f"Failed to save backup: {e}")
                
    def restore_db(self):
        """Restores the active database using a selected backup file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Backup File to Restore", "", "SQLite Databases (*.db)"
        )
        if not file_path:
            return
            
        reply = QMessageBox.warning(
            self, "Confirm Restore",
            "Warning: Restoring the database will overwrite ALL current data in the application.\n"
            "This action cannot be undone.\n\n"
            "Are you sure you want to proceed?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                db_manager.restore_db(file_path, db_manager.DB_FILE)
                QMessageBox.information(
                    self, "Restore Success", 
                    "Database restored successfully. Please restart the application or refresh your view to load updated records."
                )
                # Call refresh on parent main window stack if available
                # Actually, our main window has reference to pages and will reload on toggle
                window = self.window()
                if hasattr(window, "refresh_active_page"):
                    window.refresh_active_page()
            except Exception as e:
                QMessageBox.critical(self, "Restore Error", f"Failed to restore database: {e}")
