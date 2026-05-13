"""
Video Processing Pipeline
Integrates track detection, obstacle detection, and alert system
"""

import cv2
import numpy as np
from track_detector import TrackDetector
from obstacle_detector import ObstacleDetector
from alert_system import AlertSystem
from config import *


class VideoProcessor:
    """Main video processing pipeline"""
    
    def __init__(self):
        """Initialize all detection components"""
        print("Initializing Railway Track Monitoring System...")
        
        self.track_detector = TrackDetector()
        self.obstacle_detector = ObstacleDetector()
        self.alert_system = AlertSystem()
        
        self.frame_count = 0
        self.processing_active = False
        
        # Cache for persistent overlays
        self.last_track_lines = None
        self.last_track_mask = None
        self.last_obstacles = []
        self.last_stats = None
        
        print("System initialized successfully!")
    
    def process_frame(self, frame, skip_inference=False):
        """
        Process a single frame through the detection pipeline
        
        Args:
            frame: Input frame (BGR format)
            skip_inference: If True, use cached results for overlay only
            
        Returns:
            tuple: (processed_frame, detection_stats)
        """
        if frame is None:
            return None, None
        
        self.frame_count += 1
        
        # Frame is already resized in the background thread for performance
        frame_resized = frame
        
        if not skip_inference:
            # Step 1: Detect railway tracks
            track_frame, track_lines, track_mask = self.track_detector.detect_tracks(frame_resized)
            
            # Step 2: Detect obstacles
            obstacle_frame, obstacles = self.obstacle_detector.detect_obstacles(track_frame, track_mask)
            
            # Step 3: Process alerts
            final_frame = self.alert_system.process_alerts(obstacle_frame, obstacles)
            
            # Compile detection statistics
            stats = {
                'frame_number': self.frame_count,
                'tracks_detected': len(track_lines) if track_lines else 0,
                'total_obstacles': len(obstacles),
                'obstacles_on_track': sum(1 for obs in obstacles if obs['on_track']),
                'obstacle_types': self.obstacle_detector.get_obstacles_by_class(obstacles),
                'alert_active': self.alert_system.alert_active,
                'raw_obstacles': obstacles
            }
            
            # Update cache
            self.last_track_lines = track_lines
            self.last_track_mask = track_mask
            self.last_obstacles = obstacles
            self.last_stats = stats
        else:
            # Use cached results for drawing overlays (No heavy inference)
            # Re-draw tracks if we have the mask
            if self.last_track_mask is not None:
                # Re-apply track overlay (semi-transparent green)
                # This mimics the drawing inside TrackDetector
                overlay = frame_resized.copy()
                overlay[self.last_track_mask > 0] = (0, 255, 0) # Use green for track
                annotated_frame = cv2.addWeighted(overlay, 0.25, frame_resized, 0.75, 0)
                
                # Re-draw track lines
                if self.last_track_lines:
                    for line in self.last_track_lines:
                        if len(line) == 4:
                            cv2.line(annotated_frame, (line[0], line[1]), (line[2], line[3]), (0, 255, 0), 4)
            else:
                annotated_frame = frame_resized.copy()
            
            # Re-draw obstacles
            for obs in self.last_obstacles:
                x1, y1, x2, y2 = obs['bbox']
                color = (0, 0, 255) if obs['on_track'] else (0, 165, 255)
                thickness = 3 if obs['on_track'] else 2
                cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), color, thickness)
                
                label = f"{obs['class']}: {obs['confidence']:.2f}"
                if obs['on_track']: label += " [ON TRACK!]"
                
                (w, h), b = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
                label_y = y1 - 10 if y1 - 10 > h else y1 + h + 10
                cv2.rectangle(annotated_frame, (x1, label_y - h - b), (x1 + w, label_y + b), color, -1)
                cv2.putText(annotated_frame, label, (x1, label_y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            # Final alerts & status panel
            final_frame = self.alert_system._draw_status(annotated_frame, self.last_obstacles, [o for o in self.last_obstacles if o['on_track']])
            if any(o['on_track'] for o in self.last_obstacles):
                final_frame = self.alert_system._draw_visual_alert(final_frame, [o for o in self.last_obstacles if o['on_track']])
            
            stats = self.last_stats
            if stats:
                stats['frame_number'] = self.frame_count
            
        return final_frame, stats
    
    def process_video(self, video_source, callback=None, stop_flag=None):
        """
        Process video from file or camera
        
        Args:
            video_source: Path to video file or camera index (int)
            callback: Optional callback function(frame, stats) called for each frame
            stop_flag: Optional threading.Event to signal stop
            
        Returns:
            bool: True if processing completed successfully
        """
        # Open video source
        cap = cv2.VideoCapture(video_source)
        
        if not cap.isOpened():
            print(f"Error: Could not open video source: {video_source}")
            return False
        
        # Get video properties
        fps = int(cap.get(cv2.CAP_PROP_FPS))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        if isinstance(video_source, str):
            print(f"Processing video: {video_source}")
            print(f"FPS: {fps}, Total frames: {total_frames}")
        else:
            print(f"Processing camera feed (index: {video_source})")
        
        self.processing_active = True
        self.frame_count = 0
        frames_sent = 0
        
        print(f"[DEBUG] Starting video processing loop, FRAME_SKIP={FRAME_SKIP}")
        
        try:
            while True:
                # Check stop flag
                if stop_flag and stop_flag.is_set():
                    print("Processing stopped by user")
                    break
                
                # Read frame
                ret, frame = cap.read()
                
                if not ret:
                    if isinstance(video_source, str):
                        print("End of video reached")
                    else:
                        print(f"[DEBUG] Camera read failed after {self.frame_count} frames")
                    break
                
                self.frame_count += 1
                
                # Skip frames if configured
                if self.frame_count % FRAME_SKIP != 0:
                    continue
                
                # Process frame
                processed_frame, stats = self.process_frame(frame)
                
                if processed_frame is None:
                    print(f"[DEBUG] Frame {self.frame_count}: processed_frame is None")
                    continue
                
                frames_sent += 1
                
                # Call callback if provided
                if callback:
                    should_continue = callback(processed_frame, stats)
                    if not should_continue:
                        print("[DEBUG] Callback returned False, stopping")
                        break
                
                # Print debug every 30 frames
                if frames_sent % 30 == 1:
                    print(f"[DEBUG] Sent frame {frames_sent} to callback")
                
                # Display progress for video files
                if isinstance(video_source, str) and total_frames > 0:
                    progress = (self.frame_count / total_frames) * 100
                    if self.frame_count % 30 == 0:
                        print(f"Progress: {progress:.1f}% ({self.frame_count}/{total_frames} frames)")
        
        except KeyboardInterrupt:
            print("\nProcessing interrupted by user")
        
        except Exception as e:
            print(f"Error during processing: {e}")
            import traceback
            traceback.print_exc()
            return False
        
        finally:
            self.processing_active = False
            cap.release()
            print(f"Processing complete. Total frames processed: {self.frame_count}")
        
        return True
    
    def reset(self):
        """Reset frame counter and alert history"""
        self.frame_count = 0
        self.alert_system.clear_history()
        print("System reset complete")


if __name__ == "__main__":
    # Test mode
    print("Video Processor Test Mode")
    print("This module is designed to be imported by the main application.")
    print("For testing, please use the main.py application.")
