"""
Script runner for executing automated actions in separate thread
"""
import time
import threading
from typing import List, Dict, Any, Callable
from PyQt5.QtCore import QObject, pyqtSignal
from core.win_handler import WindowHandler

class Action:
    """Class representing a single action in the script"""
    def __init__(self, name: str = "", action_type: str = "Left Click", 
                 x: int = 0, y: int = 0, delay_ms: int = 1000, 
                 repeat_count: int = 1, comment: str = ""):
        self.name = name
        self.action_type = action_type
        self.x = x
        self.y = y
        self.delay_ms = delay_ms
        self.repeat_count = repeat_count
        self.comment = comment
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert action to dictionary for JSON serialization"""
        return {
            'name': self.name,
            'action_type': self.action_type,
            'x': self.x,
            'y': self.y,
            'delay_ms': self.delay_ms,
            'repeat_count': self.repeat_count,
            'comment': self.comment
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Action':
        """Create action from dictionary"""
        return cls(
            name=data.get('name', ''),
            action_type=data.get('action_type', 'Left Click'),
            x=data.get('x', 0),
            y=data.get('y', 0),
            delay_ms=data.get('delay_ms', 1000),
            repeat_count=data.get('repeat_count', 1),
            comment=data.get('comment', '')
        )

class ScriptRunner(QObject):
    """Thread-safe script runner with Qt signals"""
    
    # Signals for communication with UI
    script_started = pyqtSignal()
    script_finished = pyqtSignal()
    script_stopped = pyqtSignal()
    action_executed = pyqtSignal(int, str)  # action_index, action_name
    script_progress = pyqtSignal(int, int)  # current_iteration, total_iterations
    error_occurred = pyqtSignal(str)  # error_message
    
    def __init__(self):
        super().__init__()
        self.actions: List[Action] = []
        self.target_hwnd: int = 0
        self.script_repeat_count: int = 1
        self.is_running: bool = False
        self.should_stop: bool = False
        self.runner_thread: threading.Thread = None
    
    def set_script(self, actions: List[Action], target_hwnd: int, repeat_count: int = 1):
        """Set the script to be executed"""
        self.actions = actions.copy()
        self.target_hwnd = target_hwnd
        self.script_repeat_count = repeat_count
    
    def start_script(self):
        """Start script execution in separate thread"""
        if self.is_running:
            return False
        
        if not self.actions:
            self.error_occurred.emit("No actions to execute")
            return False
        
        if not WindowHandler.is_window_valid(self.target_hwnd):
            self.error_occurred.emit("Target window is no longer valid")
            return False
        
        self.should_stop = False
        self.is_running = True
        self.runner_thread = threading.Thread(target=self._run_script, daemon=True)
        self.runner_thread.start()
        return True
    
    def stop_script(self):
        """Stop script execution"""
        self.should_stop = True
    
    def _run_script(self):
        """Internal method to run the script (runs in separate thread)"""
        try:
            self.script_started.emit()
            
            total_iterations = self.script_repeat_count
            
            for iteration in range(self.script_repeat_count):
                if self.should_stop:
                    break
                
                # Emit progress signal
                self.script_progress.emit(iteration + 1, total_iterations)
                
                # Execute all actions in the script
                for action_index, action in enumerate(self.actions):
                    if self.should_stop:
                        break
                    
                    # Check if target window is still valid
                    if not WindowHandler.is_window_valid(self.target_hwnd):
                        self.error_occurred.emit("Target window closed during execution")
                        break
                    
                    # Execute the action multiple times if needed
                    for repeat in range(action.repeat_count):
                        if self.should_stop:
                            break
                        
                        # Execute the action
                        success = self._execute_action(action)
                        if not success:
                            self.error_occurred.emit(f"Failed to execute action: {action.name}")
                            break
                        
                        # Emit action executed signal
                        self.action_executed.emit(action_index, action.name)
                        
                        # Wait for the specified delay (but check for stop signal)
                        self._wait_with_stop_check(action.delay_ms / 1000.0)
                        
                        if self.should_stop:
                            break
                    
                    if self.should_stop:
                        break
                
                if self.should_stop:
                    break
            
            # Emit completion signals
            if self.should_stop:
                self.script_stopped.emit()
            else:
                self.script_finished.emit()
                
        except Exception as e:
            self.error_occurred.emit(f"Script execution error: {str(e)}")
        finally:
            self.is_running = False
    
    def _execute_action(self, action: Action) -> bool:
        """Execute a single action"""
        try:
            return WindowHandler.send_click(
                self.target_hwnd, 
                action.x, 
                action.y, 
                action.action_type
            )
        except Exception as e:
            print(f"Error executing action {action.name}: {e}")
            return False
    
    def _wait_with_stop_check(self, seconds: float):
        """Wait for specified time while checking for stop signal"""
        start_time = time.time()
        while time.time() - start_time < seconds:
            if self.should_stop:
                break
            time.sleep(0.01)  # Small sleep to prevent busy waiting
    
    def is_script_running(self) -> bool:
        """Check if script is currently running"""
        return self.is_running
    
    def get_action_count(self) -> int:
        """Get number of actions in current script"""
        return len(self.actions)
