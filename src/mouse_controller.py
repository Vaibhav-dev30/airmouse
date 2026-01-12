import pyautogui
import numpy as np
import time
import math

class MouseController:
    def __init__(self, smoothing=0.2, dead_zone=2.0):
        self.screen_w, self.screen_h = pyautogui.size()
        
        # EMA Smoothing factor (Alpha). 
        # Lower = Smoother but more latency. Higher = Faster but jittery.
        # Range 0.1 to 0.3 is usually sweet spot for air mouse.
        self.smoothing = smoothing 
        
        self.ploc_x, self.ploc_y = 0, 0 # Previous Raw Location
        self.cloc_x, self.cloc_y = 0, 0 # Current Smoothed Location
        
        # Dead Zone functionality to remove tremors
        self.dead_zone = dead_zone 
        
        # Velocity Clamping logic (Max pixels per frame)
        self.max_velocity = 80 
        
        # Frame reduction (to reach edges easier)
        self.frame_r = 100 
        
        # Action debouncing
        self.last_click_time = 0
        self.click_delay = 0.4
        
        # Initialize cursor to center
        self.cloc_x, self.cloc_y = self.screen_w / 2, self.screen_h / 2

    def move(self, x_in_frame, y_in_frame, frame_w, frame_h):
        """
        Maps frame coordinates to screen coordinates with advanced smoothing.
        Using Exponential Moving Average (EMA).
        """
        # 1. Coordinate Mapping with Margin
        x1 = np.interp(x_in_frame, (self.frame_r, frame_w - self.frame_r), (0, self.screen_w))
        y1 = np.interp(y_in_frame, (self.frame_r, frame_h - self.frame_r), (0, self.screen_h))

        # 2. Dead Zone Check
        # Calculate distance from last RAW target to new RAW target ? 
        # Or from last Smoothed to New Target? 
        # Usually from last Smoothed to New Target determines if we should move.
        dx_raw = x1 - self.cloc_x
        dy_raw = y1 - self.cloc_y
        dist_raw = math.hypot(dx_raw, dy_raw)
        
        if dist_raw < self.dead_zone:
            # Too small movement, probably tremor. Ignore.
            return self.screen_w - self.cloc_x, self.cloc_y

        # 3. EMA Smoothing
        # New = Alpha * Target + (1 - Alpha) * Old
        target_x = self.cloc_x + (x1 - self.cloc_x) * self.smoothing
        target_y = self.cloc_y + (y1 - self.cloc_y) * self.smoothing
        
        # 4. Velocity Clamping
        # Limit the per-frame jump
        dx = target_x - self.cloc_x
        dy = target_y - self.cloc_y
        
        # Clamp X
        if abs(dx) > self.max_velocity:
            dx = self.max_velocity * (1 if dx > 0 else -1)
            target_x = self.cloc_x + dx
            
        # Clamp Y
        if abs(dy) > self.max_velocity:
            dy = self.max_velocity * (1 if dy > 0 else -1)
            target_y = self.cloc_y + dy

        self.cloc_x = target_x
        self.cloc_y = target_y

        # 5. Move Mouse
        # Image is already flipped in main.py, so we don't need to flip X here.
        final_x = self.cloc_x
        final_y = self.cloc_y
        
        # Improve Boundary Safety
        final_x = np.clip(final_x, 0, self.screen_w)
        final_y = np.clip(final_y, 0, self.screen_h)

        try:
            pyautogui.moveTo(final_x, final_y, _pause=False)
        except pyautogui.FailSafeException:
            pass

        return final_x, final_y

    def click(self, button='left'):
        # Debounce
        if time.time() - self.last_click_time > self.click_delay:
            pyautogui.click(button=button, _pause=False)
            self.last_click_time = time.time()
            return True
        return False
    
    def scroll(self, dy):
        """
        dy: Vertical scroll amount. Positive = Up, Negative = Down
        """
        # Add sensitivity multiplier
        scroll_amount = int(dy * 2) 
        if abs(scroll_amount) > 0:
            pyautogui.scroll(scroll_amount, _pause=False)

    def execute_shortcut(self, command, steps=1):
        """
        Executes Windows shortcuts based on command string.
        steps: Number of repetitions (e.g. for Tab switching)
        """
        try:
            if command == "win_tab":
                pyautogui.hotkey('win', 'tab')
            elif command == "alt_tab":
                self.smart_tab_switch(steps)
            elif command == "show_desktop":
                pyautogui.hotkey('win', 'd')
            elif command == "minimize_all":
                pyautogui.hotkey('win', 'm')
            elif command == "settings":
                pyautogui.hotkey('win', 'i')
            elif command == "next_desktop":
                pyautogui.hotkey('ctrl', 'win', 'right')
            elif command == "prev_desktop":
                pyautogui.hotkey('ctrl', 'win', 'left')
            elif command == "scroll_up":
                pyautogui.scroll(300 * steps)
            elif command == "scroll_down":
                pyautogui.scroll(-300 * steps)
            elif command == "scroll_left":
                pyautogui.hscroll(-300)
            elif command == "scroll_right":
                pyautogui.hscroll(300)
        except Exception as e:
            print(f"Shortcut execution failed: {e}")

    def smart_tab_switch(self, steps):
        # Hold Alt, press Tab N times, then Release
        pyautogui.keyDown('alt')
        for _ in range(steps):
             pyautogui.press('tab')
             time.sleep(0.1) # Short delay between tabs to visual confirm
        pyautogui.keyUp('alt')
