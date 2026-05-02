#!/usr/bin/env python3
"""
Wi-Fi IDS Edge-to-Cloud Forwarder
===================================
This script monitors Wi-Fi events locally via the ESP32 serial connection
and forwards them to your remote Cloud Server running `app.py`.

Usage:
  python local_forwarder.py COM3 http://YOUR_SERVER_IP:5000/api/ingest

Requirements:
- pip install pyserial requests
"""

import serial
from serial.tools import list_ports
import requests
import sys
import time
from datetime import datetime
import json
import os

# Your secret key must match the one configured on your server
API_SECRET_KEY = os.environ.get("IDS_API_SECRET", "super-secret-key-change-me")

# Thresholds for detection before sending via Cloud
DEAUTH_THRESHOLD = 5
deauth_tracker = {}

def parse_serial_data(line):
    try:
        parts = [p.strip() for p in line.split(',')]
        if len(parts) != 5: return None
        evt, src, dst, rssi, ch = parts
        if evt not in ['DEAUTH', 'ASSOC', 'DISAS']: return None
        return {
            'event_type': evt,
            'source_mac': src,
            'dest_mac': dst,
            'rssi': int(rssi),
            'channel': int(ch)
        }
    except:
        return None

def process_and_enrich_event(data):
    """
    Applies the same logic as the local wifi_ids.py to determine ATTACK thresholds.
    Returns the enriched event dict ready to be forwarded.
    """
    evt = data['event_type']
    src = data['source_mac']
    dst = data['dest_mac']
    rssi = data['rssi']
    ch = data['channel']
    timestamp = datetime.now().isoformat()
    
    if evt == 'DEAUTH':
        current_time = datetime.now()
        key = f"{src}-{dst}"
        if key not in deauth_tracker: deauth_tracker[key] = []
        deauth_tracker[key].append(current_time)
        deauth_tracker[key] = [ts for ts in deauth_tracker[key] if (current_time - ts).total_seconds() < 1]
        
        if len(deauth_tracker[key]) >= DEAUTH_THRESHOLD:
            return {
                'timestamp': timestamp,
                'event_type': 'ATTACK',
                'source_mac': src,
                'dest_mac': dst,
                'rssi': rssi,
                'channel': ch,
                'details': f"Deauth attack detected: {len(deauth_tracker[key])} frames/sec"
            }
            
    return {
        'timestamp': timestamp,
        'event_type': evt,
        'source_mac': src,
        'dest_mac': dst,
        'rssi': rssi,
        'channel': ch,
        'details': f"Local event forwarded"
    }

def forward_to_cloud(events_batch, server_url):
    """ Sends a POST request to the remote server """
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {API_SECRET_KEY}'
    }
    payload = {'events': events_batch}
    try:
        response = requests.post(server_url, json=payload, headers=headers, timeout=5)
        if response.status_code == 200:
            print(f"✓ Successfully sent {len(events_batch)} events to cloud.")
        else:
            print(f"⚠ Server returned status {response.status_code}: {response.text}")
    except requests.exceptions.RequestException as e:
        print(f"✗ Connection error to Cloud Server: {e}")

def main():
    if len(sys.argv) < 3:
        print("Usage: python local_forwarder.py <serial_port> <server_url>")
        print("Example: python local_forwarder.py COM3 http://167.99.123.123:5000/api/ingest")
        sys.exit(1)
        
    serial_port = sys.argv[1]
    server_url = sys.argv[2]
    
    print("="*60)
    print("Wi-Fi IDS Edge Forwarder")
    print("="*60)
    print(f"Reading from port : {serial_port}")
    print(f"Forwarding to URL : {server_url}")
    print("="*60)
    
    try:
        ser = serial.Serial(port=serial_port, baudrate=115200, timeout=1)
        print(f"✓ Connected to hardware. Listening for packets...")
        time.sleep(1)
        
        event_buffer = []
        last_send_time = time.time()
        
        while True:
            if ser.in_waiting:
                line = ser.readline().decode('utf-8', errors='ignore').strip()
                if line:
                    data = parse_serial_data(line)
                    if data:
                        enriched = process_and_enrich_event(data)
                        event_buffer.append(enriched)
                        print(f"[{datetime.now().strftime('%H:%M:%S')}] Cached {enriched['event_type']} from {enriched['source_mac']} -> {enriched['dest_mac']}")
            
            # Send batch every 3 seconds or if we accumulate > 10 events
            current_time = time.time()
            if len(event_buffer) > 0 and (current_time - last_send_time > 3 or len(event_buffer) > 10):
                forward_to_cloud(event_buffer, server_url)
                event_buffer = []  # Clear buffer after sending
                last_send_time = current_time
                
    except KeyboardInterrupt:
        print("\nStopping forwarder...")
    except Exception as e:
        print(f"FATAL ERROR: {e}")
    finally:
        if 'ser' in locals() and ser.is_open:
            ser.close()

if __name__ == "__main__":
    main()
