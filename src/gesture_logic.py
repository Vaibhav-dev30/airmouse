import math
import numpy as np
import time
from collections import deque

class SwipeDetector:
    def __init__(self):
        self.history = []
        self.max_history = 10
        self.swipe_threshold = 40 # Pixel distance
        self.cooldown = 0.8 # Seconds
        self.last_swipe_time = 0
        self.state = "IDLE" 

    def update(self, center_x, center_y, num_fingers):
        """
        Tracks movement and detects swipes.
        Returns: None or Gesture String (e.g., "SWIPE_2_UP")
        """
        curr_time = time.time()
        
        # Reset if cooldown
        if curr_time - self.last_swipe_time < self.cooldown:
            self.history.clear()
            return None, 0

        self.history.append((center_x, center_y, curr_time))
        if len(self.history) > self.max_history:
            self.history.pop(0)

        if len(self.history) < 3:
            return None, 0

        start_x, start_y, start_t = self.history[0]
        end_x, end_y, end_t = self.history[-1]
        
        dx = end_x - start_x
        dy = end_y - start_y
        dt = end_t - start_t
        
        if dt > 0.8: # Swipe too slow
            self.history.clear()
            return None, 0

        magnitude = math.hypot(dx, dy)
        
        if magnitude > self.swipe_threshold:
            # Determine Direction
            if abs(dx) > abs(dy):
                direction = "RIGHT" if dx > 0 else "LEFT"
            else:
                direction = "DOWN" if dy > 0 else "UP"
            
            # Calculate intensity for 3-finger swipes (Tabs)
            steps = 1
            if magnitude > 150: steps = 2
            elif magnitude > 300: steps = 3
            
            gesture_name = f"SWIPE_{num_fingers}_{direction}"
            self.last_swipe_time = curr_time
            self.history.clear()
            return gesture_name, steps
            
        return None, 0

class GestureProcessor:
    def __init__(self):
        self.tip_ids = [4, 8, 12, 16, 20] 
        self.pinch_threshold = 30  
        self.swipe_detector = SwipeDetector()
        
        # Stability Buffers
        # Store last 5 frames of finger states
        self.history_size = 5
        self.fingers_history = deque(maxlen=self.history_size)

    def calculate_distance(self, p1, p2):
        x1, y1 = p1[1], p1[2]
        x2, y2 = p2[1], p2[2]
        length = math.hypot(x2 - x1, y2 - y1)
        return length, [x1, y1, x2, y2]

    def is_finger_up(self, lm_list, finger_id):
        # Tip < PIP
        return lm_list[finger_id][2] < lm_list[finger_id - 2][2]

    def get_stable_fingers(self, lm_list):
        # Current Frame Fingers
        current_fingers = []
        for id in [8, 12, 16, 20]:
            current_fingers.append(self.is_finger_up(lm_list, id))
        
        self.fingers_history.append(current_fingers)
        
        if len(self.fingers_history) < self.history_size:
            return current_fingers # Not enough history yet
            
        # Check stability: A finger is UP only if it was UP in ALL history frames
        # This is strict stability.
        stable_fingers = []
        for i in range(4): # 4 fingers
            # Check if index i is True in all history frames
            is_stable = all(frame[i] for frame in self.fingers_history)
            stable_fingers.append(is_stable)
            
        return stable_fingers

    def get_palm_center(self, lm_list):
        x = (lm_list[0][1] + lm_list[5][1] + lm_list[17][1]) // 3
        y = (lm_list[0][2] + lm_list[5][2] + lm_list[17][2]) // 3
        return x, y

    def detect_gesture(self, lm_list):
        if not lm_list:
            return "IDLE", {}

        # 1. Get Stable Finger States
        # [Index, Middle, Ring, Pinky]
        fingers = self.get_stable_fingers(lm_list)
        up_count = fingers.count(True)
        
        # 2. System States Logic Removed (Fist/Palm)
        # Proceed directly to cursor/gesture logic
        
        # 3. Pointer Mode (1 Finger)
        if up_count == 1 and fingers[0]: # Index Only
             # LEFT CLICK: Thumb + Index Pinch
             dist_l, info_l = self.calculate_distance(lm_list[4], lm_list[8])
             if dist_l < self.pinch_threshold:
                 return "LEFT_CLICK", {"center": [(info_l[0]+info_l[2])//2, (info_l[1]+info_l[3])//2]}
             
             return "MOVE", {"index_tip": lm_list[8]}

        # 4. Right Click (New Logic): Thumb + Middle Pinch
        # Safe bet: If 1 or 2 fingers are UP, check this pinch.
        dist_thumb_mid, info_tm = self.calculate_distance(lm_list[4], lm_list[12])
        if dist_thumb_mid < self.pinch_threshold:
             return "RIGHT_CLICK", {"center": [(info_tm[0]+info_tm[2])//2, (info_tm[1]+info_tm[2])//2]}

        # 5. Swipe / Multi-Touch
        if up_count >= 2:
            cx, cy = self.get_palm_center(lm_list)
            # Pass up_count (stable count)
            swipe, steps = self.swipe_detector.update(cx, cy, up_count)
            if swipe:
                return swipe, {"steps": steps}

        return "IDLE", {}
