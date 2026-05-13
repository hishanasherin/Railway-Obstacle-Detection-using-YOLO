import cv2
import os
from datetime import datetime

class VideoRecorder:
    def __init__(self, output_dir="recordings"):
        self.output_dir = output_dir
        self.is_recording = False
        self.writer = None
        self.current_filename = None
        
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)

    def start_recording(self, width, height, fps=15):
        """Starts a new reliable recording session with precise dimensions."""
        if self.is_recording:
            return

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.current_filename = f"monitor_{timestamp}.mp4"
        filepath = os.path.join(self.output_dir, self.current_filename)
        
        # We use mp4v as the reliable fallback, or X264 if supported
        fourcc = cv2.VideoWriter_fourcc(*'avc1')
        self.writer = cv2.VideoWriter(filepath, fourcc, fps, (width, height))
        
        if not self.writer.isOpened():
            print(f"Error: Could not open VideoWriter with avc1. Falling back to mp4v.")
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            self.writer = cv2.VideoWriter(filepath, fourcc, fps, (width, height))
            if not self.writer.isOpened():
                 print(f"Error: Completely failed to initialize VideoWriter.")
                 self.writer = None
                 return

        self.is_recording = True
        print(f"Started reliable recording to {filepath} at {width}x{height}")

    def stop_recording(self):
        """Stops the current recording session."""
        if not self.is_recording:
            return

        if self.writer:
            self.writer.release()
            self.writer = None
            
        self.is_recording = False
        print(f"Stopped recording {self.current_filename}")
        self.current_filename = None

    def record_frame(self, frame):
        """Appends the frame exactly as provided without skipping."""
        if not self.is_recording or self.writer is None or frame is None:
            return

        self.writer.write(frame)
