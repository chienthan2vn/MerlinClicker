"""
Main window class for Merlin Auto-Clicker
"""
import sys
import json
import os
import win32api
import win32con
import win32gui
from typing import List, Optional
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QLabel, QComboBox, QPushButton, QLineEdit, QSpinBox,
                             QTableWidget, QTableWidgetItem, QGroupBox, QStatusBar,
                             QMessageBox, QFileDialog, QHeaderView, QAbstractItemView,
                             QShortcut, QDialog)
from PyQt5.QtCore import Qt, QTimer, pyqtSlot, pyqtSignal
from PyQt5.QtGui import QKeySequence, QIcon

from config import (VERSION, AUTHOR, ACTION_TYPES, DEFAULT_DELAY_MS, 
                     DEFAULT_REPEAT_COUNT, DEFAULT_SCRIPT_REPEAT, CAPTURE_HOTKEY,
                     SCRIPT_FILE_FILTER)
from core.win_handler import WindowHandler, WindowInfo
from core.script_runner import ScriptRunner, Action

class MainWindow(QMainWindow):
    """Main application window"""
    
    # Signal for coordinate capture
    coordinates_captured = pyqtSignal(int, int)
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Merlin Auto-Clicker")
        self.setMinimumSize(800, 600)
        
        # Set application logo
        try:
            logo_path = os.path.join(os.path.dirname(__file__), "image", "logo.ico")
            if os.path.exists(logo_path):
                self.setWindowIcon(QIcon(logo_path))
        except Exception as e:
            print(f"Could not load logo: {e}")
        
        # Core components
        self.script_runner = ScriptRunner()
        self.actions: List[Action] = []
        self.target_window: Optional[WindowInfo] = None
        self.capture_mode = False
        
        # UI setup
        self.setup_ui()
        self.setup_connections()
        self.setup_shortcuts()
        self.refresh_windows()
        
        # Timer for capture mode
        self.capture_timer = QTimer()
        self.capture_timer.timeout.connect(self.check_capture_click)
        
    def setup_ui(self):
        """Setup the user interface"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        # Block 0: Help Button
        help_layout = QHBoxLayout()
        self.help_btn = QPushButton("Help")
        self.help_btn.setStyleSheet("QPushButton { font-weight: bold; color: blue; }")
        help_layout.addWidget(self.help_btn)
        help_layout.addStretch()
        main_layout.addLayout(help_layout)
        
        # Block 1: Target Window Selection
        window_group = QGroupBox("Target Window Selection")
        window_layout = QHBoxLayout(window_group)
        
        window_layout.addWidget(QLabel("Target Window:"))
        self.window_combo = QComboBox()
        self.window_combo.setMinimumWidth(300)
        window_layout.addWidget(self.window_combo)
        
        self.refresh_btn = QPushButton("Refresh")
        window_layout.addWidget(self.refresh_btn)
        window_layout.addStretch()
        
        main_layout.addWidget(window_group)
        
        # Block 2: Action Configuration
        action_group = QGroupBox("Action Configuration")
        action_layout = QVBoxLayout(action_group)
        
        # Capture and coordinates row
        capture_row = QHBoxLayout()
        self.capture_btn = QPushButton(f"Capture ({CAPTURE_HOTKEY})")
        self.capture_btn.setStyleSheet("QPushButton { font-weight: bold; }")
        capture_row.addWidget(self.capture_btn)
        
        capture_row.addWidget(QLabel("X Coordinate:"))
        self.x_coord_edit = QLineEdit()
        self.x_coord_edit.setFixedWidth(60)
        self.x_coord_edit.setPlaceholderText("X")
        capture_row.addWidget(self.x_coord_edit)
        
        capture_row.addWidget(QLabel("Y Coordinate:"))
        self.y_coord_edit = QLineEdit()
        self.y_coord_edit.setFixedWidth(60)
        self.y_coord_edit.setPlaceholderText("Y")
        capture_row.addWidget(self.y_coord_edit)
        
        capture_row.addStretch()
        
        action_layout.addLayout(capture_row)
        
        # Action type and delay row
        config_row1 = QHBoxLayout()
        config_row1.addWidget(QLabel("Action Type:"))
        self.action_type_combo = QComboBox()
        self.action_type_combo.addItems(ACTION_TYPES)
        config_row1.addWidget(self.action_type_combo)
        
        config_row1.addWidget(QLabel("Delay (ms):"))
        self.delay_spin = QSpinBox()
        self.delay_spin.setRange(0, 999999)
        self.delay_spin.setValue(DEFAULT_DELAY_MS)
        config_row1.addWidget(self.delay_spin)
        config_row1.addStretch()
        
        action_layout.addLayout(config_row1)
        
        # Name and comment row
        config_row2 = QHBoxLayout()
        config_row2.addWidget(QLabel("Name:"))
        self.name_edit = QLineEdit()
        self.name_edit.setMaximumWidth(150)
        config_row2.addWidget(self.name_edit)
        
        config_row2.addWidget(QLabel("Comment:"))
        self.comment_edit = QLineEdit()
        self.comment_edit.setMinimumWidth(200)
        config_row2.addWidget(self.comment_edit)
        
        action_layout.addLayout(config_row2)
        
        # Repeat and add button row
        config_row3 = QHBoxLayout()
        config_row3.addWidget(QLabel("Repeat Action:"))
        self.repeat_spin = QSpinBox()
        self.repeat_spin.setRange(1, 999999)
        self.repeat_spin.setValue(DEFAULT_REPEAT_COUNT)
        config_row3.addWidget(self.repeat_spin)
        
        config_row3.addStretch()
        self.add_action_btn = QPushButton("Add Action")
        self.add_action_btn.setStyleSheet("QPushButton { font-weight: bold; }")
        config_row3.addWidget(self.add_action_btn)
        
        action_layout.addLayout(config_row3)
        main_layout.addWidget(action_group)
        
        # Block 3: Script Management
        script_group = QGroupBox("Script Management")
        script_layout = QVBoxLayout(script_group)
        
        # Table and buttons layout
        table_layout = QHBoxLayout()
        
        # Actions table
        self.actions_table = QTableWidget()
        self.actions_table.setColumnCount(7)
        self.actions_table.setHorizontalHeaderLabels([
            "#", "Name", "Action", "Coords (X,Y)", "Delay (ms)", "Repeat", "Comment"
        ])
        self.actions_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.actions_table.setAlternatingRowColors(True)
        
        # Resize columns
        header = self.actions_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)  # #
        header.setSectionResizeMode(1, QHeaderView.Stretch)  # Name
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)  # Action
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)  # Coords
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)  # Delay
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents)  # Repeat
        header.setSectionResizeMode(6, QHeaderView.Stretch)  # Comment
        
        table_layout.addWidget(self.actions_table)
        
        # Buttons column
        buttons_layout = QVBoxLayout()
        self.move_up_btn = QPushButton("Move Up")
        self.move_down_btn = QPushButton("Move Down")
        self.remove_btn = QPushButton("Remove")
        self.remove_all_btn = QPushButton("Remove All")
        
        buttons_layout.addWidget(self.move_up_btn)
        buttons_layout.addWidget(self.move_down_btn)
        buttons_layout.addWidget(self.remove_btn)
        buttons_layout.addWidget(self.remove_all_btn)
        buttons_layout.addStretch()
        
        table_layout.addLayout(buttons_layout)
        script_layout.addLayout(table_layout)
        
        # Script repeat count
        repeat_layout = QHBoxLayout()
        repeat_layout.addWidget(QLabel("Script Repeat Count:"))
        self.script_repeat_spin = QSpinBox()
        self.script_repeat_spin.setRange(1, 999999)
        self.script_repeat_spin.setValue(DEFAULT_SCRIPT_REPEAT)
        repeat_layout.addWidget(self.script_repeat_spin)
        repeat_layout.addStretch()
        script_layout.addLayout(repeat_layout)
        
        main_layout.addWidget(script_group)
        
        # Block 4: Main Controls
        controls_layout = QHBoxLayout()
        self.start_btn = QPushButton("Start")
        self.start_btn.setStyleSheet("QPushButton { font-weight: bold; color: green; }")
        self.save_btn = QPushButton("Save Script...")
        self.load_btn = QPushButton("Load Script...")
        
        controls_layout.addWidget(self.start_btn)
        controls_layout.addStretch()
        controls_layout.addWidget(self.save_btn)
        controls_layout.addWidget(self.load_btn)
        
        main_layout.addLayout(controls_layout)
        
        # Block 5: Status Bar
        self.status_bar = QStatusBar()
        self.status_bar.showMessage(f"Version: {VERSION}")
        self.status_bar.addPermanentWidget(QLabel(f"Author: {AUTHOR}"))
        self.setStatusBar(self.status_bar)
        
        # Initially disable buttons that require selections
        self.update_button_states()
    
    def setup_connections(self):
        """Setup signal-slot connections"""
        # UI connections
        self.help_btn.clicked.connect(self.show_help_dialog)
        self.refresh_btn.clicked.connect(self.refresh_windows)
        self.capture_btn.clicked.connect(self.toggle_capture_mode)
        self.add_action_btn.clicked.connect(self.add_action)
        self.move_up_btn.clicked.connect(self.move_action_up)
        self.move_down_btn.clicked.connect(self.move_action_down)
        self.remove_btn.clicked.connect(self.remove_action)
        self.remove_all_btn.clicked.connect(self.remove_all_actions)
        self.start_btn.clicked.connect(self.toggle_script_execution)
        self.save_btn.clicked.connect(self.save_script)
        self.load_btn.clicked.connect(self.load_script)
        
        # Table selection
        self.actions_table.itemSelectionChanged.connect(self.update_button_states)
        
        # Script runner connections
        self.script_runner.script_started.connect(self.on_script_started)
        self.script_runner.script_finished.connect(self.on_script_finished)
        self.script_runner.script_stopped.connect(self.on_script_stopped)
        self.script_runner.error_occurred.connect(self.on_script_error)
        self.script_runner.script_progress.connect(self.on_script_progress)
        
        # Coordinate capture connection
        self.coordinates_captured.connect(self.on_coordinates_captured)
    
    def setup_shortcuts(self):
        """Setup keyboard shortcuts"""
        capture_shortcut = QShortcut(QKeySequence(CAPTURE_HOTKEY), self)
        capture_shortcut.activated.connect(self.toggle_capture_mode)
    
    def show_help_dialog(self):
        """Show help dialog popup"""
        help_dialog = HelpDialog(self)
        help_dialog.exec_()
    
    def refresh_windows(self):
        """Refresh the list of available windows"""
        self.window_combo.clear()
        windows = WindowHandler.get_open_windows()
        
        for window in windows:
            self.window_combo.addItem(window.title, window)
    
    def toggle_capture_mode(self):
        """Toggle coordinate capture mode"""
        if not self.capture_mode:
            self.start_capture_mode()
        else:
            self.stop_capture_mode()
    
    def start_capture_mode(self):
        """Start coordinate capture mode"""
        if not self.get_selected_window():
            QMessageBox.warning(self, "Warning", "Please select a target window first.")
            return
        
        self.capture_mode = True
        self.capture_btn.setText("Capturing... (Press F6 to stop)")
        self.capture_btn.setStyleSheet("QPushButton { font-weight: bold; background-color: red; color: white; }")
        self.capture_timer.start(50)  # Check every 50ms
        self.status_bar.showMessage("Capture mode active. Click on the target window to capture coordinates.")
    
    def stop_capture_mode(self):
        """Stop coordinate capture mode"""
        self.capture_mode = False
        self.capture_btn.setText(f"Capture ({CAPTURE_HOTKEY})")
        self.capture_btn.setStyleSheet("QPushButton { font-weight: bold; }")
        self.capture_timer.stop()
        self.status_bar.showMessage(f"Version: {VERSION}")
    
    def check_capture_click(self):
        """Check for mouse click during capture mode using Windows API"""
        if not self.capture_mode:
            return
            
        # Get current cursor position
        x, y = win32gui.GetCursorPos()
        
        # Get target window
        target_window = self.get_selected_window()
        if target_window and WindowHandler.is_window_valid(target_window.hwnd):
            # Convert screen coordinates to client coordinates for live display
            client_coords = WindowHandler.screen_to_client(target_window.hwnd, x, y)
            if client_coords:
                client_x, client_y = client_coords
                
                # Update coordinate display in real-time
                self.x_coord_edit.setText(str(client_x))
                self.y_coord_edit.setText(str(client_y))
                
                # Update status bar with live coordinates
                self.status_bar.showMessage(f"Live coordinates: ({client_x}, {client_y}) - Click to capture")
        
        # Check for left mouse button press (detect click edge, not held state)
        left_button_state = win32api.GetAsyncKeyState(win32con.VK_LBUTTON)
        
        # Check if button was just pressed (not held down)
        if left_button_state & 0x0001:  # Check for key press edge
            # Small delay to avoid multiple triggers
            import time
            time.sleep(0.1)
            
            if target_window and WindowHandler.is_window_valid(target_window.hwnd):
                # Get window at cursor position to verify we clicked on the target
                hwnd_at_cursor = win32gui.WindowFromPoint((x, y))
                
                # Check if we clicked on the target window or any of its children
                is_target_window = (hwnd_at_cursor == target_window.hwnd or 
                                   win32gui.GetParent(hwnd_at_cursor) == target_window.hwnd or
                                   win32gui.GetAncestor(hwnd_at_cursor, win32con.GA_ROOT) == target_window.hwnd)
                
                if is_target_window:
                    # Convert screen coordinates to client coordinates
                    client_coords = WindowHandler.screen_to_client(target_window.hwnd, x, y)
                    if client_coords:
                        client_x, client_y = client_coords
                        # Emit coordinates and stop capture mode
                        self.coordinates_captured.emit(client_x, client_y)
                        self.stop_capture_mode()
                        return
                else:
                    # Show message for clicks outside target window
                    self.status_bar.showMessage(f"Click outside target window. Position: ({x}, {y}). Try clicking on the target window.")
            else:
                self.status_bar.showMessage("Target window not found or invalid. Please refresh and select again.")
    
    @pyqtSlot(int, int)
    def on_coordinates_captured(self, x: int, y: int):
        """Handle captured coordinates"""
        self.x_coord_edit.setText(str(x))
        self.y_coord_edit.setText(str(y))
        self.status_bar.showMessage(f"Coordinates captured: ({x}, {y})")
    
    def get_selected_window(self) -> Optional[WindowInfo]:
        """Get currently selected window"""
        current_data = self.window_combo.currentData()
        if isinstance(current_data, WindowInfo):
            return current_data
        return None
    
    def add_action(self):
        """Add new action to the script"""
        # Validate inputs
        if not self.x_coord_edit.text() or not self.y_coord_edit.text():
            QMessageBox.warning(self, "Warning", "Please capture coordinates first.")
            return
        
        try:
            x = int(self.x_coord_edit.text())
            y = int(self.y_coord_edit.text())
        except ValueError:
            QMessageBox.warning(self, "Warning", "Invalid coordinates.")
            return
        
        # Generate default name if none provided
        action_name = self.name_edit.text().strip()
        if not action_name:
            action_type = self.action_type_combo.currentText()
            action_number = len(self.actions) + 1
            action_name = f"{action_type} {action_number}"
        
        # Create action
        action = Action(
            name=action_name,
            action_type=self.action_type_combo.currentText(),
            x=x,
            y=y,
            delay_ms=self.delay_spin.value(),
            repeat_count=self.repeat_spin.value(),
            comment=self.comment_edit.text().strip()
        )
        
        self.actions.append(action)
        self.update_actions_table()
        self.clear_action_inputs()
        self.update_button_states()
    
    def clear_action_inputs(self):
        """Clear action input fields"""
        self.name_edit.clear()
        self.comment_edit.clear()
        self.x_coord_edit.clear()
        self.y_coord_edit.clear()
        self.delay_spin.setValue(DEFAULT_DELAY_MS)
        self.repeat_spin.setValue(DEFAULT_REPEAT_COUNT)
    
    def update_actions_table(self):
        """Update the actions table display"""
        self.actions_table.setRowCount(len(self.actions))
        
        for i, action in enumerate(self.actions):
            self.actions_table.setItem(i, 0, QTableWidgetItem(str(i + 1)))
            self.actions_table.setItem(i, 1, QTableWidgetItem(action.name))
            self.actions_table.setItem(i, 2, QTableWidgetItem(action.action_type))
            self.actions_table.setItem(i, 3, QTableWidgetItem(f"({action.x}, {action.y})"))
            self.actions_table.setItem(i, 4, QTableWidgetItem(str(action.delay_ms)))
            self.actions_table.setItem(i, 5, QTableWidgetItem(str(action.repeat_count)))
            self.actions_table.setItem(i, 6, QTableWidgetItem(action.comment))
    
    def get_selected_row(self) -> int:
        """Get currently selected row index"""
        current_row = self.actions_table.currentRow()
        return current_row if current_row >= 0 else -1
    
    def move_action_up(self):
        """Move selected action up"""
        row = self.get_selected_row()
        if row > 0:
            self.actions[row], self.actions[row - 1] = self.actions[row - 1], self.actions[row]
            self.update_actions_table()
            self.actions_table.selectRow(row - 1)
    
    def move_action_down(self):
        """Move selected action down"""
        row = self.get_selected_row()
        if 0 <= row < len(self.actions) - 1:
            self.actions[row], self.actions[row + 1] = self.actions[row + 1], self.actions[row]
            self.update_actions_table()
            self.actions_table.selectRow(row + 1)
    
    def remove_action(self):
        """Remove selected action"""
        row = self.get_selected_row()
        if row >= 0:
            del self.actions[row]
            self.update_actions_table()
            self.update_button_states()
    
    def remove_all_actions(self):
        """Remove all actions"""
        if self.actions:
            reply = QMessageBox.question(
                self, "Confirm", "Are you sure you want to remove all actions?",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                self.actions.clear()
                self.update_actions_table()
                self.update_button_states()
    
    def update_button_states(self):
        """Update button enabled/disabled states"""
        has_actions = bool(self.actions)
        has_selection = self.get_selected_row() >= 0
        is_running = self.script_runner.is_script_running()
        
        # Action management buttons
        self.move_up_btn.setEnabled(has_selection and not is_running)
        self.move_down_btn.setEnabled(has_selection and not is_running)
        self.remove_btn.setEnabled(has_selection and not is_running)
        self.remove_all_btn.setEnabled(has_actions and not is_running)
        
        # Main control buttons
        self.add_action_btn.setEnabled(not is_running)
        self.save_btn.setEnabled(has_actions and not is_running)
        self.load_btn.setEnabled(not is_running)
    
    def toggle_script_execution(self):
        """Start or stop script execution"""
        if not self.script_runner.is_script_running():
            self.start_script()
        else:
            self.stop_script()
    
    def start_script(self):
        """Start script execution"""
        if not self.actions:
            QMessageBox.warning(self, "Warning", "No actions to execute.")
            return
        
        target_window = self.get_selected_window()
        if not target_window:
            QMessageBox.warning(self, "Warning", "Please select a target window.")
            return
        
        if not WindowHandler.is_window_valid(target_window.hwnd):
            QMessageBox.warning(self, "Warning", "Selected window is no longer valid.")
            self.refresh_windows()
            return
        
        # Setup and start script
        repeat_count = self.script_repeat_spin.value()
        self.script_runner.set_script(self.actions, target_window.hwnd, repeat_count)
        self.script_runner.start_script()
    
    def stop_script(self):
        """Stop script execution"""
        self.script_runner.stop_script()
    
    @pyqtSlot()
    def on_script_started(self):
        """Handle script started signal"""
        self.start_btn.setText("Stop")
        self.start_btn.setStyleSheet("QPushButton { font-weight: bold; color: red; }")
        self.status_bar.showMessage("Script is running...")
        self.update_button_states()
    
    @pyqtSlot()
    def on_script_finished(self):
        """Handle script finished signal"""
        self.start_btn.setText("Start")
        self.start_btn.setStyleSheet("QPushButton { font-weight: bold; color: green; }")
        self.status_bar.showMessage("Script completed successfully.")
        self.update_button_states()
    
    @pyqtSlot()
    def on_script_stopped(self):
        """Handle script stopped signal"""
        self.start_btn.setText("Start")
        self.start_btn.setStyleSheet("QPushButton { font-weight: bold; color: green; }")
        self.status_bar.showMessage("Script stopped by user.")
        self.update_button_states()
    
    @pyqtSlot(str)
    def on_script_error(self, error_message: str):
        """Handle script error signal"""
        self.start_btn.setText("Start")
        self.start_btn.setStyleSheet("QPushButton { font-weight: bold; color: green; }")
        self.status_bar.showMessage(f"Script error: {error_message}")
        self.update_button_states()
        QMessageBox.critical(self, "Script Error", error_message)
    
    @pyqtSlot(int, int)
    def on_script_progress(self, current: int, total: int):
        """Handle script progress signal"""
        self.status_bar.showMessage(f"Script running... Iteration {current}/{total}")
    
    def save_script(self):
        """Save current script to file"""
        if not self.actions:
            QMessageBox.warning(self, "Warning", "No actions to save.")
            return
        
        filename, _ = QFileDialog.getSaveFileName(
            self, "Save Script", "", SCRIPT_FILE_FILTER
        )
        
        if filename:
            try:
                script_data = {
                    'version': VERSION,
                    'script_repeat_count': self.script_repeat_spin.value(),
                    'actions': [action.to_dict() for action in self.actions]
                }
                
                with open(filename, 'w') as f:
                    json.dump(script_data, f, indent=2)
                
                self.status_bar.showMessage(f"Script saved: {os.path.basename(filename)}")
                
            except Exception as e:
                QMessageBox.critical(self, "Save Error", f"Failed to save script: {str(e)}")
    
    def load_script(self):
        """Load script from file"""
        filename, _ = QFileDialog.getOpenFileName(
            self, "Load Script", "", SCRIPT_FILE_FILTER
        )
        
        if filename:
            try:
                with open(filename, 'r') as f:
                    script_data = json.load(f)
                
                # Validate script data
                if 'actions' not in script_data:
                    raise ValueError("Invalid script file format")
                
                # Load actions
                self.actions.clear()
                for action_data in script_data['actions']:
                    action = Action.from_dict(action_data)
                    self.actions.append(action)
                
                # Load script repeat count if available
                if 'script_repeat_count' in script_data:
                    self.script_repeat_spin.setValue(script_data['script_repeat_count'])
                else:
                    # For backward compatibility with older script files
                    self.script_repeat_spin.setValue(DEFAULT_SCRIPT_REPEAT)
                
                self.update_actions_table()
                self.update_button_states()
                self.status_bar.showMessage(f"Script loaded: {os.path.basename(filename)}")
                
            except Exception as e:
                QMessageBox.critical(self, "Load Error", f"Failed to load script: {str(e)}")
    
    def closeEvent(self, event):
        """Handle window close event"""
        if self.script_runner.is_script_running():
            reply = QMessageBox.question(
                self, "Confirm Exit", 
                "Script is currently running. Do you want to stop it and exit?",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                self.script_runner.stop_script()
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()

class HelpDialog(QDialog):
    """Help dialog with Vietnamese guidelines"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("User Guide")
        self.setFixedSize(600, 450)
        self.setup_ui()
    
    def setup_ui(self):
        """Setup help dialog UI"""
        layout = QVBoxLayout(self)
        
        # Create concise help content with English numbering
        help_text = QLabel(
            "<h2>🎯 Merlin Auto-Clicker</h2><br>"
            
            "<b>1. Select Target Window</b><br>"
            "• Chọn ứng dụng từ dropdown → Nhấn Refresh nếu cần<br><br>"
            
            "<b>2. Capture Coordinates</b><br>"
            "• Nhấn Capture (F6) → Di chuyển mouse → Click để lưu<br>"
            "• Coordinates hiển thị real-time trong X, Y boxes<br><br>"
            
            "<b>3. Configure Action</b><br>"
            "• Chọn Action Type và Delay (ms)<br>"
            "• Name tự động generate nếu bỏ trống<br><br>"
            
            "<b>4. Add to Script</b><br>"
            "• Nhấn Add Action → Lặp lại để build script<br><br>"
            
            "<b>5. Execute Script</b><br>"
            "• Đặt Script Repeat Count → Nhấn Start<br><br>"
            
            "<b>6. Save/Load</b><br>"
            "• Save Script để lưu file JSON<br>"
            "• Load Script để nạp file đã lưu<br>"
        )
        
        help_text.setWordWrap(True)
        help_text.setAlignment(Qt.AlignTop)
        help_text.setStyleSheet("""
            QLabel {
                padding: 15px;
                background-color: #f9f9f9;
                border: 1px solid #ddd;
                border-radius: 8px;
                line-height: 1.4;
            }
        """)
        
        # Add to scroll area for long text
        from PyQt5.QtWidgets import QScrollArea
        scroll_area = QScrollArea()
        scroll_area.setWidget(help_text)
        scroll_area.setWidgetResizable(True)
        layout.addWidget(scroll_area)
        
        # Close button
        close_layout = QHBoxLayout()
        close_layout.addStretch()
        close_btn = QPushButton("Close")
        close_btn.setFixedWidth(120)
        close_btn.clicked.connect(self.accept)
        close_layout.addWidget(close_btn)
        layout.addLayout(close_layout)
