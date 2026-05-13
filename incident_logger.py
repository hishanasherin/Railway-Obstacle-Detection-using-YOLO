"""
Incident Logger Module
Handles logging of all incidents with timestamps and screenshot capture
"""

import os
import cv2
import sqlite3
import json
from datetime import datetime
from config import *


class IncidentLogger:
    """Logs incidents with timestamps, details, and screenshots to SQLite"""
    
    def __init__(self, log_file="incidents.log", db_file="incidents.db"):
        self.log_file = log_file
        self.db_file = db_file
        
        # Screenshot directory
        script_dir = os.path.dirname(os.path.abspath(__file__))
        self.screenshots_dir = os.path.join(script_dir, "screenshots")
        self._ensure_screenshots_dir()
        
        # Initialize log files & db
        self._init_log_file()
        self._init_db()
    
    def _ensure_screenshots_dir(self):
        """Create screenshots directory if it doesn't exist"""
        if not os.path.exists(self.screenshots_dir):
            os.makedirs(self.screenshots_dir)
            print(f"Created screenshots directory: {self.screenshots_dir}")
    
    def _init_log_file(self):
        """Initialize the log file with session header"""
        try:
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(f"\n{'='*80}\n")
                f.write(f"Railway Control Room - Session Started\n")
                f.write(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"{'='*80}\n\n")
        except Exception as e:
            print(f"Warning: Could not initialize incident log: {e}")
            
    def _init_db(self):
        """Create the SQLite database and table if it doesn't exist"""
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS incidents (
                    id TEXT PRIMARY KEY,
                    timestamp TEXT,
                    severity TEXT,
                    camera TEXT,
                    message TEXT,
                    details TEXT,
                    source_type TEXT,
                    screenshot_path TEXT
                )
            ''')
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Warning: Could not initialize incident database: {e}")
    
    def save_screenshot(self, frame, incident_id):
        """
        Save a screenshot of the incident
        
        Args:
            frame: The video frame (numpy array) to save
            incident_id: Unique identifier for the incident
            
        Returns:
            str: Path to saved screenshot, or None if failed
        """
        if frame is None:
            return None
        
        try:
            filename = f"incident_{incident_id}.jpg"
            filepath = os.path.join(self.screenshots_dir, filename)
            cv2.imwrite(filepath, frame)
            print(f"Screenshot saved: {filepath}")
            return filepath
        except Exception as e:
            print(f"Error saving screenshot: {e}")
            return None
    
    def log(self, severity, message, camera="CAM4", details=None, frame=None, source_type="Video"):
        """
        Log an incident with optional screenshot
        
        Args:
            severity: Severity level (INFO, WARNING, ALERT, CRITICAL)
            message: Main incident message
            camera: Camera identifier
            details: Optional additional details dict
            frame: Optional video frame to save as screenshot
            source_type: Source type (Live Feed or Video)
        """
        timestamp = datetime.now()
        
        # Generate unique incident ID
        incident_id = timestamp.strftime('%Y%m%d_%H%M%S_%f')
        
        # Save screenshot if frame provided
        screenshot_path = None
        if frame is not None:
            screenshot_path = self.save_screenshot(frame, incident_id)
        
        incident = {
            'id': incident_id,
            'timestamp': timestamp,
            'severity': severity,
            'camera': camera,
            'message': message,
            'details': details,
            'source_type': source_type,
            'screenshot_path': screenshot_path
        }
        
        # Write to database
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO incidents (id, timestamp, severity, camera, message, details, source_type, screenshot_path)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                incident['id'],
                incident['timestamp'].isoformat(),
                incident['severity'],
                incident['camera'],
                incident['message'],
                json.dumps(incident['details']) if incident['details'] else None,
                incident['source_type'],
                incident['screenshot_path']
            ))
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Error writing to incident DB: {e}")
        
        # Write to file
        self._write_to_file(incident)
        
        return incident
    
    def _write_to_file(self, incident):
        """Write incident to log file"""
        try:
            timestamp_str = incident['timestamp'].strftime('%Y-%m-%d %H:%M:%S')
            log_line = f"[{timestamp_str}] [{incident['severity']}] [{incident['camera']}] {incident['message']}"
            
            if incident['details']:
                log_line += f" | Details: {incident['details']}"
            
            log_line += "\n"
            
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(log_line)
                
        except Exception as e:
            print(f"Error writing to incident log: {e}")
    
    def _row_to_dict(self, row):
        """Convert an SQLite row to the expected incident dictionary format"""
        return {
            'id': row[0],
            'timestamp': datetime.fromisoformat(row[1]),
            'severity': row[2],
            'camera': row[3],
            'message': row[4],
            'details': json.loads(row[5]) if row[5] else None,
            'source_type': row[6],
            'screenshot_path': row[7]
        }
        
    def get_recent(self, limit=20, severity_filter=None, date_filter=None):
        """
        Get recent incidents from the database with optional filters
        """
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            query = 'SELECT * FROM incidents WHERE 1=1'
            params = []
            
            if severity_filter and severity_filter != 'ALL':
                query += ' AND severity = ?'
                params.append(severity_filter)
                
            if date_filter:
                query += ' AND date(timestamp) = ?'
                params.append(date_filter)
                
            query += ' ORDER BY timestamp ASC LIMIT ?'
            params.append(limit)
            
            cursor.execute(query, tuple(params))
            rows = cursor.fetchall()
            conn.close()
            return [self._row_to_dict(row) for row in rows]
        except Exception as e:
            print(f"Error querying recent db: {e}")
            return []
    
    def get_by_severity(self, severity):
        """
        Get incidents by severity level
        """
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM incidents WHERE severity = ? ORDER BY timestamp ASC', (severity,))
            rows = cursor.fetchall()
            conn.close()
            return [self._row_to_dict(row) for row in rows]
        except Exception as e:
            print(f"Error querying by severity db: {e}")
            return []
    
    def get_alerts(self):
        """Get all alert-level incidents"""
        return self.get_by_severity("ALERT")
    
    def export_to_csv(self, filepath="incidents_export.csv"):
        """
        Export incidents to CSV file
        
        Args:
            filepath: Path to CSV file
        """
        try:
            import csv
            
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['Timestamp', 'Severity', 'Camera', 'Message', 'Details'])
                
                # Read all correctly from db
                for incident in self.get_recent(limit=1000):
                    writer.writerow([
                        incident['timestamp'].strftime('%Y-%m-%d %H:%M:%S'),
                        incident['severity'],
                        incident['camera'],
                        incident['message'],
                        str(incident['details']) if incident['details'] else ''
                    ])
            
            print(f"Incidents exported to {filepath}")
            return True
            
        except Exception as e:
            print(f"Error exporting incidents: {e}")
            return False
    
    def clear(self):
        """Clear incidents from database (does not affect log file)"""
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            cursor.execute('DELETE FROM incidents')
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Error clearing db: {e}")
    
    def get_stats(self):
        """
        Get incident statistics from the database
        """
        stats = {
            'total': 0,
            'alerts': 0,
            'warnings': 0,
            'info': 0,
            'critical': 0
        }
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            cursor.execute('SELECT COUNT(*) FROM incidents')
            stats['total'] = cursor.fetchone()[0]
            
            cursor.execute('SELECT severity, COUNT(*) FROM incidents GROUP BY severity')
            for row in cursor.fetchall():
                sev = row[0].lower() + 's'
                if sev == 'infos': sev = 'info'
                if sev in stats:
                    stats[sev] = row[1]
                    
            conn.close()
        except Exception as e:
            print(f"Error querying stats db: {e}")
            
        return stats


if __name__ == "__main__":
    # Test the logger
    logger = IncidentLogger()
    
    logger.log("INFO", "System started")
    logger.log("ALERT", "Person detected on track", camera="CAM4", 
               details={'confidence': 0.95, 'class': 'person'})
    logger.log("WARNING", "Low light conditions")
    
    print("Recent incidents:", logger.get_recent())
    print("Stats:", logger.get_stats())
