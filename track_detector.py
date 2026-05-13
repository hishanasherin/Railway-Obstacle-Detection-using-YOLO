"""
Railway Track Detection Module - Manual Mode
Allows manual definition of track region for faster, reliable detection
"""

import cv2
import numpy as np
from config import *


class TrackDetector:
    """Simple track detector with manual region definition option"""
    
    def __init__(self, debug_mode=False):
        self.previous_tracks = None
        self.debug_mode = debug_mode
        self.manual_mode = MANUAL_TRACK_MODE  # From config
        
        # Manual rail coordinates (will be set via calibration or from config)
        self.manual_left_rail = MANUAL_LEFT_RAIL
        self.manual_right_rail = MANUAL_RIGHT_RAIL
        
        # Curve mode support
        self.curve_mode = False
        self.left_curve_points = None  # List of normalized (x, y) tuples
        self.right_curve_points = None
    
    def set_manual_rails(self, left_rail, right_rail):
        """
        Set manual rail coordinates (from calibration)
        
        Args:
            left_rail: [x1, y1, x2, y2] normalized coordinates
            right_rail: [x1, y1, x2, y2] normalized coordinates
        """
        self.manual_left_rail = left_rail
        self.manual_right_rail = right_rail
        self.manual_mode = True
        self.curve_mode = False
        self.left_curve_points = None
        self.right_curve_points = None
        
    def set_manual_curves(self, left_points, right_points):
        """
        Set manual curve control points
        
        Args:
            left_points: List of [x, y] normalized coords
            right_points: List of [x, y] normalized coords
        """
        self.left_curve_points = left_points
        self.right_curve_points = right_points
        self.manual_mode = True
        self.curve_mode = True
        
    def detect_tracks(self, frame):
        """
        Detect tracks - uses manual mode if enabled, otherwise attempts auto-detection
        
        Args:
            frame: Input image/frame (BGR format)
            
        Returns:
            tuple: (annotated_frame, track_lines, track_region_mask)
        """
        if frame is None:
            return None, None, None
        
        # Automatic detection was removed - ONLY manual mode supported
        return self._manual_track_detection(frame)
    
    def _manual_track_detection(self, frame):
        """
        Use manually defined track coordinates from config
        Supports both straight lines and Bézier curves!
        
        Args:
            frame: Input frame
            
        Returns:
            tuple: (annotated_frame, track_lines, track_mask)
        """
        height, width = frame.shape[:2]
        annotated_frame = frame.copy()
        
        # Check if we should use curve mode
        if self.curve_mode and self.left_curve_points and self.right_curve_points:
            return self._curve_track_detection(frame)
        
        # Standard straight line mode
        left_rail_norm = self.manual_left_rail
        right_rail_norm = self.manual_right_rail
        
        # Convert to pixel coordinates
        left_rail = [
            int(left_rail_norm[0] * width),
            int(left_rail_norm[1] * height),
            int(left_rail_norm[2] * width),
            int(left_rail_norm[3] * height)
        ]
        
        right_rail = [
            int(right_rail_norm[0] * width),
            int(right_rail_norm[1] * height),
            int(right_rail_norm[2] * width),
            int(right_rail_norm[3] * height)
        ]
        
        # Draw rails
        cv2.line(annotated_frame, (left_rail[0], left_rail[1]), 
                (left_rail[2], left_rail[3]), TRACK_COLOR, 4)
        cv2.line(annotated_frame, (right_rail[0], right_rail[1]), 
                (right_rail[2], right_rail[3]), TRACK_COLOR, 4)
        
        # Create track mask (polygon between rails)
        track_mask = np.zeros((height, width), dtype=np.uint8)
        points = np.array([
            [left_rail[0], left_rail[1]],
            [left_rail[2], left_rail[3]],
            [right_rail[2], right_rail[3]],
            [right_rail[0], right_rail[1]]
        ], dtype=np.int32)
        cv2.fillPoly(track_mask, [points], 255)
        
        # Draw semi-transparent overlay
        overlay = annotated_frame.copy()
        overlay[track_mask > 0] = (0, 255, 0)
        cv2.addWeighted(overlay, 0.25, annotated_frame, 0.75, 0, annotated_frame)
        
        track_lines = [left_rail, right_rail]
        
        return annotated_frame, track_lines, track_mask
    
    def _bezier_curve_points(self, control_points, width, height, num_points=50):
        """Generate pixel points along a Bézier curve"""
        n = len(control_points) - 1
        if n < 1:
            return []
        
        curve = []
        for t in np.linspace(0, 1, num_points):
            point = np.zeros(2)
            for i, cp in enumerate(control_points):
                # Bernstein polynomial using our _comb helper
                binomial = self._comb(n, i)
                point += binomial * (1 - t) ** (n - i) * t ** i * np.array([cp[0] * width, cp[1] * height])
            curve.append((int(point[0]), int(point[1])))
        return curve
    
    def _comb(self, n, k):
        """Combination function for older numpy versions"""
        from math import factorial
        return factorial(n) // (factorial(k) * factorial(n - k))
    
    def _curve_track_detection(self, frame):
        """
        Track detection using Bézier curves
        
        Args:
            frame: Input frame
            
        Returns:
            tuple: (annotated_frame, track_lines, track_mask)
        """
        height, width = frame.shape[:2]
        annotated_frame = frame.copy()
        
        # Generate curve points
        left_curve = self._bezier_curve_points(self.left_curve_points, width, height)
        right_curve = self._bezier_curve_points(self.right_curve_points, width, height)
        
        # Draw curves
        if len(left_curve) > 1:
            for i in range(len(left_curve) - 1):
                cv2.line(annotated_frame, left_curve[i], left_curve[i + 1], TRACK_COLOR, 4)
        
        if len(right_curve) > 1:
            for i in range(len(right_curve) - 1):
                cv2.line(annotated_frame, right_curve[i], right_curve[i + 1], TRACK_COLOR, 4)
        
        # Create track mask (polygon between curves)
        track_mask = np.zeros((height, width), dtype=np.uint8)
        
        # Build polygon from left curve (forward) + right curve (reversed)
        polygon_points = left_curve + list(reversed(right_curve))
        if len(polygon_points) >= 3:
            pts = np.array(polygon_points, dtype=np.int32)
            cv2.fillPoly(track_mask, [pts], 255)
        
        # Draw semi-transparent overlay
        overlay = annotated_frame.copy()
        overlay[track_mask > 0] = (0, 255, 0)
        cv2.addWeighted(overlay, 0.25, annotated_frame, 0.75, 0, annotated_frame)
        
        # Return line representation (first and last points) for compatibility
        track_lines = [
            [left_curve[0][0], left_curve[0][1], left_curve[-1][0], left_curve[-1][1]] if left_curve else [],
            [right_curve[0][0], right_curve[0][1], right_curve[-1][0], right_curve[-1][1]] if right_curve else []
        ]
        
        return annotated_frame, track_lines, track_mask
    
    def _auto_track_detection(self, frame):
        """
        Automatic track detection (slower, less reliable)
        """
        # Simplified auto detection
        height, width = frame.shape[:2]
        
        # Just create a default region in bottom center if nothing else
        track_mask = np.zeros((height, width), dtype=np.uint8)
        
        # Default to bottom 30% of frame, center 50%
        y_start = int(height * 0.7)
        x_start = int(width * 0.25)
        x_end = int(width * 0.75)
        
        track_mask[y_start:height, x_start:x_end] = 255
        
        annotated_frame = frame.copy()
        track_lines = []
        
        return annotated_frame, track_lines, track_mask
    
    def is_point_on_track(self, x, y, track_mask):
        """Check if point is on track"""
        if track_mask is None:
            return False
            
        height, width = track_mask.shape
        if 0 <= x < width and 0 <= y < height:
            return track_mask[int(y), int(x)] > 0
        return False


if __name__ == "__main__":
    print("Manual Track Detector - Define track region in config.py")
