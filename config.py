"""
Configuration file for Railway Track Monitoring System

NOTE: Adjust these parameters based on your video/camera setup for best results
"""

# Detection Parameters
CONFIDENCE_THRESHOLD = 0.45  # Minimum confidence for object detection
TRACK_DETECTION_THRESHOLD = 20  # Threshold for Hough line detection (lower for more candidates)
IOU_THRESHOLD = 0.45  # Intersection over Union threshold for NMS

# YOLO Model Configuration
YOLO_MODEL = "yolov8n.pt"  # YOLOv8 nano model (fastest)
# Alternative models: yolov8s.pt (small), yolov8m.pt (medium), yolov8l.pt (large)

# Target Classes for Obstacle Detection
# COCO dataset class IDs
TARGET_CLASSES = {
    0: "person",
    1: "bicycle",
    2: "car",
    3: "motorcycle", 
    5: "bus",
    7: "truck",
    14: "bird",
    15: "cat",
    16: "dog",
    17: "horse",
    18: "sheep",
    19: "cow",
    20: "elephant",
    21: "bear",
    22: "zebra",
    23: "giraffe"
}

# Alert Settings
ENABLE_AUDIO_ALERT = True
ENABLE_VISUAL_ALERT = True
ENABLE_LOGGING = True
LOG_FILE = "railway_monitoring.log"

# Video Processing
FRAME_SKIP = 5  # Process every Nth frame
JPEG_QUALITY = 60  # JPEG quality for MJPEG stream (0-100)
RESIZE_WIDTH = 640  # Resize frame width for processing (lower for more fps)
RESIZE_HEIGHT = 360  # Resize frame height for processing

# Camera Settings
DEFAULT_CAMERA_INDEX = 0  # Default webcam

# UI Colors (RGB)
TRACK_COLOR = (0, 255, 0)  # Green for detected tracks
OBSTACLE_COLOR = (0, 0, 255)  # Red for obstacles
WARNING_COLOR = (0, 165, 255)  # Orange for warnings
BG_COLOR = "#1a1a1a"  # Dark background
TEXT_COLOR = "#ffffff"  # White text
ACCENT_COLOR = "#00ff88"  # Accent green

# ROI (Region of Interest) Settings
# Focus on BOTTOM portion where actual railway tracks are (not roads)
ROI_TOP_RATIO = 0.55  # Start from 55% down the frame (bottom half)
ROI_BOTTOM_RATIO = 1.0  # Bottom edge

# Track Detection Parameters (Bottom-Focused)
HOUGH_RHO = 1  # Distance resolution
HOUGH_THETA = 1  # Angle resolution  
HOUGH_THRESHOLD = 25  # Votes needed
MIN_LINE_LENGTH = 70  # Minimum line length
MAX_LINE_GAP = 80  # Gap tolerance

# Track Validation (Strict for actual railway tracks)
MAX_ANGLE_DIFFERENCE = 20  # Max angle difference for parallel rails
MIN_TRACK_GAUGE_PX = 40  # Minimum track gauge in pixels (not roads!)
MAX_TRACK_GAUGE_PX = 250  # Maximum track gauge in pixels

# Edge Detection Parameters
CANNY_THRESHOLD_LOW = 30  # Lower Canny threshold
CANNY_THRESHOLD_HIGH = 150  # Higher Canny threshold

# Debug Mode
DEBUG_MODE = False  # Set to True to see edge detection and intermediate steps

# ===== MANUAL TRACK MODE (RECOMMENDED) =====
# Set to True to manually define track region instead of auto-detection
# Much faster and more reliable!
MANUAL_TRACK_MODE = True

# Manual Track Coordinates (normalized 0.0 to 1.0)
# Format: [x1, y1, x2, y2] where:
#   (x1,y1) = start point of rail (top or left)
#   (x2,y2) = end point of rail (bottom or right)
#   Values are ratios: 0.0 = left/top edge, 1.0 = right/bottom edge

# LEFT RAIL - adjust these coordinates for your video
MANUAL_LEFT_RAIL = [
    0.05,  # x1: 5% from left edge
    0.70,  # y1: 70% down from top  
    0.35,  # x2: 35% from left edge
    0.95   # y2: 95% down from top
]

# RIGHT RAIL - adjust these coordinates for your video  
MANUAL_RIGHT_RAIL = [
    0.65,  # x1: 65% from left edge
    0.70,  # y1: 70% down from top
    0.95,  # x2: 95% from left edge  
    0.95   # y2: 95% down from top
]

# INSTRUCTIONS TO ADJUST:
# 1. Run: python main.py
# 2. Pause the video and look at where tracks are
# 3. Adjust the coordinates above:
#    - Left rail: starts at bottom-left, ends at bottom-center
#    - Right rail: starts at bottom-center, ends at bottom-right
# 4. Values are 0.0-1.0 (percentage of frame width/height)

# ===== SIREN ALERT SETTINGS =====
ENABLE_SIREN_ALERT = True
SIREN_SOUND_FILE = "alarm.mp3"
SIREN_DURATION = 2  # Seconds
SIREN_COOLDOWN = 5  # Seconds between siren sounds

# ===== INCIDENT LOGGING =====
INCIDENT_LOG_FILE = "incidents.log"

# ===== CONTROL ROOM MODE =====
CONTROL_ROOM_MODE = True  # Set to True to use 4-panel CCTV layout
DUMMY_CAMERA_COUNT = 3  # Number of dummy camera feeds
