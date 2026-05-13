"""
Railway Control Room - Web Dashboard
Flask API and Video Streaming Backend
"""

import os
import cv2
import time
import threading
from datetime import datetime
import numpy as np
from flask import Flask, render_template, Response, jsonify, request, session, redirect, url_for
from werkzeug.security import check_password_hash
from auth import AuthManager
from video_processor import VideoProcessor
from incident_logger import IncidentLogger
from video_recorder import VideoRecorder
from config import *

app = Flask(__name__)
app.secret_key = os.urandom(24)

# Global State
auth_manager = AuthManager()
processor = VideoProcessor()
incident_logger = IncidentLogger()
video_recorder = VideoRecorder()

video_source = DEFAULT_CAMERA_INDEX
is_processing = False
is_calibrating = False
stop_event = threading.Event()

current_frame = None
calibration_snapshot = None
current_stats = None
alert_active = False

# Fallback for screenshots serving
app.config['SCREENSHOTS_FOLDER'] = os.path.join(os.path.dirname(os.path.abspath(__file__)), "screenshots")

# --- Middlewares ---

@app.before_request
def check_auth():
    # Allow access to login, static files
    if request.endpoint in ['login', 'static', 'video_feed']:
        return
    
    if not session.get('logged_in'):
        return redirect(url_for('login'))

# --- Routes ---

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if auth_manager.validate_login(username, password):
            session['logged_in'] = True
            session['username'] = username
            return redirect(url_for('index'))
        else:
            error = 'Invalid credentials. Please try again.'
    
    return render_template('login.html', error=error)

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    session.pop('username', None)
    auth_manager.logout()
    return redirect(url_for('login'))

@app.route('/')
def index():
    return render_template('dashboard.html', active_page='dashboard')

@app.route('/incidents')
def incidents():
    return render_template('incidents.html', active_page='incidents')

@app.route('/settings')
def settings():
    return render_template('settings.html', active_page='settings')

@app.route('/control_room')
def control_room():
    return render_template('control_room.html', active_page='control_room')

@app.route('/recordings')
def recordings():
    return render_template('recordings.html', active_page='recordings')


# --- Video Streaming ---

def process_video_generator():
    global current_frame, current_stats, alert_active, is_processing, is_calibrating, calibration_snapshot
    
    # Make sure we convert string integers back to int (e.g. '0' -> 0)
    source_val = video_source
    if isinstance(source_val, str) and source_val.isdigit():
        source_val = int(source_val)
        
    if isinstance(source_val, int):
        cap = cv2.VideoCapture(source_val, cv2.CAP_DSHOW)
    else:
        # Request lower resolution from MJPEG stream via OpenCV
        os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;udp"
        cap = cv2.VideoCapture(source_val)
        
    if not cap.isOpened():
        print(f"[ERROR] Could not open video source: {video_source}")
        is_processing = False
        return

    # Attempt to set lower capture resolution from source to reduce bottleneck
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 360)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1) # Reduce internal buffer to 1 frame for lower latency
    cap.set(cv2.CAP_PROP_FPS, 15) # Request lower FPS from source

    # Optimize OpenCV threading
    cv2.setNumThreads(4)

    # Warm up camera by reading and discarding first frames
    if isinstance(source_val, int):
        print("[CALIBRATION] Warming up camera...")
        for i in range(30):
            ret, _ = cap.read()
            if not ret:
                break
        
    # Read the frame for calibration
    ret, frame = cap.read()
    if not ret or frame is None or np.mean(frame) < 5:
        print("[ERROR] Failed to read a non-blank frame for calibration.")
        is_processing = False
        return
        
    calibration_snapshot = frame.copy()
    current_frame = calibration_snapshot.copy()
    is_calibrating = True
    
    # Incident logging duplicate prevention map
    last_incident_time = None
    incident_cooldown = 10 
    
    # Start Low-FPS Recording only for Live Feeds to save storage
    if isinstance(source_val, int):
        video_recorder.start_recording(RESIZE_WIDTH, RESIZE_HEIGHT)
    
    # Shared variable for the latest frame from the camera thread
    latest_cam_frame = [frame]
    new_frame_event = threading.Event()
    frame_lock = threading.Lock()
    
    def camera_worker():
        """Background thread that constantly reads and resizes frames to prevent lagging"""
        nonlocal cap
        fail_count = 0
        while is_processing and not stop_event.is_set():
            ret = cap.grab()
            if not ret:
                fail_count += 1
                if fail_count > 10:
                    print(f"[RECONNECT] Attempting to reconnect to {video_source}...")
                    cap.release()
                    time.sleep(2)
                    cap = cv2.VideoCapture(source_val)
                    if not isinstance(source_val, int):
                         os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;udp"
                    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                    fail_count = 0
                else:
                    time.sleep(0.1)
                continue
            
            fail_count = 0
            ret, f = cap.retrieve()
            if ret and f is not None:
                # Resize in the background thread to offload main thread
                f_resized = cv2.resize(f, (RESIZE_WIDTH, RESIZE_HEIGHT))
                with frame_lock:
                    latest_cam_frame[0] = f_resized
                new_frame_event.set()
            else:
                time.sleep(0.01)
                
    cam_thread = threading.Thread(target=camera_worker, daemon=True)
    cam_thread.start()

    frame_count = 0
    
    while is_processing and not stop_event.is_set():
        if is_calibrating:
            # Send the static snapshot frame over MJPEG while waiting for calibration
            current_frame = calibration_snapshot.copy()
            time.sleep(0.1)
            continue
            
        # Wait for a new frame from the camera thread (with timeout so we can exit cleanly)
        if not new_frame_event.wait(timeout=1.0):
            continue
            
        new_frame_event.clear()
        with frame_lock:
            frame_to_process = latest_cam_frame[0].copy()
        
        frame_count += 1
        
        # We process every frame for visual consistency, but skip the heavy AI if needed.
        # This keeps the overlay visible and the video smooth.
        skip_inference = (frame_count % FRAME_SKIP != 0)
            
        # Process the frame
        processed_frame, stats = processor.process_frame(frame_to_process, skip_inference=skip_inference)
        
        if processed_frame is not None:
            current_frame = processed_frame.copy()
            current_stats = stats
            
            # Only trigger incident logs during non-skip frames to avoid duplicates
            if not skip_inference and stats and stats.get('obstacles_on_track', 0) > 0:
                alert_active = True
                
                # Check cooldown to prevent duplicate incident logs
                current_time = datetime.now()
                if last_incident_time is None or (current_time - last_incident_time).total_seconds() >= incident_cooldown:
                    last_incident_time = current_time
                    source_type = "Live Feed" if isinstance(video_source, int) else "Video"
                    obstacle_types = ", ".join(stats['obstacle_types'].keys()) if stats['obstacle_types'] else "Unknown"
                    
                    incident_logger.log(
                        "ALERT",
                        f"Obstacle detected: {obstacle_types}",
                        camera="CAM1",
                        details={'raw_obstacles': stats.get('raw_obstacles', [])},
                        frame=current_frame,
                        source_type=source_type
                    )
            else:
                alert_active = False
                
        # Record frame at low FPS if enabled
        video_recorder.record_frame(current_frame)
                
        time.sleep(0.01) # Small sleep to prevent CPU hogging
        
    cap.release()
    video_recorder.stop_recording()
    is_processing = False

def generate_frames():
    global current_frame
    while True:
        if current_frame is not None:
            # Encode frame as JPEG
            ret, buffer = cv2.imencode('.jpg', current_frame, [cv2.IMWRITE_JPEG_QUALITY, 70])
            if ret:
                frame_bytes = buffer.tobytes()
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            time.sleep(0.033) # Limit to ~30 FPS to prevent flooding the browser
        else:
            # Send a standby frame or empty
            time.sleep(0.1)

@app.route('/video_feed')
def video_feed():
    if not is_processing:
        return Response(status=204) # No content
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

# --- Dummy Videos (Control Room) ---
dummy_frames = {1: None, 2: None, 3: None}
dummy_threads_started = False
dummy_video_paths = [] # dynamically holds up to 3 mp4 files
current_dummy_caps = {}

def process_dummy_videos():
    """Background thread to continuously read frames from dummy cameras."""
    global dummy_video_paths, current_dummy_caps
    
    # Defaults in case no folder is selected
    import os
    script_dir = os.path.dirname(os.path.abspath(__file__))
    vid1_path = os.path.join(script_dir, "video1.mp4")
    vid2_path = os.path.join(script_dir, "video2.mp4")
    
    if not dummy_video_paths:
        dummy_video_paths = [vid1_path, vid2_path, vid1_path]
        
    last_paths = []

    while True:
        # Re-initialize captures if paths changed (user selected a new folder)
        if last_paths != dummy_video_paths:
            print("[INFO] Loading new dummy video paths:", dummy_video_paths)
            for cap in current_dummy_caps.values():
                if cap:
                    cap.release()
            
            current_dummy_caps = {
                1: cv2.VideoCapture(dummy_video_paths[0]) if len(dummy_video_paths) > 0 else None,
                2: cv2.VideoCapture(dummy_video_paths[1]) if len(dummy_video_paths) > 1 else None,
                3: cv2.VideoCapture(dummy_video_paths[2]) if len(dummy_video_paths) > 2 else None
            }
            last_paths = list(dummy_video_paths)

        # Read frames
        for cam_id, cap in current_dummy_caps.items():
            if cap and cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    # Loop video
                    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ret, frame = cap.read()
                
                if ret:
                    # Resize slightly for performance on dummy feeds
                    frame = cv2.resize(frame, (640, 360))
                    dummy_frames[cam_id] = frame
        time.sleep(0.033) # ~30 FPS

def generate_dummy_frames(cam_id):
    while True:
        frame = dummy_frames.get(cam_id)
        if frame is not None:
            ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 60])
            if ret:
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
        time.sleep(0.1)

@app.route('/dummy_feed/<int:cam_id>')
def dummy_feed(cam_id):
    global dummy_threads_started
    if not dummy_threads_started:
        thread = threading.Thread(target=process_dummy_videos, daemon=True)
        thread.start()
        dummy_threads_started = True
        
    return Response(generate_dummy_frames(cam_id), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/api/select_video_file', methods=['GET'])
def select_video_file():
    """Locally open a file dialog to select a single video file."""
    import tkinter as tk
    from tkinter import filedialog
    import os
    
    # Create invisible root window
    root = tk.Tk()
    root.withdraw()
    # Force focus to front
    root.attributes('-topmost', True)
    
    file_path = filedialog.askopenfilename(
        title="Select Video File",
        filetypes=[
            ("Video Files", "*.mp4 *.avi *.mkv *.mov"),
            ("MP4 Files", "*.mp4"),
            ("AVI Files", "*.avi"),
            ("MKV Files", "*.mkv"),
            ("All Files", "*.*")
        ]
    )
    root.destroy()
    
    if file_path and os.path.exists(file_path):
        return jsonify({'status': 'success', 'path': file_path})
        
    return jsonify({'status': 'cancelled'})

# --- API Endpoints ---

@app.route('/api/start', methods=['POST'])
def start_processing():
    global is_processing, stop_event, video_source
    data = request.json
    
    if data and 'source' in data:
        source = data['source']
        if source == 'camera':
            video_source = DEFAULT_CAMERA_INDEX
        elif source == 'custom' and 'path' in data:
            video_source = data['path']
        elif source == 'video1':
            video_source = 'video1.mp4'
        elif source == 'video2':
            video_source = 'video2.mp4'
            
    if not is_processing:
        is_processing = True
        stop_event.clear()
        thread = threading.Thread(target=process_video_generator)
        thread.daemon = True
        thread.start()
        return jsonify({'status': 'started', 'source': str(video_source)})
    return jsonify({'status': 'already_running'})

@app.route('/api/stop', methods=['POST'])
def stop_processing_api():
    global is_processing, stop_event, current_frame, current_stats, alert_active, is_calibrating
    if is_processing:
        stop_event.set()
        is_processing = False
        is_calibrating = False
        current_frame = None
        current_stats = None
        alert_active = False
        return jsonify({'status': 'stopped'})
    return jsonify({'status': 'not_running'})

@app.route('/api/stats')
def get_stats():
    global current_stats, alert_active, is_processing, is_calibrating
    if not is_processing:
        return jsonify({
            'status': 'standby',
            'frames': 0,
            'total_obstacles': 0,
            'on_track': 0,
            'alert_active': False,
            'is_calibrating': False
        })
        
    if is_calibrating:
        return jsonify({
            'status': 'calibrating',
            'frames': 0,
            'total_obstacles': 0,
            'on_track': 0,
            'alert_active': False,
            'is_calibrating': True
        })
        
    if current_stats:
        return jsonify({
            'status': 'recording' if alert_active else 'monitoring',
            'frames': current_stats.get('frame_number', 0),
            'total_obstacles': current_stats.get('total_obstacles', 0),
            'on_track': current_stats.get('obstacles_on_track', 0),
            'alert_active': alert_active,
            'obstacle_types': current_stats.get('obstacle_types', {}),
            'is_calibrating': False
        })
    return jsonify({'status': 'monitoring', 'frames': 0, 'total_obstacles': 0, 'on_track': 0, 'alert_active': False, 'is_calibrating': False})

@app.route('/api/incidents')
def get_incidents():
    limit = request.args.get('limit', 20, type=int)
    severity_filter = request.args.get('severity')
    date_filter = request.args.get('date')
    
    incidents = incident_logger.get_recent(limit, severity_filter, date_filter)
    
    # Format dates
    formatted_incidents = []
    for inc in reversed(incidents): # Newest first
        formatted = inc.copy()
        if 'timestamp' in formatted and formatted['timestamp']:
            formatted['time'] = formatted['timestamp'].strftime("%H:%M:%S")
            formatted['date'] = formatted['timestamp'].strftime("%Y-%m-%d")
            del formatted['timestamp']
            
        # Convert absolute path to route path for web serving
        if formatted.get('screenshot_path'):
            filename = os.path.basename(formatted['screenshot_path'])
            formatted['screenshot_url'] = f"/screenshots/{filename}"
            
        formatted_incidents.append(formatted)
        
    return jsonify({'incidents': formatted_incidents})


@app.route('/api/calibrate', methods=['POST'])
def calibrate_track():
    global processor, is_calibrating
    data = request.json
    
    if data and 'left_rail' in data and 'right_rail' in data:
        left = data['left_rail']
        right = data['right_rail']
        mode = data.get('mode', 'line')
        
        # Pass normalized coordinates to track detector based on mode
        if mode == 'curve':
            processor.track_detector.set_manual_curves(left, right)
        else:
            processor.track_detector.set_manual_rails(left, right)
            
        is_calibrating = False
        return jsonify({'status': 'calibrated'})
        
    return jsonify({'status': 'invalid_data'}), 400

@app.route('/api/clear_incidents', methods=['POST'])
def clear_incidents():
    incident_logger.clear()
    return jsonify({'status': 'cleared'})

# Serve screenshots securely
from flask import send_from_directory
@app.route('/screenshots/<filename>')
def serve_screenshot(filename):
    if not session.get('logged_in'):
        return Response(status=401)
    return send_from_directory(app.config['SCREENSHOTS_FOLDER'], filename)

@app.route('/api/recordings')
def list_recordings():
    if not session.get('logged_in'):
        return Response(status=401)
    
    recordings_dir = video_recorder.output_dir
    files = []
    if os.path.exists(recordings_dir):
        for f in os.listdir(recordings_dir):
            if f.endswith('.mp4'):
                path = os.path.join(recordings_dir, f)
                stat = os.stat(path)
                files.append({
                    'filename': f,
                    'size_mb': round(stat.st_size / (1024 * 1024), 2),
                    'created': datetime.fromtimestamp(stat.st_ctime).strftime('%Y-%m-%d %H:%M:%S')
                })
    # Sort newest first
    files.sort(key=lambda x: x['created'], reverse=True)
    return jsonify({'recordings': files})

@app.route('/recordings/<filename>')
def serve_recording(filename):
    if not session.get('logged_in'):
        return Response(status=401)
    return send_from_directory(os.path.abspath(video_recorder.output_dir), filename)


if __name__ == '__main__':
    print("=" * 60)
    print("Starting Railway Control Room - Web Dashboard")
    print("Navigate to http://127.0.0.1:5000 in your browser")
    print("=" * 60)
    app.run(host='127.0.0.1', port=5000, debug=True, threaded=True, use_reloader=False)

