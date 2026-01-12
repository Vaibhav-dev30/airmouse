import sys
import cv2
import time
import numpy as np
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QThread, pyqtSignal, Qt

from src.hand_tracking import HandDetector
from src.gesture_logic import GestureProcessor
from src.mouse_controller import MouseController
from src.ui_antigravity import AntigravityDashboard

class AirMouseWorker(QThread):
    # Signals to update UI
    # x, y, gesture_text, fps, hand_data (list of dicts for visualization)
    state_signal = pyqtSignal(int, int, str, float, list) 
    
    def __init__(self):
        super().__init__()
        self.running = True

    def run(self):
        # Initialize Modules
        detector = HandDetector(max_hands=1)
        gesture_processor = GestureProcessor()
        mouse_controller = MouseController(smoothing=0.15, dead_zone=3.0)
        
        cap = cv2.VideoCapture(0)
        cap.set(3, 640) # Width
        cap.set(4, 480) # Height
        
        p_time = 0
        
        # System State
        # States: "IDLE", "ACTIVE"
        self.system_state = "ACTIVE" # Default active
        self.state_stabilizer = 0

        while self.running:
            success, img = cap.read()
            if not success:
                continue
            
            # Flip image
            img = cv2.flip(img, 1)

            # 1. Find Hands
            detector.find_hands(img, draw=False) 
            all_hands = detector.find_position(img)
            
            x_val, y_val = mouse_controller.cloc_x, mouse_controller.cloc_y
            current_gesture = "IDLE"
            
            # Process Hand (Single)
            if all_hands:
                hand = all_hands[0] # Max hands is 1
                lm_list = hand['landmarks']
                
                # Detect Gesture & Steps
                gesture, info = gesture_processor.detect_gesture(lm_list)
                current_gesture = gesture 
                
                # ---------------------------
                # ACTION DISPATCH
                # ---------------------------
                if gesture == "MOVE":
                    if "index_tip" in info:
                        x1, y1 = info['index_tip'][1], info['index_tip'][2]
                        x_val, y_val = mouse_controller.move(x1, y1, 640, 480)
                
                elif gesture == "LEFT_CLICK":
                    mouse_controller.click('left')
                    if "center" in info:
                        cx, cy = info["center"]
                        x_val, y_val = mouse_controller.move(cx, cy, 640, 480)

                elif gesture == "RIGHT_CLICK":
                    mouse_controller.click('right')
                    if "center" in info: 
                            pass 
                
                # WINDOWS GESTURES (SWIPES)
                # Pass 'steps' from info to execute_shortcut
                elif gesture.startswith("SWIPE_"):
                    steps = info.get("steps", 1)
                    
                    if gesture.endswith("UP"):
                        if "SWIPE_2" in gesture: mouse_controller.execute_shortcut("scroll_down", steps)
                        if "SWIPE_3" in gesture: mouse_controller.execute_shortcut("win_tab", steps)
                        if "SWIPE_4" in gesture: mouse_controller.execute_shortcut("settings", steps)
                        
                    elif gesture.endswith("DOWN"):
                        if "SWIPE_2" in gesture: mouse_controller.execute_shortcut("scroll_up", steps)
                        if "SWIPE_3" in gesture: mouse_controller.execute_shortcut("show_desktop", steps)
                        if "SWIPE_4" in gesture: mouse_controller.execute_shortcut("minimize_all", steps)

                    elif gesture.endswith("LEFT"):
                        if "SWIPE_2" in gesture: mouse_controller.execute_shortcut("scroll_right", steps)
                        if "SWIPE_3" in gesture: mouse_controller.execute_shortcut("alt_tab", steps)
                        if "SWIPE_4" in gesture: mouse_controller.execute_shortcut("next_desktop", steps)

                    elif gesture.endswith("RIGHT"):
                        if "SWIPE_2" in gesture: mouse_controller.execute_shortcut("scroll_left", steps)
                        if "SWIPE_3" in gesture: mouse_controller.execute_shortcut("alt_tab", steps)
                        if "SWIPE_4" in gesture: mouse_controller.execute_shortcut("prev_desktop", steps)
                        
            # FPS Calculation
            c_time = time.time()
            fps = 1 / (c_time - p_time) if (c_time - p_time) > 0 else 0
            p_time = c_time
            
            self.state_signal.emit(int(x_val), int(y_val), current_gesture, fps, all_hands)
        
        cap.release()

    def stop(self):
        self.running = False
        self.wait()

def main():
    app = QApplication(sys.argv)
    
    # Create UI
    window = AntigravityDashboard()
    window.show()
    
    # Create Worker
    worker = AirMouseWorker()
    worker.state_signal.connect(window.update_state)
    worker.start()
    
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
