import sys
import math
import random
from PyQt5.QtWidgets import QMainWindow, QWidget, QApplication
from PyQt5.QtCore import QTimer, Qt, QPointF, QRectF
from PyQt5.QtGui import QPainter, QColor, QPen, QBrush, QRadialGradient, QLinearGradient, QFont, QPainterPath

class Particle:
    def __init__(self, x, y, color=None):
        self.pos = QPointF(x, y)
        self.vel = QPointF(random.uniform(-2, 2), random.uniform(-2, 2))
        self.radius = random.uniform(2, 6)
        self.color = color if color else QColor(0, 255, 255, 150) # Cyan default
        self.life = 255
        self.decay = random.uniform(5, 10)

    def update(self):
        self.pos += self.vel
        self.life -= self.decay
        
    def draw(self, painter):
        if self.life > 0:
            c = QColor(self.color)
            c.setAlpha(int(max(0, self.life)))
            painter.setBrush(c)
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(self.pos, self.radius, self.radius)

class AntigravityDashboard(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ANTIGRAVITY CONTROL")
        self.setGeometry(100, 100, 1200, 800)
        self.setStyleSheet("background-color: #050510;") # Deep dark blue/black
        
        # State
        self.cursor_pos = QPointF(600, 400)
        self.gesture_state = "IDLE"
        self.fps = 0
        self.hands_data = [] # List of dicts
        
        self.particles = []
        # Visual smoothing for hand viz
        self.hand_viz_offset = QPointF(50, 200) # Offset to draw hands nicely
        self.viz_scale = 0.6 # Scale down hands for UI visualization
        
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_physics)
        self.timer.start(16) # ~60 FPS

    def update_state(self, x, y, gesture, fps, hands_data=[]):
        # x, y are screen coordinates. Map to Window coordinates?
        # Ideally we want to show where the cursor is relative to something?
        # Or just show a cool visual representation.
        
        # For visualization, let's map screen pos to window pos relative to size
        # Assuming screen is 1920x1080 (or whatever), we scale to window size.
        # But simply using local mouse pos is easier if available.
        # However, we get x,y passed from worker.
        
        # Simple mapping for visualization cursor
        self.cursor_pos = QPointF(x / 2.5, y / 2.5) + QPointF(400, 300) # Just a visual proxy
        
        self.gesture_state = gesture
        self.fps = fps
        self.hands_data = hands_data
        
        # Spawn particles on Gesture
        if gesture == "MOVE":
            self.particles.append(Particle(self.cursor_pos.x(), self.cursor_pos.y(), QColor(0, 255, 255)))
        elif gesture == "LEFT_CLICK" or gesture == "RIGHT_CLICK":
            for _ in range(10):
                self.particles.append(Particle(self.cursor_pos.x(), self.cursor_pos.y(), QColor(255, 0, 255)))
        elif gesture == "SCROLL_ACTIVE" or gesture.startswith("SWIPE"):
             # Orange burst for swipe/scroll
             for _ in range(5):
                 self.particles.append(Particle(self.cursor_pos.x(), self.cursor_pos.y(), QColor(255, 165, 0)))

    def update_physics(self):
        # Update Particles
        for p in self.particles:
            p.update() 
        self.particles = [p for p in self.particles if p.life > 0]
        self.update() # Trigger repaint

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        w = self.width()
        h = self.height()
        
        # 1. Background Gradient
        bg_grad = QLinearGradient(0, 0, 0, h)
        bg_grad.setColorAt(0, QColor(10, 10, 20))
        bg_grad.setColorAt(1, QColor(5, 5, 10))
        painter.fillRect(0, 0, w, h, bg_grad)
        
        self.draw_grid(painter)
        
        # 2. Main HUD Circle
        self.draw_hud_circle(painter, w//2, h//2)

        # 3. Draw Hands Visualization
        self.draw_hands(painter)

        # 4. Draw Particles
        for p in self.particles:
            p.draw(painter)
            
        # 5. Status Text
        self.draw_status(painter)

    def draw_grid(self, painter):
        w = self.width()
        h = self.height()
        painter.setPen(QPen(QColor(255, 255, 255, 10), 1))
        step = 40
        for x in range(0, w, step):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, step):
            painter.drawLine(0, y, w, y)

    def draw_hud_circle(self, painter, cx, cy):
        # Outer Ring
        painter.setPen(QPen(QColor(0, 255, 255, 50), 2))
        painter.setBrush(Qt.NoBrush)
        painter.drawEllipse(QPointF(cx, cy), 150, 150)
        
        # Rotating arc could be cool, but keep simple for now
        painter.setPen(QPen(QColor(255, 0, 255, 100), 4))
        painter.drawArc(cx - 160, cy - 160, 320, 320, 30 * 16, 120 * 16)
        
        # Center Glow
        grad = QRadialGradient(cx, cy, 100)
        grad.setColorAt(0, QColor(0, 255, 255, 20))
        grad.setColorAt(1, QColor(0, 0, 0, 0))
        painter.setBrush(grad)
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(QPointF(cx, cy), 100, 100)
        
        # Cursor Visual
        painter.setBrush(QColor(255, 255, 255))
        painter.drawEllipse(self.cursor_pos, 8, 8)

    def draw_hands(self, painter):
        # We visualize hands in corners or overlay
        # Let's draw them relative to window center, scaled
        
        center_x, center_y = self.width() // 2, self.height() // 2
        
        for hand in self.hands_data:
            htype = hand['type']
            lms = hand['landmarks']
            
            # Color based on hand
            color = QColor(0, 255, 255) if htype == "Right" else QColor(255, 165, 0) # Cyan for Right, Orange for Left
            
            # Draw Connections
            painter.setPen(QPen(color, 2))
            painter.setBrush(QColor(color.red(), color.green(), color.blue(), 100))
            
            connections = [
                (0,1), (1,2), (2,3), (3,4), # Thumb
                (0,5), (5,6), (6,7), (7,8), # Index
                (5,9), (9,10), (10,11), (11,12), # Middle
                (9,13), (13,14), (14,15), (15,16), # Ring
                (13,17), (17,18), (18,19), (19,20), # Pinky
                (0,17) # Wrist to Pinky Base
            ]
            
            # Map landmarks (0-1 range approx if passed as detected, but find_position returns pixel coords of video frame (640x480))
            # We need to remap 640x480 to our UI area
            
            scale = 0.5
            offset_x = 50 if htype == "Left" else self.width() - 350
            offset_y = self.height() - 300
            
            transformed_points = {}
            
            for lm in lms:
                id, lx, ly = lm
                # Remap: input is ~ 0-640, 0-480
                tx = offset_x + lx * scale
                ty = offset_y + ly * scale
                transformed_points[id] = QPointF(tx, ty)
            
            # Draw Lines
            for s, e in connections:
                if s in transformed_points and e in transformed_points:
                    painter.drawLine(transformed_points[s], transformed_points[e])
            
            # Draw Joints
            painter.setPen(Qt.NoPen)
            for id, p in transformed_points.items():
                painter.drawEllipse(p, 4, 4)
                
            # Label
            painter.setPen(QColor(255, 255, 255))
            painter.drawText(int(transformed_points[0].x()), int(transformed_points[0].y()) + 30, htype)

    def draw_status(self, painter):
        painter.setFont(QFont("Segoe UI", 16, QFont.Bold))
        painter.setPen(QColor(255, 255, 255))
        
        painter.drawText(40, 50, f"SYSTEM STATUS: ONLINE")
        painter.drawText(40, 80, f"FPS: {int(self.fps)}")
        
        # Gesture Big Text
        painter.setFont(QFont("Arial", 24, QFont.Bold))
        
        color = QColor(0, 255, 255)
        if "CLICK" in self.gesture_state: color = QColor(255, 0, 255)
        if "SCROLL" in self.gesture_state: color = QColor(255, 165, 0)
        
        painter.setPen(color)
        painter.drawText(self.width() - 300, 80, f"{self.gesture_state}")
