import sys
import os
import db_manager
from PyQt6.QtWidgets import QApplication
from ui.main_window import MainWindow

def main():
    # 1. Initialize SQLite Database
    db_manager.init_db()
    
    # 2. Automated Safety Backup on Startup
    try:
        backup_path = db_manager.backup_db("backups", db_manager.DB_FILE)
        print(f"Automatic startup database backup saved to: {backup_path}")
    except Exception as e:
        print(f"Warning: Automatic startup database backup failed: {e}")
        
    # 3. Create Application
    app = QApplication(sys.argv)
    
    # Enable high-DPI scaling styling if not set by default
    app.setStyle('Fusion')
    
    # 4. Launch Main Window
    window = MainWindow()
    window.show()
    
    # 5. Execute Event Loop
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
