"""
Obstacle Detection Module
Uses YOLOv8 to detect obstacles (person, vehicles, animals) on railway tracks
"""

import cv2
import numpy as np
from ultralytics import YOLO
from config import *


class ObstacleDetector:
    """Detects obstacles using YOLOv8 object detection model"""
    
    def __init__(self):
        """Initialize the YOLOv8 model"""
        print(f"Loading YOLOv8 model: {YOLO_MODEL}")
        try:
            self.model = YOLO(YOLO_MODEL)
            print("Model loaded successfully!")
        except Exception as e:
            print(f"Error loading model: {e}")
            print("The model will be downloaded automatically on first run.")
            self.model = None
            
    def detect_obstacles(self, frame, track_mask=None):
        """
        Detect obstacles in the given frame
        
        Args:
            frame: Input image/frame (BGR format)
            track_mask: Binary mask of track region (optional)
            
        Returns:
            tuple: (annotated_frame, detected_obstacles)
                   detected_obstacles is a list of dicts with keys:
                   'class', 'confidence', 'bbox', 'on_track'
        """
        if self.model is None or frame is None:
            return frame, []
        
        # Run YOLOv8 inference
        results = self.model(frame, conf=CONFIDENCE_THRESHOLD, verbose=False)
        
        detected_obstacles = []
        annotated_frame = frame.copy()
        
        # Process detections
        for result in results:
            boxes = result.boxes
            
            for box in boxes:
                # Get box coordinates
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
                
                # Get class and confidence
                cls = int(box.cls[0])
                conf = float(box.conf[0])
                
                # Check if this is a target class (obstacle we care about)
                if cls in TARGET_CLASSES:
                    class_name = TARGET_CLASSES[cls]
                    
                    # Calculate center point of bounding box (for storage)
                    center_x = (x1 + x2) // 2
                    center_y = (y1 + y2) // 2
                    
                    # Check if obstacle is on the track using multiple points
                    on_track = self._is_on_track(x1, y1, x2, y2, track_mask)
                    
                    # Store detection info
                    obstacle_info = {
                        'class': class_name,
                        'confidence': conf,
                        'bbox': (x1, y1, x2, y2),
                        'center': (center_x, center_y),
                        'on_track': on_track
                    }
                    detected_obstacles.append(obstacle_info)
                    
                    # Draw bounding box
                    if on_track:
                        color = OBSTACLE_COLOR  # Red for obstacles on track
                        thickness = 3
                    else:
                        color = WARNING_COLOR  # Orange for obstacles near track
                        thickness = 2
                    
                    cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), color, thickness)
                    
                    # Draw label
                    label = f"{class_name}: {conf:.2f}"
                    if on_track:
                        label += " [ON TRACK!]"
                    
                    # Calculate label size and position
                    (label_width, label_height), baseline = cv2.getTextSize(
                        label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2
                    )
                    
                    # Draw label background
                    label_y = y1 - 10 if y1 - 10 > label_height else y1 + label_height + 10
                    cv2.rectangle(
                        annotated_frame,
                        (x1, label_y - label_height - baseline),
                        (x1 + label_width, label_y + baseline),
                        color,
                        -1
                    )
                    
                    # Draw label text
                    cv2.putText(
                        annotated_frame,
                        label,
                        (x1, label_y),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.6,
                        (255, 255, 255),
                        2
                    )
        
        return annotated_frame, detected_obstacles
    
    def _is_on_track(self, x1, y1, x2, y2, track_mask):
        """
        Check if a bounding box overlaps with the railway track
        
        Args:
            x1, y1, x2, y2: Bounding box coordinates
            track_mask: Binary mask of track region
            
        Returns:
            bool: True if any part of the box is on track
        """
        if track_mask is None:
            return False
            
        height, width = track_mask.shape
        
        # Check multiple points of the bounding box
        points_to_check = [
            ((x1 + x2) // 2, (y1 + y2) // 2),  # Center
            ((x1 + x2) // 2, y2),              # Bottom-center
            (x1, y2),                          # Bottom-left
            (x2, y2),                          # Bottom-right
            ((x1 + x2) // 2, y1),              # Top-center
        ]
        
        # If ANY of these points is on the track, consider object as "on track"
        for x, y in points_to_check:
            if 0 <= x < width and 0 <= y < height:
                if track_mask[y, x] > 0:
                    return True
        
        return False
    
    def get_obstacle_count(self, obstacles, on_track_only=False):
        """
        Get count of detected obstacles
        
        Args:
            obstacles: List of detected obstacles
            on_track_only: If True, count only obstacles on track
            
        Returns:
            int: Number of obstacles
        """
        if on_track_only:
            return sum(1 for obs in obstacles if obs['on_track'])
        return len(obstacles)
    
    def get_obstacles_by_class(self, obstacles):
        """
        Group obstacles by class
        
        Args:
            obstacles: List of detected obstacles
            
        Returns:
            dict: Dictionary with class names as keys and counts as values
        """
        class_counts = {}
        for obs in obstacles:
            class_name = obs['class']
            class_counts[class_name] = class_counts.get(class_name, 0) + 1
        return class_counts


if __name__ == "__main__":
    # Test the obstacle detector
    print("Obstacle Detector Test Mode")
    print("This module is designed to be imported by the main application.")
    print("For testing, please use the main.py application.")
