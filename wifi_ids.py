#!/usr/bin/env python3
"""
Wi-Fi Intrusion Detection System (IDS) with Serial Input from ESP32-S3
========================================================================
This script monitors Wi-Fi events reported by an external ESP32-S3 sensor
connected via USB serial port and detects:
1. Device association (devices joining the network)
2. Device disassociation (devices leaving the network)
3. Deauthentication attacks (potential intrusions)

Requirements:
- PySerial library: pip install pyserial
- ESP32-S3 with Wi-Fi sniffer firmware connected via USB

Usage:
- Windows:    python3 wifi_ids.py COM3 (or appropriate COM port)
- Linux/Mac:  python3 wifi_ids.py /dev/ttyACM0 (or /dev/ttyUSB0)

Installation:
- pip install pyserial

Author: College Project
Date: January 2026 (Refactored with serial input support March 2026)
"""

import serial
from serial.tools import list_ports
from datetime import datetime
import os
import sys
import signal
import time
import sqlite3
from threading import Lock
import requests

# ============================================================================
# CONFIGURATION SECTION
# ============================================================================

# Log file path - will be created in the same directory as the script
LOG_FILE = "wifi_ids_log.txt"

# SQLite database file for event logging
DATABASE_FILE = "wifi_ids_events_v2.db"

# Threshold for deauth attack detection (frames per second)
DEAUTH_THRESHOLD = 5

# Telegram Alerts Configuration
# IMPORTANT: Set these environment variables for Telegram alerts to work
# export TELEGRAM_BOT_TOKEN="your-bot-token"
# export TELEGRAM_CHAT_ID="your-chat-id"
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")

# Dictionary to track deauth frames for attack detection
deauth_tracker = {}

# Dictionary to track unique events and prevent duplicate logging (with TTL for memory management)
# Format: {event_id: timestamp_added}
logged_events = {}
LOGGED_EVENTS_TTL = 3600  # Keep events in memory for 1 hour before cleanup

# MAC Vendor cache to avoid redundant API calls
mac_vendor_cache = {}

# Lock for thread-safe database operations
db_lock = Lock()

# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def write_log(message):
    """
    Write a timestamped message to the log file and print to console.
    
    Args:
        message (str): The message to log
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] {message}"
    
    # Print to console with color coding
    print(log_entry)
    
    # Write to log file
    try:
        with open(LOG_FILE, "a") as f:
            f.write(log_entry + "\n")
    except Exception as e:
        print(f"[ERROR] Could not write to log file: {e}")


def get_mac_vendor(mac):
    """
    Get vendor name from MAC address using an API and local caching with TTL.
    Cache entries expire after 24 hours to stay fresh.
    """
    if not mac or mac == "FF:FF:FF:FF:FF:FF" or mac.startswith("01:00:5E") or mac.startswith("33:33:"):
        return "Broadcast/Multicast"
        
    # Standardize MAC format
    mac_prefix = mac[:8].upper()
    
    # Check cache first and validate TTL (24 hours)
    if mac_prefix in mac_vendor_cache:
        cached_data = mac_vendor_cache[mac_prefix]
        cache_age = (datetime.now() - cached_data['timestamp']).total_seconds()
        if cache_age < 86400:  # 24 hours
            return cached_data['vendor']
        
    try:
        # Using api.macvendors.com which is reliable (returns raw text)
        response = requests.get(f"https://api.macvendors.com/{mac}", timeout=2)
        
        if response.status_code == 200:
            vendor = response.text.strip()
            if len(vendor) > 20:
                parts = vendor.split()
                vendor = parts[0] + " " + parts[1] if len(parts) > 1 else parts[0]
            
            # Remove trailing commas or periods
            vendor = vendor.rstrip(',. ')
            
            # Cache with timestamp (replace sleep with efficient caching)
            mac_vendor_cache[mac_prefix] = {
                'vendor': vendor,
                'timestamp': datetime.now()
            }
            return vendor
        elif response.status_code == 404:
            # Explicitly not found, cache "Unknown" to prevent retries
            mac_vendor_cache[mac_prefix] = {
                'vendor': 'Unknown',
                'timestamp': datetime.now()
            }
            return "Unknown"
        else:
            # 429 Too Many Requests or 500 error - don't cache, we'll try again later
            return "Unknown"
    except Exception:
        # Network timeout or failure, don't cache
        return "Unknown"


def send_telegram_alert(message):
    """
    Send an emergency alert via Telegram Bot API.
    """
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        return
        
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": f"🚨 *WIFI IDS ALERT* 🚨\n{message}",
        "parse_mode": "Markdown"
    }
    
    try:
        requests.post(url, json=payload, timeout=3)
        write_log("Telegram alert sent successfully.")
    except Exception as e:
        write_log(f"Failed to send Telegram alert: {e}")


def cleanup_old_events():
    """
    Clean up old events from logged_events dictionary to prevent memory leaks.
    Removes events older than LOGGED_EVENTS_TTL (default: 1 hour).
    Call this periodically from the main loop.
    """
    global logged_events
    current_time = datetime.now()
    cutoff_time = current_time - timedelta(seconds=LOGGED_EVENTS_TTL)
    
    # Remove entries older than TTL
    logged_events = {
        event_id: timestamp for event_id, timestamp in logged_events.items()
        if timestamp > cutoff_time
    }


def signal_handler(sig, frame):
    """
    Handle Ctrl+C gracefully and close the script.
    """
    print("\n" + "="*70)
    write_log("IDS stopped by user. Exiting gracefully...")
    print("="*70)
    sys.exit(0)


def initialize_log():
    """
    Initialize the log file with a header.
    """
    if not os.path.exists(LOG_FILE):
        with open(LOG_FILE, "w") as f:
            f.write("="*70 + "\n")
            f.write("Wi-Fi Intrusion Detection System - Event Log\n")
            f.write("="*70 + "\n\n")
    
    write_log("IDS started successfully")
    write_log(f"Monitoring interface: {sys.argv[1] if len(sys.argv) > 1 else 'Not specified'}")
    write_log("-" * 70)


# ============================================================================
# DATABASE FUNCTIONS
# ============================================================================

def init_database():
    """
    Initialize the SQLite database and create the events table if it doesn't exist.
    Table schema:
    - id: Primary key (auto-increment)
    - timestamp: ISO format datetime of the event
    - event_type: Type of event (ASSOC, DISAS, DEAUTH, ATTACK)
    - source_mac: Source MAC address
    - dest_mac: Destination MAC address
    - rssi: Signal strength in dBm
    - channel: Wi-Fi channel number
    - details: Additional details about the event
    """
    try:
        with db_lock:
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
            
            # Create index on timestamp for faster queries
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_timestamp ON events(timestamp DESC)
            ''')
            
            conn.commit()
            conn.close()
            
        write_log(f"Database initialized: {DATABASE_FILE}")
    except Exception as e:
        write_log(f"ERROR: Could not initialize database: {e}")


def insert_event(event_type, source_mac, dest_mac, source_vendor, dest_vendor, rssi, channel, details=""):
    """
    Insert a new event record into the SQLite database.
    
    Args:
        event_type (str): Type of event (ASSOC, DISAS, DEAUTH, ATTACK)
        source_mac (str): Source MAC address
        dest_mac (str): Destination MAC address
        source_vendor (str): Source MAC Vendor
        dest_vendor (str): Destination MAC Vendor
        rssi (int): Signal strength in dBm
        channel (int): Wi-Fi channel number
        details (str): Optional details about the event
    """
    try:
        with db_lock:
            conn = sqlite3.connect(DATABASE_FILE)
            cursor = conn.cursor()
            
            timestamp = datetime.now().isoformat()
            
            cursor.execute('''
                INSERT INTO events (timestamp, event_type, source_mac, dest_mac, source_vendor, dest_vendor, rssi, channel, details)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (timestamp, event_type, source_mac, dest_mac, source_vendor, dest_vendor, rssi, channel, details))
            
            conn.commit()
            conn.close()
            
    except Exception as e:
        write_log(f"ERROR: Could not insert event into database: {e}")


# ============================================================================
# PACKET ANALYSIS FUNCTIONS
# ============================================================================

def detect_association(source_mac, dest_mac, source_vendor, dest_vendor, rssi, channel):
    """
    Detect and log Association Request frames (devices joining network).
    
    Args:
        source_mac (str): MAC address of the client
        dest_mac (str): MAC address of the access point
        source_vendor (str): MAC Vendor of the client
        dest_vendor (str): MAC Vendor of the access point
        rssi (int): Signal strength in dBm
        channel (int): Wi-Fi channel number
    """
    # Create unique event identifier to prevent duplicate logging
    event_id = f"ASSOC-{source_mac}-{dest_mac}"
    
    if event_id not in logged_events:
        logged_events[event_id] = datetime.now()
        message = (f"[DEVICE JOIN] Client {source_vendor} ({source_mac}) "
                  f"associating with AP {dest_vendor} ({dest_mac}) (RSSI: {rssi} dBm, Channel: {channel})")
        write_log(message)
        
        # Insert into database
        insert_event("ASSOC", source_mac, dest_mac, source_vendor, dest_vendor, rssi, channel, 
                    f"Device {source_mac} associated with AP {dest_mac}")


def detect_disassociation(source_mac, dest_mac, source_vendor, dest_vendor, rssi, channel):
    """
    Detect and log Disassociation frames (devices leaving network).
    
    Args:
        source_mac (str): MAC address of the client
        dest_mac (str): MAC address of the access point
        source_vendor (str): MAC Vendor of the client
        dest_vendor (str): MAC Vendor of the access point
        rssi (int): Signal strength in dBm
        channel (int): Wi-Fi channel number
    """
    # Create unique event identifier
    event_id = f"DISAS-{source_mac}-{dest_mac}"
    
    if event_id not in logged_events:
        logged_events[event_id] = datetime.now()
        message = (f"[DEVICE LEAVE] Client {source_vendor} ({source_mac}) "
                  f"disassociating from AP {dest_vendor} ({dest_mac}) (RSSI: {rssi} dBm, Channel: {channel})")
        write_log(message)
        
        # Insert into database
        insert_event("DISAS", source_mac, dest_mac, source_vendor, dest_vendor, rssi, channel,
                    f"Device {source_mac} disassociated from AP {dest_mac}")


def detect_deauthentication(source_mac, dest_mac, source_vendor, dest_vendor, rssi, channel):
    """
    Detect and log Deauthentication frames and identify potential attacks.
    Uses a threshold-based approach to detect high-rate deauth attacks.
    
    Args:
        source_mac (str): MAC address of the client
        dest_mac (str): MAC address of the access point
        source_vendor (str): MAC Vendor of the client
        dest_vendor (str): MAC Vendor of the access point
        rssi (int): Signal strength in dBm
        channel (int): Wi-Fi channel number
    """
    # Track deauth frames for attack detection
    current_time = datetime.now()
    key = f"{source_mac}-{dest_mac}"
    
    if key not in deauth_tracker:
        deauth_tracker[key] = []
    
    # Add current frame timestamp
    deauth_tracker[key].append(current_time)
    
    # Remove timestamps older than 1 second (sliding window)
    deauth_tracker[key] = [
        ts for ts in deauth_tracker[key]
        if (current_time - ts).total_seconds() < 1
    ]
    
    # Check if threshold exceeded (potential attack)
    frame_count = len(deauth_tracker[key])
    
    if frame_count >= DEAUTH_THRESHOLD:
        # INTRUSION DETECTED!
        attack_id = f"ATTACK-{key}-{current_time.strftime('%H%M%S')}"
        
        if attack_id not in logged_events:
            logged_events[attack_id] = datetime.now()
            
            message = (f"[!!! INTRUSION DETECTED !!!] "
                      f"Deauthentication Attack: {frame_count} frames/sec "
                      f"between {source_vendor} ({source_mac}) and {dest_vendor} ({dest_mac}) "
                      f"(RSSI: {rssi} dBm, Channel: {channel})")
            write_log(message)
            
            # Send Telegram Alert
            send_telegram_alert(f"🔥 Deauth Attack Detected! 🔥\nTarget: {dest_vendor} ({dest_mac})\nSource: {source_vendor} ({source_mac})\nRate: {frame_count} fr/sec")
            
            # Insert ATTACK event into database
            insert_event("ATTACK", source_mac, dest_mac, source_vendor, dest_vendor, rssi, channel,
                        f"Deauth attack detected: {frame_count} frames/sec")
    else:
        # Normal deauth frame (below threshold)
        event_id = f"DEAUTH-{source_mac}-{dest_mac}"
        
        if event_id not in logged_events:
            logged_events[event_id] = datetime.now()
            
            message = (f"[DEAUTH] Client {source_vendor} ({source_mac}) "
                      f"deauthenticated from AP {dest_vendor} ({dest_mac}) "
                      f"(RSSI: {rssi} dBm, Channel: {channel})")
            write_log(message)
            
            # Insert DEAUTH event into database
            insert_event("DEAUTH", source_mac, dest_mac, source_vendor, dest_vendor, rssi, channel,
                        f"Client deauthenticated from AP")


def parse_serial_data(line):
    """
    Parse a comma-separated line of data from the ESP32 serial port.
    Format: EVENT_TYPE, SOURCE_MAC, DESTINATION_MAC, RSSI, CHANNEL
    
    Example: DEAUTH, A1:B2:C3:D4:E5:F6, 11:22:33:44:55:66, -65, 6
    
    Args:
        line (str): Raw comma-separated string from serial port
        
    Returns:
        dict: Parsed data with keys: event_type, source_mac, dest_mac, rssi, channel
        None: If parsing fails or line is invalid
    """
    try:
        # Strip whitespace and split by comma
        parts = [part.strip() for part in line.split(',')]
        
        # Validate we have exactly 5 fields
        if len(parts) != 5:
            return None
        
        event_type, source_mac, dest_mac, rssi, channel = parts
        
        # Validate event type
        event_type = event_type.upper()
        if event_type not in ['DEAUTH', 'ASSOC', 'DISAS']:
            return None
        
        # Validate MAC addresses (basic check: should be XX:XX:XX:XX:XX:XX format)
        if not all(len(mac.split(':')) == 6 for mac in [source_mac, dest_mac]):
            return None
        
        # Validate and convert RSSI to integer
        rssi = int(rssi)
        
        # Validate and convert channel to integer
        channel = int(channel)
        if channel < 1 or channel > 14:
            return None
        
        return {
            'event_type': event_type,
            'source_mac': source_mac,
            'dest_mac': dest_mac,
            'rssi': rssi,
            'channel': channel
        }
    
    except (ValueError, IndexError) as e:
        # Parsing error - return None
        return None


def process_event(data):
    """
    Route parsed event data to the appropriate detection function.
    
    Args:
        data (dict): Parsed event data from parse_serial_data()
    """
    if data is None:
        return
    
    event_type = data['event_type']
    source_mac = data['source_mac']
    dest_mac = data['dest_mac']
    rssi = data['rssi']
    channel = data['channel']
    
    # Resolve vendors once here
    source_vendor = get_mac_vendor(source_mac)
    dest_vendor = get_mac_vendor(dest_mac)
    
    # Route to appropriate handler based on event type
    if event_type == 'ASSOC':
        detect_association(source_mac, dest_mac, source_vendor, dest_vendor, rssi, channel)
    elif event_type == 'DISAS':
        detect_disassociation(source_mac, dest_mac, source_vendor, dest_vendor, rssi, channel)
    elif event_type == 'DEAUTH':
        detect_deauthentication(source_mac, dest_mac, source_vendor, dest_vendor, rssi, channel)


# ============================================================================
# MAIN FUNCTION
# ============================================================================

def list_available_ports():
    """
    List all available serial ports and return their names.
    
    Returns:
        list: List of available serial port names
    """
    ports = []
    for port in list_ports.comports():
        ports.append(port.device)
    return ports


def main():
    """
    Main function to start the IDS.
    Reads Wi-Fi events from ESP32-S3 serial sensor.
    """
    # Check for serial port argument
    if len(sys.argv) < 2:
        print("Usage: python3 wifi_ids.py <serial_port>")
        print("\nAvailable Serial Ports:")
        available_ports = list_available_ports()
        if available_ports:
            for port in available_ports:
                print(f"  - {port}")
        else:
            print("  (No serial ports detected)")
        print("\nExamples:")
        print("  Windows:  python3 wifi_ids.py COM3")
        print("  Linux:    python3 wifi_ids.py /dev/ttyACM0")
        print("  macOS:    python3 wifi_ids.py /dev/cu.usbmodem14201")
        sys.exit(1)
    
    serial_port = sys.argv[1]
    
    # Register signal handler for graceful exit
    signal.signal(signal.SIGINT, signal_handler)
    
    # Initialize log file
    initialize_log()
    
    # Initialize database
    init_database()
    
    print("\n" + "="*70)
    print("Wi-Fi Intrusion Detection System (IDS) - SERIAL INPUT")
    print("="*70)
    print(f"Serial Port: {serial_port}")
    print(f"Baud Rate: 115200")
    print(f"Log File: {LOG_FILE}")
    print(f"Deauth Attack Threshold: {DEAUTH_THRESHOLD} frames/second")
    print("="*70)
    print("\nMonitoring for events... (Press Ctrl+C to stop)\n")
    
    # Connect to serial port
    try:
        ser = serial.Serial(
            port=serial_port,
            baudrate=115200,
            timeout=1,
            write_timeout=1
        )
        
        write_log(f"Successfully connected to {serial_port} at 115200 baud")
        print(f"[OK] Connected to {serial_port}")
        
        # Give the ESP32 a moment to stabilize
        time.sleep(1)
        
        # Main listening loop
        last_cleanup_time = datetime.now()
        while True:
            try:
                # Read a line from the serial port
                if ser.in_waiting:
                    line = ser.readline().decode('utf-8', errors='ignore').strip()
                    
                    if line:  # Only process non-empty lines
                        # Parse the incoming data
                        data = parse_serial_data(line)
                        
                        if data:
                            # Process the parsed event
                            process_event(data)
                        else:
                            # Log parsing errors (useful for debugging)
                            write_log(f"WARNING: Could not parse serial data: {line}")
                
                # Periodically cleanup old events (every 5 minutes) to prevent memory leaks
                current_time = datetime.now()
                if (current_time - last_cleanup_time).total_seconds() > 300:
                    cleanup_old_events()
                    last_cleanup_time = current_time
            
            except UnicodeDecodeError:
                # Handle decoding errors gracefully
                write_log("WARNING: Unicode decode error on serial port")
                continue
            
            except Exception as e:
                write_log(f"ERROR in serial read: {str(e)}")
                break
    
    except serial.SerialException as e:
        write_log(f"FATAL: Could not open serial port {serial_port}")
        print(f"\n[FATAL ERROR] {str(e)}")
        print("\nTroubleshooting:")
        print("1. Verify the serial port name is correct")
        print("2. Ensure the ESP32-S3 is connected via USB")
        print("3. Check if the driver for your USB chip is installed")
        print("4. On Windows, check Device Manager for the COM port")
        print("5. On Linux, check /dev/ for ttyUSB* or ttyACM* devices")
        print("6. Verify the ESP32 firmware is running and broadcasting on serial")
        sys.exit(1)
    
    finally:
        # Ensure serial port is closed cleanly
        if 'ser' in locals() and ser.is_open:
            ser.close()
            write_log("Serial port closed")
        
        print("\n" + "="*70)
        write_log("IDS stopped. Graceful shutdown complete.")
        print("="*70)


# ============================================================================
# SCRIPT ENTRY POINT
# ============================================================================

if __name__ == "__main__":
    main()