# Railway Track Monitoring System

An AI-powered system for real-time railway track monitoring and obstacle detection. This system uses computer vision and deep learning to detect railway tracks and identify obstacles like people, vehicles, or animals on the tracks, providing immediate alerts to prevent accidents.

## 🌟 Features

- **Real-time Track Detection**: Automatically detects railway tracks using computer vision techniques
- **Obstacle Detection**: Identifies people, vehicles, animals, and other objects using YOLOv8
- **Smart Alerts**: 
  - Visual warnings with bounding boxes and danger indicators
  - Audio alerts using text-to-speech
  - Logging system with timestamps
- **Modern GUI**: Clean, professional interface built with CustomTkinter
- **Video & Camera Support**: Process video files or live camera feeds
- **Detailed Statistics**: Real-time monitoring statistics and alert history

## 🚀 Installation

### Prerequisites

- Python 3.8 or higher
- Webcam (optional, for live monitoring)

### Setup Steps

1. **Clone or download this project** to your computer

2. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **First run**: The YOLOv8 model will be downloaded automatically on first use (~6MB)

## 📖 Usage

### Launch the Application

```bash
python main.py
```

### Using the Interface

### Using the Interface

**⚡ NEW: Built-in Calibration (Easiest!)**

Calibration is now **built into the app**! Just load your video and draw the tracks.

**Workflow:**

1. **Launch the application:**
   ```bash
   python main.py
   ```

2. **Click "Load Video" or "Start Camera"**

3. **Calibration window appears automatically:**
   - First frame is shown
   - Click 2 points for LEFT rail (green line)
   - Click 2 points for RIGHT rail (cyan line)
   - Click "Done - Start Monitoring"

4. **Monitoring starts immediately** with your track lines!

---

**Regular Usage:**
   - Click "📁 Load Video"
   - Select a video file (supports .mp4, .avi, .mov, .mkv)
   - Processing starts automatically

2. **Use Live Camera**:
   - Click "📷 Start Camera"
   - Grant camera permissions if prompted
   - Live monitoring begins

3. **Monitor the Display**:
   - Green lines show detected railway tracks
   - Red boxes indicate obstacles on the track
   - Orange boxes show objects near (but not on) the track
   - Alert banner appears when danger is detected

4. **Stop Processing**:
   - Click "⏹️ Stop" to halt monitoring

### Understanding the Display

- **Green overlay**: Detected railway track region
- **Red bounding boxes**: Obstacles ON the track (DANGER!)
- **Orange bounding boxes**: Objects detected but not on track
- **Statistics Panel**: 
  - Frames processed
  - Tracks detected
  - Total obstacles
  - Obstacles on track (critical)
- **Alert History**: Log of all detected dangers

## ⚙️ Configuration

Edit `config.py` to customize:

- **Detection Sensitivity**: Adjust `CONFIDENCE_THRESHOLD` (0.0-1.0)
- **YOLO Model**: Switch between `yolov8n.pt` (fast) to `yolov8l.pt` (accurate)
- **Alert Settings**: Enable/disable audio, visual alerts, or logging
- **Target Classes**: Specify which objects to detect
- **Video Processing**: Frame skip rate, resize dimensions

## 🏗️ System Architecture

```
main.py                 # GUI application
├── video_processor.py  # Main processing pipeline
│   ├── track_detector.py    # Railway track detection (OpenCV)
│   ├── obstacle_detector.py # Object detection (YOLOv8)
│   └── alert_system.py      # Alert management
└── config.py          # Configuration parameters
```

### How It Works

1. **Frame Input**: Video frame captured from file or camera
2. **Track Detection**: 
   - Convert to grayscale
   - Edge detection (Canny)
   - Line detection (Hough Transform)
   - Filter for vertical lines (tracks)
3. **Obstacle Detection**:
   - YOLOv8 inference on frame
   - Filter for target classes (person, vehicle, animal)
   - Check if obstacle is within track boundaries
4. **Alert Processing**:
   - Visual overlay with warnings
   - Audio alert via text-to-speech
   - Log to file with timestamp

## 📋 Detected Object Classes

The system can detect:
- **People** (most critical)
- **Vehicles**: cars, trucks, buses, motorcycles, bicycles
- **Animals**: dogs, cats, horses, cows, elephants, etc.

Modify `TARGET_CLASSES` in `config.py` to add/remove classes.

## 🔧 Troubleshooting

### Tracks Not Being Detected?

**Quick Fix:** Run the debug tool to visualize what's happening:
```bash
python debug_track_detection.py
# Or with your video:
python debug_track_detection.py your_railway_video.mp4
```

**Debug Controls:**
- Press `1-4` to switch views (original, edges, all lines, filtered result)
- Press `p` to pause
- Press `s` to save frames for analysis

**Common fixes:**
- **No lines at all**: Adjust `ROI_TOP_RATIO` in `config.py` (try 0.2-0.4)
- **Too many wrong lines**: Increase `HOUGH_THRESHOLD` (try 40-50)
- **Broken lines**: Increase `MAX_LINE_GAP` (try 80-100)

**📖 See [TROUBLESHOOTING.md](TROUBLESHOOTING.md) for detailed parameter tuning guide**

### YOLOv8 Model Download Issues
If the model doesn't download automatically:
```bash
# Download manually
from ultralytics import YOLO
model = YOLO('yolov8n.pt')
```

### Camera Not Working
- Check camera permissions
- Try different camera index in `config.py` (`DEFAULT_CAMERA_INDEX`)
- Test camera with:
  ```python
  import cv2
  cv2.VideoCapture(0).read()
  ```

### Audio Alerts Not Working
- Windows: pyttsx3 uses SAPI5 (built-in)
- Linux: Install `espeak`: `sudo apt-get install espeak`
- Mac: Uses built-in NSSpeechSynthesizer

### Performance Issues
- Use YOLOv8n (nano) for speed
- Increase `FRAME_SKIP` in config to process fewer frames
- Reduce `RESIZE_WIDTH` and `RESIZE_HEIGHT`

## 📊 Performance

- **YOLOv8n**: ~30-60 FPS (real-time capable)
- **YOLOv8s**: ~20-40 FPS
- **YOLOv8m/l**: ~10-25 FPS (more accurate)

Performance varies by hardware (GPU recommended for best results).

## 🛠️ Advanced Usage

### Command Line Processing
For automation or testing without GUI:

```python
from video_processor import VideoProcessor

processor = VideoProcessor()

def my_callback(frame, stats):
    print(f"Frame {stats['frame_number']}: {stats['obstacles_on_track']} obstacles on track")
    return True  # Continue processing

processor.process_video("test_video.mp4", callback=my_callback)
```

### Custom Detection Classes
To detect only specific objects, edit `config.py`:

```python
TARGET_CLASSES = {
    0: "person",  # Only detect people
}
```

## 📝 Logs

Alert logs are saved to `railway_monitoring.log` with format:
```
[2025-12-14 17:45:32] ALERT: person (confidence: 0.87)
```

## 🤝 Contributing

This is a demonstration/educational project. For production railway safety systems, additional validation, testing, and certification would be required.

## ⚠️ Important Notes

- This system is for **demonstration purposes**
- Not certified for actual railway safety operations
- Always follow official railway safety protocols
- False positives/negatives may occur
- Proper testing and validation required for real-world deployment

## 📄 License

This project uses:
- **YOLOv8** by Ultralytics (AGPL-3.0)
- **OpenCV** (Apache 2.0)
- **CustomTkinter** (MIT)

## 🙏 Acknowledgments

- Ultralytics team for YOLOv8
- OpenCV community
- Railway safety research papers and datasets

---

**Built with ❤️ for Railway Safety**
