"""
Alert System Module
Handles alerts and notifications for detected obstacles
Including siren sound and visual alerts
"""

import cv2
import pyttsx3
import threading
import os
import sys
from datetime import datetime
from config import *

# Try to import sound libraries
try:
    import winsound
    HAS_WINSOUND = True
except ImportError:
    HAS_WINSOUND = False

try:
    import pygame
    pygame.mixer.init()
    HAS_PYGAME = True
except ImportError:
    HAS_PYGAME = False


class AlertSystem:
    """Manages alerts for detected obstacles on railway tracks"""
    
    def __init__(self):
        """Initialize the alert system"""
        self.alert_active = False
        self.last_alert_time = None
        self.last_siren_time = None
        self.alert_cooldown = 3  # Seconds between audio alerts
        self.siren_cooldown = 5  # Seconds between siren sounds
        self.log_cooldown = 10  # Seconds between log entries for same detection
        self.last_log_time = None
        
        # Siren settings
        self.siren_enabled = getattr(sys.modules['config'], 'ENABLE_SIREN_ALERT', True)
        self.siren_duration = getattr(sys.modules['config'], 'SIREN_DURATION', 2)
        self.siren_file = getattr(sys.modules['config'], 'SIREN_SOUND_FILE', 'siren.wav')
        
        # Generate siren file if it doesn't exist
        self._ensure_siren_file()
        
        # Initialize text-to-speech engine
        if ENABLE_AUDIO_ALERT:
            try:
                self.tts_engine = pyttsx3.init()
                self.tts_engine.setProperty('rate', 150)
                self.tts_engine.setProperty('volume', 1.0)
            except Exception as e:
                print(f"Warning: Could not initialize text-to-speech: {e}")
                self.tts_engine = None
        else:
            self.tts_engine = None
        
        # Alert history
        self.alert_history = []
        
        # Initialize log file
        if ENABLE_LOGGING:
            self._init_log_file()
    
    def _init_log_file(self):
        """Initialize the log file with headers"""
        try:
            with open(LOG_FILE, 'a') as f:
                f.write(f"\n{'='*80}\n")
                f.write(f"Railway Track Monitoring System - Session Started\n")
                f.write(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"{'='*80}\n\n")
        except Exception as e:
            print(f"Warning: Could not initialize log file: {e}")
    
    def _ensure_siren_file(self):
        """Generate a siren WAV file if it doesn't exist"""
        script_dir = os.path.dirname(os.path.abspath(__file__))
        siren_path = os.path.join(script_dir, self.siren_file)
        
        if os.path.exists(siren_path):
            return
        
        try:
            import wave
            import struct
            import math
            
            # Generate a simple siren sound
            sample_rate = 44100
            duration = 2  # seconds
            
            # Create alternating high-low frequencies (siren effect)
            samples = []
            for i in range(int(sample_rate * duration)):
                t = i / sample_rate
                # Oscillate between 800Hz and 1200Hz
                freq = 800 + 400 * math.sin(2 * math.pi * 2 * t)  # 2Hz oscillation
                # Generate sine wave with envelope
                envelope = min(1.0, min(t * 4, (duration - t) * 4))  # Fade in/out
                sample = int(32767 * 0.7 * envelope * math.sin(2 * math.pi * freq * t))
                samples.append(sample)
            
            # Write WAV file
            with wave.open(siren_path, 'w') as wav_file:
                wav_file.setnchannels(1)  # Mono
                wav_file.setsampwidth(2)  # 2 bytes per sample
                wav_file.setframerate(sample_rate)
                for sample in samples:
                    wav_file.writeframes(struct.pack('<h', sample))
            
            print(f"Generated siren sound: {siren_path}")
            
        except Exception as e:
            print(f"Warning: Could not generate siren file: {e}")
    
    def play_siren(self):
        """Play the siren alert sound in a separate thread"""
        if not self.siren_enabled:
            return
        
        # Check cooldown
        current_time = datetime.now()
        if self.last_siren_time is not None:
            if (current_time - self.last_siren_time).total_seconds() < self.siren_cooldown:
                return
        
        self.last_siren_time = current_time
        
        def _play():
            try:
                script_dir = os.path.dirname(os.path.abspath(__file__))
                siren_path = os.path.join(script_dir, self.siren_file)
                
                if HAS_PYGAME and os.path.exists(siren_path):
                    # Use pygame (supports mp3 and wav)
                    pygame.mixer.music.load(siren_path)
                    pygame.mixer.music.play()
                elif HAS_WINSOUND and os.path.exists(siren_path) and siren_path.lower().endswith('.wav'):
                    # Windows native sound (wav only)
                    winsound.PlaySound(siren_path, winsound.SND_FILENAME | winsound.SND_ASYNC)
                else:
                    # Beep fallback on Windows
                    if HAS_WINSOUND:
                        for _ in range(3):
                            winsound.Beep(1000, 300)
                            winsound.Beep(800, 300)
            except Exception as e:
                print(f"Siren playback error: {e}")
        
        thread = threading.Thread(target=_play, daemon=True)
        thread.start()
    
    def process_alerts(self, frame, obstacles):
        """
        Process and display alerts for detected obstacles
        
        Args:
            frame: Video frame to annotate
            obstacles: List of detected obstacles
            
        Returns:
            numpy.ndarray: Annotated frame with alerts
        """
        if frame is None:
            return frame
            
        annotated_frame = frame.copy()
        
        # Filter obstacles on track
        obstacles_on_track = [obs for obs in obstacles if obs['on_track']]
        
        if obstacles_on_track:
            self.alert_active = True
            
            # Visual alert
            if ENABLE_VISUAL_ALERT:
                annotated_frame = self._draw_visual_alert(annotated_frame, obstacles_on_track)
            
            # Play siren/alarm sound
            self.play_siren()
            
            # Audio alert (with cooldown to prevent spam)
            current_time = datetime.now()
            if self.last_alert_time is None or \
               (current_time - self.last_alert_time).total_seconds() >= self.alert_cooldown:
                self._trigger_audio_alert(obstacles_on_track)
                self.last_alert_time = current_time
            
            # Log alert (with cooldown to prevent duplicates)
            if ENABLE_LOGGING:
                log_now = datetime.now()
                if self.last_log_time is None or \
                   (log_now - self.last_log_time).total_seconds() >= self.log_cooldown:
                    self._log_alert(obstacles_on_track)
                    self.last_log_time = log_now
        else:
            self.alert_active = False
        
        # Display status
        annotated_frame = self._draw_status(annotated_frame, obstacles, obstacles_on_track)
        
        return annotated_frame
    
    def _draw_visual_alert(self, frame, obstacles_on_track):
        """
        Draw visual warning on frame
        
        Args:
            frame: Video frame
            obstacles_on_track: List of obstacles on track
            
        Returns:
            numpy.ndarray: Frame with visual alert
        """
        height, width = frame.shape[:2]
        
        # Draw flashing border (red)
        border_thickness = 15
        cv2.rectangle(
            frame,
            (0, 0),
            (width, height),
            OBSTACLE_COLOR,
            border_thickness
        )
        
        # Draw warning banner
        banner_height = 100
        overlay = frame.copy()
        cv2.rectangle(
            overlay,
            (0, 0),
            (width, banner_height),
            OBSTACLE_COLOR,
            -1
        )
        cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)
        
        # Warning text
        warning_text = "!!! DANGER - OBSTACLE ON TRACK !!!"
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 1.5
        thickness = 3
        
        (text_width, text_height), _ = cv2.getTextSize(warning_text, font, font_scale, thickness)
        text_x = (width - text_width) // 2
        text_y = (banner_height + text_height) // 2
        
        cv2.putText(
            frame,
            warning_text,
            (text_x, text_y),
            font,
            font_scale,
            (255, 255, 255),
            thickness
        )
        
        # List detected obstacles
        obstacle_text = f"Detected: {', '.join([obs['class'] for obs in obstacles_on_track])}"
        cv2.putText(
            frame,
            obstacle_text,
            (20, banner_height + 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (255, 255, 255),
            2
        )
        
        return frame
    
    def _draw_status(self, frame, all_obstacles, obstacles_on_track):
        """
        Draw status information on frame
        
        Args:
            frame: Video frame
            all_obstacles: All detected obstacles
            obstacles_on_track: Obstacles on track only
            
        Returns:
            numpy.ndarray: Frame with status info
        """
        height, width = frame.shape[:2]
        
        # Status panel
        panel_height = 120
        panel_y = height - panel_height
        
        # Semi-transparent background
        overlay = frame.copy()
        cv2.rectangle(
            overlay,
            (0, panel_y),
            (width, height),
            (0, 0, 0),
            -1
        )
        cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)
        
        # Status text
        status_y = panel_y + 30
        line_spacing = 30
        
        # Total obstacles
        cv2.putText(
            frame,
            f"Total Obstacles Detected: {len(all_obstacles)}",
            (20, status_y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 255),
            2
        )
        
        # Obstacles on track (danger)
        status_y += line_spacing
        color = OBSTACLE_COLOR if len(obstacles_on_track) > 0 else TRACK_COLOR
        cv2.putText(
            frame,
            f"Obstacles on Track: {len(obstacles_on_track)}",
            (20, status_y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            color,
            2
        )
        
        # System status
        status_y += line_spacing
        status_text = "STATUS: !!! ALERT" if self.alert_active else "STATUS: CLEAR"
        cv2.putText(
            frame,
            status_text,
            (20, status_y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            OBSTACLE_COLOR if self.alert_active else TRACK_COLOR,
            2
        )
        
        return frame
    
    def _trigger_audio_alert(self, obstacles_on_track):
        """
        Trigger audio alert in a separate thread
        
        Args:
            obstacles_on_track: List of obstacles on track
        """
        if not ENABLE_AUDIO_ALERT or self.tts_engine is None:
            return
        
        # Get obstacle types
        obstacle_types = set([obs['class'] for obs in obstacles_on_track])
        obstacle_str = ", ".join(obstacle_types)
        
        # Alert message
        message = f"Warning! {obstacle_str} detected on railway track!"
        
        # Run TTS in separate thread to avoid blocking
        def speak():
            try:
                self.tts_engine.say(message)
                self.tts_engine.runAndWait()
            except Exception as e:
                print(f"TTS Error: {e}")
        
        thread = threading.Thread(target=speak, daemon=True)
        thread.start()
    
    def _log_alert(self, obstacles_on_track):
        """
        Log alert to file
        
        Args:
            obstacles_on_track: List of obstacles on track
        """
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # Create log entry
        log_entry = f"[{timestamp}] ALERT: "
        for obs in obstacles_on_track:
            log_entry += f"{obs['class']} (confidence: {obs['confidence']:.2f}), "
        log_entry = log_entry.rstrip(", ") + "\n"
        
        # Add to history
        self.alert_history.append({
            'timestamp': timestamp,
            'obstacles': obstacles_on_track
        })
        
        # Write to file
        try:
            with open(LOG_FILE, 'a') as f:
                f.write(log_entry)
        except Exception as e:
            print(f"Logging Error: {e}")
    
    def get_alert_history(self, limit=10):
        """
        Get recent alert history
        
        Args:
            limit: Maximum number of alerts to return
            
        Returns:
            list: Recent alerts
        """
        return self.alert_history[-limit:]
    
    def clear_history(self):
        """Clear alert history"""
        self.alert_history = []
