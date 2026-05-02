#!/usr/bin/env python3
"""
ESP32 Wi-Fi Packet Sniffer Serial Parser
Reads and parses the CSV output from the ESP32-S3 sniffer for IDS analysis.

Usage:
    python3 parse_sniffer.py --port /dev/ttyUSB0 --baud 115200
    python3 parse_sniffer.py --port COM3 --baud 115200  (Windows)
"""

import serial
import argparse
import sys
from datetime import datetime
from collections import defaultdict

class SnifferParser:
    def __init__(self, port, baudrate=115200):
        """Initialize serial connection to ESP32"""
        try:
            self.ser = serial.Serial(port, baudrate, timeout=1)
            print(f"[✓] Connected to {port} at {baudrate} baud")
        except serial.SerialException as e:
            print(f"[✗] Failed to open {port}: {e}")
            sys.exit(1)
        
        # Statistics tracking
        self.stats = {
            'DEAUTH': 0,
            'DISASSOC': 0,
            'ASSOC_REQ': 0,
            'total': 0
        }
        self.mac_activity = defaultdict(lambda: {'deauth': 0, 'disassoc': 0, 'assoc': 0})
    
    def parse_mac(self, mac_str):
        """Convert MAC string 'XX:XX:XX:XX:XX:XX' to tuple for easier handling"""
        return tuple(int(x, 16) for x in mac_str.split(':'))
    
    def parse_line(self, line):
        """
        Parse a single CSV line from the sniffer output.
        Format: EVENT_TYPE, SOURCE_MAC, DESTINATION_MAC, RSSI, CHANNEL
        """
        line = line.strip()
        
        # Skip header lines and empty lines
        if not line or ',' not in line or 'EVENT_TYPE' in line or '-' in line:
            return None
        
        try:
            parts = [p.strip() for p in line.split(',')]
            if len(parts) != 5:
                return None
            
            event_type, src_mac, dest_mac, rssi, channel = parts
            
            # Validate MAC address format
            if len(src_mac.split(':')) != 6 or len(dest_mac.split(':')) != 6:
                return None
            
            # Validate numeric fields
            rssi = int(rssi)
            channel = int(channel)
            
            return {
                'event_type': event_type,
                'src_mac': src_mac,
                'dest_mac': dest_mac,
                'rssi': rssi,
                'channel': channel,
                'timestamp': datetime.now().isoformat()
            }
        
        except (ValueError, IndexError):
            return None
    
    def process_packet(self, packet):
        """Process and analyze a parsed packet"""
        if not packet:
            return
        
        event_type = packet['event_type']
        src_mac = packet['src_mac']
        
        # Update statistics
        if event_type in self.stats:
            self.stats[event_type] += 1
        self.stats['total'] += 1
        
        # Track per-MAC activity
        if event_type == 'DEAUTH':
            self.mac_activity[src_mac]['deauth'] += 1
        elif event_type == 'DISASSOC':
            self.mac_activity[src_mac]['disassoc'] += 1
        elif event_type == 'ASSOC_REQ':
            self.mac_activity[src_mac]['assoc'] += 1
        
        # IDS Alert Heuristics
        # Flag rapid deauthentication frames (potential deauth attack)
        if event_type == 'DEAUTH' and packet['rssi'] > -50:
            print(f"[!] ALERT: High-strength DEAUTH from {src_mac} (RSSI: {packet['rssi']})")
        
        # Print packet in readable format
        print(f"[{packet['timestamp']}] {event_type:10} | "
              f"SRC: {src_mac}  DEST: {packet['dest_mac']}  "
              f"RSSI: {packet['rssi']:4d} dBm  CH: {packet['channel']}")
    
    def print_stats(self):
        """Display collected statistics"""
        print("\n" + "="*70)
        print("SNIFFER STATISTICS")
        print("="*70)
        print(f"Total Packets:        {self.stats['total']}")
        print(f"Deauthentication:     {self.stats['DEAUTH']}")
        print(f"Disassociation:       {self.stats['DISASSOC']}")
        print(f"Association Request:  {self.stats['ASSOC_REQ']}")
        
        if self.mac_activity:
            print("\nMost Active MAC Addresses:")
            sorted_macs = sorted(self.mac_activity.items(),
                               key=lambda x: sum(x[1].values()),
                               reverse=True)[:5]
            for mac, activity in sorted_macs:
                total = sum(activity.values())
                print(f"  {mac}: {total} events (DEAUTH: {activity['deauth']}, "
                      f"DISASSOC: {activity['disassoc']}, ASSOC: {activity['assoc']})")
    
    def run(self):
        """Main loop: read and parse serial data"""
        print("\nListening for packets... (Press Ctrl+C to stop)\n")
        
        try:
            while True:
                if self.ser.in_waiting:
                    line = self.ser.readline().decode('utf-8', errors='ignore')
                    packet = self.parse_line(line)
                    self.process_packet(packet)
        
        except KeyboardInterrupt:
            print("\n\nStopped by user.")
            self.print_stats()
        
        finally:
            self.ser.close()
            print("Serial connection closed.")


def main():
    parser = argparse.ArgumentParser(
        description='Parse and analyze ESP32 Wi-Fi sniffer output'
    )
    parser.add_argument('--port', '-p', required=True,
                       help='Serial port (e.g., /dev/ttyUSB0 or COM3)')
    parser.add_argument('--baud', '-b', type=int, default=115200,
                       help='Baud rate (default: 115200)')
    
    args = parser.parse_args()
    
    sniffer = SnifferParser(args.port, args.baud)
    sniffer.run()


if __name__ == '__main__':
    main()
