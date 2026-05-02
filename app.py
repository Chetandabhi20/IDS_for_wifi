#!/usr/bin/env python3
"""
Wi-Fi IDS Flask Dashboard Backend
==================================
Lightweight Flask API server for the Wi-Fi IDS system.

This server serves:
1. A modern HTML dashboard (index.html)
2. REST API endpoints for statistics and event logs

The dashboard auto-refreshes every 3 seconds to show live data from the 
SQLite database that the main wifi_ids.py script populates.

Installation:
- pip install flask

Usage:
- In one terminal: python3 wifi_ids.py COM3 (or your serial port)
- In another terminal: python3 app.py
- Open browser to http://localhost:5000

Author: College Project
Date: March 2026
"""

from flask import Flask, render_template, jsonify, request, abort
import sqlite3
import os
from datetime import datetime, timedelta
from threading import Lock
import io
import csv
from flask import Response

# ============================================================================
# FLASK APP CONFIGURATION
# ============================================================================

app = Flask(__name__)
app.config['JSON_SORT_KEYS'] = False

# Path to the SQLite database created by wifi_ids.py
DATABASE_FILE = "wifi_ids_events_v2.db"

# Set this to a secure random string on your VPS via environment variable!
API_SECRET_KEY = os.environ.get("IDS_API_SECRET", "super-secret-key-change-me")

# Lock for thread-safe database operations
db_lock = Lock()

# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def init_database():
    """Initializes the database file and table if it doesn't exist."""
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            event_type TEXT NOT NULL,
            source_mac TEXT NOT NULL,
            dest_mac TEXT NOT NULL,
            source_vendor TEXT,
            dest_vendor TEXT,
            rssi INTEGER,
            channel INTEGER,
            details TEXT
        )
    ''')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_timestamp ON events(timestamp DESC)')
    conn.commit()
    conn.close()

def insert_event(timestamp, event_type, source_mac, dest_mac, source_vendor, dest_vendor, rssi, channel, details=""):
    """Inserts a single security event from the forwarder to the database."""
    try:
        with db_lock:
            conn = sqlite3.connect(DATABASE_FILE)
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO events (timestamp, event_type, source_mac, dest_mac, source_vendor, dest_vendor, rssi, channel, details)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (timestamp, event_type, source_mac, dest_mac, source_vendor, dest_vendor, rssi, channel, details))
            conn.commit()
            conn.close()
    except Exception as e:
        print(f"[ERROR] Database insertion failed: {e}")

def get_db_connection():
    """
    Create and return a SQLite database connection.
    
    Returns:
        sqlite3.Connection: Database connection object
    """
    conn = sqlite3.connect(DATABASE_FILE)
    conn.row_factory = sqlite3.Row  # Return results as dictionaries
    return conn


def query_events(limit=50):
    """
    Query the latest events from the database.
    
    Args:
        limit (int): Maximum number of events to return
        
    Returns:
        list: List of event dictionaries, or empty list if database doesn't exist
    """
    conn = get_db_connection()
    if conn is None:
        return []
    
    try:
        with db_lock:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, timestamp, event_type, source_mac, dest_mac, source_vendor, dest_vendor, rssi, channel, details
                FROM events
                ORDER BY timestamp DESC
                LIMIT ?
            ''', (limit,))
            
            rows = cursor.fetchall()
            events = [
                {
                    'id': row['id'],
                    'timestamp': row['timestamp'],
                    'event_type': row['event_type'],
                    'source_mac': row['source_mac'],
                    'dest_mac': row['dest_mac'],
                    'source_vendor': row['source_vendor'] or 'Unknown',
                    'dest_vendor': row['dest_vendor'] or 'Unknown',
                    'rssi': row['rssi'],
                    'channel': row['channel'],
                    'details': row['details']
                }
                for row in rows
            ]
            return events
    
    except Exception as e:
        print(f"[ERROR] Database query failed: {e}")
        return []
    
    finally:
        if conn:
            conn.close()


def get_statistics():
    """
    Calculate aggregate statistics from the database.
    
    Returns:
        dict: Dictionary containing counts of different event types
    """
    conn = get_db_connection()
    if conn is None:
        return {
            'total_events': 0,
            'total_attacks': 0,
            'total_associations': 0,
            'total_disassociations': 0,
            'total_deauths': 0
        }
    
    try:
        with db_lock:
            cursor = conn.cursor()
            
            # Total events
            cursor.execute('SELECT COUNT(*) FROM events')
            total_events = cursor.fetchone()[0]
            
            # Events by type
            cursor.execute('SELECT COUNT(*) FROM events WHERE event_type = ?', ('ATTACK',))
            total_attacks = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM events WHERE event_type = ?', ('ASSOC',))
            total_associations = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM events WHERE event_type = ?', ('DISAS',))
            total_disassociations = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM events WHERE event_type = ?', ('DEAUTH',))
            total_deauths = cursor.fetchone()[0]
            
            return {
                'total_events': total_events,
                'total_attacks': total_attacks,
                'total_associations': total_associations,
                'total_disassociations': total_disassociations,
                'total_deauths': total_deauths
            }
    
    except Exception as e:
        print(f"[ERROR] Statistics query failed: {e}")
        return {
            'total_events': 0,
            'total_attacks': 0,
            'total_associations': 0,
            'total_disassociations': 0,
            'total_deauths': 0
        }
    
    finally:
        if conn:
            conn.close()


def get_event_frequency_chart():
    """
    Get event frequency data for the past 24 hours in hourly buckets.
    Used for the live chart displaying attacks vs normal events.
    
    Returns:
        dict: Dictionary with hourly breakdown of normal events vs attacks
    """
    conn = get_db_connection()
    if conn is None:
        return {'hours': [], 'attacks': [], 'normal': []}
    
    try:
        with db_lock:
            cursor = conn.cursor()
            
            # Query for last 24 hours
            now = datetime.now()
            start_time = (now - timedelta(hours=24)).isoformat()
            
            # Get hourly attack counts
            cursor.execute('''
                SELECT 
                    SUBSTR(timestamp, 1, 13) as hour,
                    COUNT(*) as count
                FROM events
                WHERE event_type = 'ATTACK' AND timestamp > ?
                GROUP BY hour
                ORDER BY hour ASC
            ''', (start_time,))
            
            attack_rows = cursor.fetchall()
            attacks_by_hour = {row[0]: row[1] for row in attack_rows}
            
            # Get hourly normal event counts
            cursor.execute('''
                SELECT 
                    SUBSTR(timestamp, 1, 13) as hour,
                    COUNT(*) as count
                FROM events
                WHERE event_type IN ('ASSOC', 'DISAS', 'DEAUTH') AND timestamp > ?
                GROUP BY hour
                ORDER BY hour ASC
            ''', (start_time,))
            
            normal_rows = cursor.fetchall()
            normal_by_hour = {row[0]: row[1] for row in normal_rows}
            
            # Build complete 24-hour timeline
            hours = []
            attacks = []
            normals = []
            
            for i in range(24):
                hour_time = (now - timedelta(hours=23-i))
                hour_label = hour_time.strftime('%Y-%m-%d %H:00')
                hour_key = hour_label[:13]
                
                hours.append(hour_label)
                attacks.append(attacks_by_hour.get(hour_key, 0))
                normals.append(normal_by_hour.get(hour_key, 0))
            
            return {
                'hours': hours,
                'attacks': attacks,
                'normal': normals
            }
    
    except Exception as e:
        print(f"[ERROR] Chart data query failed: {e}")
        return {'hours': [], 'attacks': [], 'normal': []}
    
    finally:
        if conn:
            conn.close()


# ============================================================================
# ROUTES - PAGES
# ============================================================================

@app.route('/')
def index():
    """
    Serve the main dashboard HTML page.
    """
    return render_template('index.html')


# ============================================================================
# ROUTES - API ENDPOINTS
# ============================================================================

@app.route('/api/stats')
def api_stats():
    """
    API endpoint for aggregate statistics.
    
    Returns:
        JSON: {
            'total_events': int,
            'total_attacks': int,
            'total_associations': int,
            'total_disassociations': int,
            'total_deauths': int
        }
    """
    stats = get_statistics()
    return jsonify(stats)


@app.route('/api/logs')
def api_logs():
    """
    API endpoint for latest event logs.
    
    Returns:
        JSON: {
            'events': [
                {
                    'id': int,
                    'timestamp': str,
                    'event_type': str,
                    'source_mac': str,
                    'dest_mac': str,
                    'rssi': int,
                    'channel': int,
                    'details': str
                },
                ...
            ]
        }
    """
    events = query_events(limit=50)
    return jsonify({'events': events})


@app.route('/api/chart')
def api_chart():
    """
    API endpoint for chart data (hourly event frequency).
    
    Returns:
        JSON: {
            'hours': [str, ...],
            'attacks': [int, ...],
            'normal': [int, ...]
        }
    """
    chart_data = get_event_frequency_chart()
    return jsonify(chart_data)


@app.route('/api/export/csv')
def export_csv():
    """
    Generate and download a CSV report of all events.
    """
    conn = get_db_connection()
    if conn is None:
        return "Database not available", 500
        
    try:
        with db_lock:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT timestamp, event_type, source_vendor, source_mac, dest_vendor, dest_mac, rssi, channel, details
                FROM events
                ORDER BY timestamp DESC
            ''')
            
            rows = cursor.fetchall()
            
            # Generate CSV in memory
            si = io.StringIO()
            cw = csv.writer(si)
            
            # Header
            cw.writerow(['Timestamp', 'Event Type', 'Source Vendor', 'Source MAC', 'Dest Vendor', 'Dest MAC', 'RSSI', 'Channel', 'Details'])
            
            # Data
            for row in rows:
                cw.writerow([
                    row['timestamp'],
                    row['event_type'],
                    row['source_vendor'],
                    row['source_mac'],
                    row['dest_vendor'],
                    row['dest_mac'],
                    row['rssi'],
                    row['channel'],
                    row['details']
                ])
                
            output = si.getvalue()
            return Response(
                output,
                mimetype="text/csv",
                headers={"Content-Disposition": f"attachment;filename=wifi_ids_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"}
            )
    except Exception as e:
        return f"Error generating CSV: {str(e)}", 500
    finally:
        conn.close()


@app.route('/api/ingest', methods=['POST'])
def api_ingest():
    """
    API endpoint for Edge-to-Cloud forwarders (like local_forwarder.py)
    Expects a JSON payload array of event dictionaries and an Auth token.
    """
    data = request.json
    
    # Simple Authentication
    if request.headers.get('Authorization') != f"Bearer {API_SECRET_KEY}":
        abort(401, description="Unauthorized: Invalid Secret Key")
        
    if not data or 'events' not in data:
        return jsonify({"error": "No events payload provided"}), 400
        
    success_count = 0
    for evt in data['events']:
        timestamp = evt.get('timestamp') or datetime.now().isoformat()
        insert_event(
            timestamp=timestamp,
            event_type=evt.get('event_type'),
            source_mac=evt.get('source_mac'),
            dest_mac=evt.get('dest_mac'),
            source_vendor=evt.get('source_vendor', 'Unknown'),
            dest_vendor=evt.get('dest_vendor', 'Unknown'),
            rssi=evt.get('rssi'),
            channel=evt.get('channel'),
            details=evt.get('details', '')
        )
        success_count += 1
        
    return jsonify({"status": "success", "inserted": success_count}), 200

# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({'error': 'Not found'}), 404


@app.errorhandler(500)
def server_error(error):
    """Handle 500 errors."""
    return jsonify({'error': 'Internal server error'}), 500


# ============================================================================
# MAIN
# ============================================================================

if __name__ == '__main__':
    init_database()  # Ensure database exists before parsing requests
    print("="*70)
    print("Wi-Fi IDS Flask Dashboard")
    print("="*70)
    print(f"Database file: {DATABASE_FILE}")
    print(f"API Endpoint: http://localhost:5000/api/stats")
    print(f"API Endpoint: http://localhost:5000/api/logs")
    print(f"API Endpoint: http://localhost:5000/api/chart")
    print(f"Dashboard: http://localhost:5000/")
    print("="*70)
    print("\nMake sure wifi_ids.py is running in another terminal!")
    print("Press Ctrl+C to stop the Flask server\n")
    
    # Run Flask app on port 5000 with debug=True for development
    # For production, change debug=False and use a proper WSGI server
    app.run(host='127.0.0.1', port=5000, debug=True)
