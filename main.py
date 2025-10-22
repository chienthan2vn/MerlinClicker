"""
Main entry point for Merlin Auto-Clicker application
"""
import sys
import os
from PyQt5.QtWidgets import QApplication, QMessageBox
from PyQt5.QtCore import Qt

# Add src directory to path so we can import our modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

try:
    from main_window import MainWindow
    from config import VERSION, AUTHOR
except ImportError as e:
    print(f"Import error: {e}")
    print("Make sure all required dependencies are installed:")
    print("pip install PyQt5 pywin32")
    sys.exit(1)

def main():
    """Main application function"""
    # Create QApplication instance
    app = QApplication(sys.argv)
    app.setApplicationName("Merlin Auto-Clicker")
    app.setApplicationVersion(VERSION)
    app.setOrganizationName(AUTHOR)
    
    # Set application properties
    app.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    app.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    
    try:
        # Create and show main window
        window = MainWindow()
        window.show()
        
        # Run the application
        sys.exit(app.exec_())
        
    except Exception as e:
        # Show error dialog if something goes wrong
        error_msg = f"Failed to start application: {str(e)}"
        print(error_msg)
        
        # Try to show a message box if possible
        try:
            msg_box = QMessageBox()
            msg_box.setIcon(QMessageBox.Critical)
            msg_box.setWindowTitle("Startup Error")
            msg_box.setText("Failed to start Merlin Auto-Clicker")
            msg_box.setDetailedText(error_msg)
            msg_box.exec_()
        except:
            pass
        
        sys.exit(1)

if __name__ == "__main__":
    main()
