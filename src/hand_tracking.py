import cv2
import mediapipe as mp
import time
import os

from mediapipe.tasks import python
from mediapipe.tasks.python import vision

class HandDetector:
    def __init__(self, mode=False, max_hands=1, detection_con=0.5, track_con=0.5):
        """
        Initializes the MediaPipe Hands module using the new TASKS API.
        """
        base_options = python.BaseOptions(model_asset_path='hand_landmarker.task')
        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            num_hands=max_hands,
            min_hand_detection_confidence=detection_con,
            min_hand_presence_confidence=detection_con,
            min_tracking_confidence=track_con,
            running_mode=vision.RunningMode.VIDEO)
        
        self.landmarker = vision.HandLandmarker.create_from_options(options)
        self.results = None
        self.timestamp_ms = 0

    def find_hands(self, img, draw=True):
        """
        Processes the image to find hands.
        Since we are using VIDEO mode, we need increasing timestamps.
        """
        # Convert to MP Image
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=img_rgb)
        
        # Calculate timestamp (must be monotonically increasing)
        self.timestamp_ms += 33 # approx 30fps interval
        
        # Detect
        self.results = self.landmarker.detect_for_video(mp_image, int(self.timestamp_ms))
        
        # Draw - optional visualization on the CV2 frame if requested
        if draw and self.results.hand_landmarks:
             for hand_landmarks in self.results.hand_landmarks:
                for landmark in hand_landmarks:
                    h, w, c = img.shape
                    cx, cy = int(landmark.x * w), int(landmark.y * h)
                    cv2.circle(img, (cx, cy), 5, (255, 0, 255), cv2.FILLED)
        
        return img

    def find_position(self, img):
        """
        Returns a list of dicts, one for each detected hand:
        [{'type': 'Right', 'landmarks': [[id, x, y], ...], 'bbox': [xmin, ymin, xmax, ymax]}, ...]
        """
        all_hands_info = []

        if self.results and self.results.hand_landmarks:
            for i, hand_landmarks in enumerate(self.results.hand_landmarks):
                lm_list = []
                x_list = []
                y_list = []
                
                h, w, c = img.shape
                
                # Get Handedness (Left/Right)
                # Note: MediaPipe assumes non-mirrored input.
                # Since we FLIP the image in main.py, MediaPipe sees 'Left' for 'Right' hand.
                # We swap them back here for correct labeling.
                handedness_label = "Unknown"
                if self.results.handedness and i < len(self.results.handedness):
                    raw_label = self.results.handedness[i][0].category_name
                    if raw_label == "Left":
                        handedness_label = "Right"
                    elif raw_label == "Right":
                        handedness_label = "Left"
                    else:
                        handedness_label = raw_label
                
                for id, lm in enumerate(hand_landmarks):
                    cx, cy = int(lm.x * w), int(lm.y * h)
                    lm_list.append([id, cx, cy])
                    x_list.append(cx)
                    y_list.append(cy)

                bbox = []
                if x_list:
                    xmin, xmax = min(x_list), max(x_list)
                    ymin, ymax = min(y_list), max(y_list)
                    bbox = [xmin, ymin, xmax, ymax]
                
                all_hands_info.append({
                    'type': handedness_label,
                    'landmarks': lm_list,
                    'bbox': bbox,
                    'raw_landmarks': hand_landmarks # Store raw for advanced usages if needed
                })
        
        return all_hands_info
