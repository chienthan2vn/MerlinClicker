"""
Windows API handler for window detection and mouse automation
"""
import win32gui
import win32con
import win32api
import win32process
import time
from typing import List, Tuple, Dict, Optional


class WindowInfo:
    """Class to store window information"""
    def __init__(self, hwnd: int, title: str, class_name: str = ""):
        self.hwnd = hwnd
        self.title = title
        self.class_name = class_name
        
    def __str__(self):
        return f"{self.title} (HWND: {self.hwnd})"


class WindowHandler:
    """Handler for Windows API operations"""
    
    @staticmethod
    def get_open_windows() -> List[WindowInfo]:
        """Get list of all visible windows"""
        windows = []
        
        def enum_window_callback(hwnd, windows):
            if win32gui.IsWindowVisible(hwnd):
                window_title = win32gui.GetWindowText(hwnd)
                if window_title.strip():  # Only windows with titles
                    class_name = win32gui.GetClassName(hwnd)
                    windows.append(WindowInfo(hwnd, window_title, class_name))
            return True
        
        win32gui.EnumWindows(enum_window_callback, windows)
        return windows
    
    @staticmethod
    def get_window_rect(hwnd: int) -> Optional[Tuple[int, int, int, int]]:
        """Get window rectangle (left, top, right, bottom)"""
        try:
            return win32gui.GetWindowRect(hwnd)
        except Exception:
            return None
    
    @staticmethod
    def get_client_rect(hwnd: int) -> Optional[Tuple[int, int, int, int]]:
        """Get client area rectangle"""
        try:
            return win32gui.GetClientRect(hwnd)
        except Exception:
            return None
    
    @staticmethod
    def is_window_valid(hwnd: int) -> bool:
        """Check if window handle is still valid"""
        try:
            return win32gui.IsWindow(hwnd) and win32gui.IsWindowVisible(hwnd)
        except Exception:
            return False
    
    @staticmethod
    def bring_window_to_front(hwnd: int) -> bool:
        """Bring window to front"""
        try:
            win32gui.SetForegroundWindow(hwnd)
            return True
        except Exception:
            return False
    
    @staticmethod
    def client_to_screen(hwnd: int, x: int, y: int) -> Optional[Tuple[int, int]]:
        """Convert client coordinates to screen coordinates"""
        try:
            point = win32gui.ClientToScreen(hwnd, (x, y))
            return point
        except Exception:
            return None
    
    @staticmethod
    def send_click(hwnd: int, x: int, y: int, click_type: str = "Left Click") -> bool:
        """Send mouse click to specific window at coordinates"""
        try:
            # Convert to screen coordinates
            screen_pos = WindowHandler.client_to_screen(hwnd, x, y)
            if not screen_pos:
                return False
            
            screen_x, screen_y = screen_pos
            
            # Map click types to Windows messages
            click_messages = {
                "Left Click": (win32con.WM_LBUTTONDOWN, win32con.WM_LBUTTONUP),
                "Right Click": (win32con.WM_RBUTTONDOWN, win32con.WM_RBUTTONUP),
                "Middle Click": (win32con.WM_MBUTTONDOWN, win32con.WM_MBUTTONUP),
                "Double Click": (win32con.WM_LBUTTONDBLCLK, None)
            }
            
            if click_type == "Move Mouse":
                # For mouse move, just post WM_MOUSEMOVE
                lparam = win32api.MAKELONG(x, y)
                win32gui.PostMessage(hwnd, win32con.WM_MOUSEMOVE, 0, lparam)
                return True
            
            if click_type not in click_messages:
                return False
            
            down_msg, up_msg = click_messages[click_type]
            lparam = win32api.MAKELONG(x, y)
            
            # Send mouse down message
            win32gui.PostMessage(hwnd, down_msg, 0, lparam)
            
            # For double click, we don't need to send up message
            if click_type == "Double Click":
                time.sleep(0.01)  # Small delay for double click
                win32gui.PostMessage(hwnd, win32con.WM_LBUTTONUP, 0, lparam)
            elif up_msg:
                # Small delay between down and up
                time.sleep(0.01)
                win32gui.PostMessage(hwnd, up_msg, 0, lparam)
            
            return True
            
        except Exception as e:
            print(f"Error sending click: {e}")
            return False
    
    @staticmethod
    def get_cursor_pos() -> Tuple[int, int]:
        """Get current cursor position"""
        return win32gui.GetCursorPos()
    
    @staticmethod
    def screen_to_client(hwnd: int, x: int, y: int) -> Optional[Tuple[int, int]]:
        """Convert screen coordinates to client coordinates"""
        try:
            point = win32gui.ScreenToClient(hwnd, (x, y))
            return point
        except Exception:
            return None
