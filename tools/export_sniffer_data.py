#!/usr/bin/env python3
"""
WiFi Sniffer Data Export Utility
Converts serial stream data to various formats for analysis and integration.

Usage:
    python3 export_sniffer_data.py --port COM3 --format csv --output packets.csv
    python3 export_sniffer_data.py --port /dev/ttyUSB0 --format json --output packets.json
    python3 export_sniffer_data.py --port /dev/ttyUSB0 --format sqlite --output sniffer.db
"""

import serial
import argparse
import sys
import json
import csv
import sqlite3
from datetime import datetime
from pathlib import Path

class DataExporter:
    def __init__(self, port, baudrate=115200, format='csv', output_file=None):
        """Initialize serial connection and output file"""
        try:
            self.ser = serial.Serial(port, baudrate, timeout=1)
            print(f"[✓] Connected to {port} at {baudrate} baud")
        except serial.SerialException as e:
            print(f"[✗] Failed to open {port}: {e}")
            sys.exit(1)
        
        self.format = format
        self.output_file = output_file or f"packets_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.packet_count = 0
        
        # Initialize handlers based on format
        if format == 'csv':
            self.setup_csv()
        elif format == 'json':
            self.setup_json()
        elif format == 'sqlite':
            self.setup_sqlite()
        elif format == 'pcap':
            print("[!] PCAP format requires scapy. Install: pip install scapy")
            self.setup_pcap()
        else:
            print(f"[✗] Unknown format: {format}")
            sys.exit(1)
    
    # =========================================================================
    # CSV EXPORT
    # =========================================================================
    
    def setup_csv(self):
        """Initialize CSV writer"""
        self.csv_file = open(f"{self.output_file}.csv", 'w', newline='')
        self.csv_writer = csv.DictWriter(
            self.csv_file,
            fieldnames=['timestamp', 'event_type', 'source_mac', 'dest_mac', 'rssi', 'channel']
        )
        self.csv_writer.writeheader()
        print(f"[✓] CSV output: {self.output_file}.csv")
    
    def export_csv(self, packet):
        """Write packet to CSV"""
        if packet:
            self.csv_writer.writerow({
                'timestamp': packet['timestamp'],
                'event_type': packet['event_type'],
                'source_mac': packet['src_mac'],
                'dest_mac': packet['dest_mac'],
                'rssi': packet['rssi'],
                'channel': packet['channel']
            })
    
    def csv_finalize(self):
        """Close CSV file"""
        self.csv_file.close()
        print(f"[✓] Saved {self.packet_count} packets to CSV")
    
    # =========================================================================
    # JSON EXPORT
    # =========================================================================
    
    def setup_json(self):
        """Initialize JSON output"""
        self.packets_json = []
        print(f"[✓] JSON output: {self.output_file}.json")
    
    def export_json(self, packet):
        """Add packet to JSON buffer"""
        if packet:
            self.packets_json.append({
                'timestamp': packet['timestamp'],
                'event_type': packet['event_type'],
                'source_mac': packet['src_mac'],
                'destination_mac': packet['dest_mac'],
                'rssi': packet['rssi'],
                'channel': packet['channel']
            })
    
    def json_finalize(self):
        """Write JSON to file"""
        with open(f"{self.output_file}.json", 'w') as f:
            json.dump({
                'metadata': {
                    'total_packets': self.packet_count,
                    'export_time': datetime.now().isoformat(),
                    'format_version': '1.0'
                },
                'packets': self.packets_json
            }, f, indent=2)
        print(f"[✓] Saved {self.packet_count} packets to JSON")
    
    # =========================================================================
    # SQLITE DATABASE EXPORT
    # =========================================================================
    
    def setup_sqlite(self):
        """Initialize SQLite database"""
        self.db_path = f"{self.output_file}.db"
        self.conn = sqlite3.connect(self.db_path)
        self.cursor = self.conn.cursor()
        
        # Create table with useful indices
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS packets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                event_type TEXT NOT NULL,
                source_mac TEXT NOT NULL,
                dest_mac TEXT NOT NULL,
                rssi INTEGER,
                channel INTEGER,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create indices for common queries
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_src_mac ON packets(source_mac)')
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_event_type ON packets(event_type)')
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_channel ON packets(channel)')
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_timestamp ON packets(timestamp)')
        
        self.conn.commit()
        print(f"[✓] SQLite output: {self.output_file}.db")
    
    def export_sqlite(self, packet):
        """Insert packet into SQLite"""
        if packet:
            self.cursor.execute('''
                INSERT INTO packets (timestamp, event_type, source_mac, dest_mac, rssi, channel)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                packet['timestamp'],
                packet['event_type'],
                packet['src_mac'],
                packet['dest_mac'],
                packet['rssi'],
                packet['channel']
            ))
    
    def sqlite_finalize(self):
        """Close SQLite connection"""
        self.conn.commit()
        self.conn.close()
        print(f"[✓] Saved {self.packet_count} packets to SQLite database")
        self.print_sqlite_stats()
    
    def print_sqlite_stats(self):
        """Print statistics from SQLite database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Event type distribution
        cursor.execute('SELECT event_type, COUNT(*) FROM packets GROUP BY event_type')
        print("\nEvent Distribution:")
        for event_type, count in cursor.fetchall():
            print(f"  {event_type}: {count}")
        
        # Top MAC addresses
        cursor.execute('''
            SELECT source_mac, COUNT(*) as count 
            FROM packets 
            GROUP BY source_mac 
            ORDER BY count DESC 
            LIMIT 5
        ''')
        print("\nTop 5 Source MACs:")
        for mac, count in cursor.fetchall():
            print(f"  {mac}: {count} packets")
        
        conn.close()
    
    # =========================================================================
    # PCAP EXPORT (for Wireshark)
    # =========================================================================
    
    def setup_pcap(self):
        """Initialize PCAP writer"""
        try:
            from scapy.all import PcapWriter
            self.pcap_writer = PcapWriter(f"{self.output_file}.pcap", append=False, sync=True)
            print(f"[✓] PCAP output: {self.output_file}.pcap")
        except ImportError:
            print("[✗] scapy not installed. Install: pip install scapy")
            sys.exit(1)
    
    def export_pcap(self, packet):
        """Export packet to PCAP (requires scapy)"""
        # Note: PCAP export requires IP layer which we don't have
        # This is a placeholder for future enhancement
        pass
    
    def pcap_finalize(self):
        """Close PCAP file"""
        try:
            self.pcap_writer.close()
            print(f"[✓] Saved {self.packet_count} packets to PCAP")
        except:
            pass
    
    # =========================================================================
    # PARSING
    # =========================================================================
    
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
    
    # =========================================================================
    # MAIN LOOP
    # =========================================================================
    
    def run(self):
        """Main loop: read and export serial data"""
        print("\nCapturing packets... (Press Ctrl+C to stop)\n")
        
        export_func = getattr(self, f"export_{self.format}")
        
        try:
            while True:
                if self.ser.in_waiting:
                    line = self.ser.readline().decode('utf-8', errors='ignore')
                    packet = self.parse_line(line)
                    if packet:
                        export_func(packet)
                        self.packet_count += 1
                        
                        if self.packet_count % 100 == 0:
                            print(f"[{self.packet_count}] packets captured...")
        
        except KeyboardInterrupt:
            print("\n\nStopped by user.")
        
        finally:
            finalize_func = getattr(self, f"{self.format}_finalize")
            finalize_func()
            self.ser.close()
            print("Serial connection closed.")


def main():
    parser = argparse.ArgumentParser(
        description='Export Wi-Fi sniffer data to various formats'
    )
    parser.add_argument('--port', '-p', required=True,
                       help='Serial port (e.g., /dev/ttyUSB0 or COM3)')
    parser.add_argument('--baud', '-b', type=int, default=115200,
                       help='Baud rate (default: 115200)')
    parser.add_argument('--format', '-f', default='csv',
                       choices=['csv', 'json', 'sqlite', 'pcap'],
                       help='Output format (default: csv)')
    parser.add_argument('--output', '-o',
                       help='Output file path (without extension)')
    
    args = parser.parse_args()
    
    exporter = DataExporter(args.port, args.baud, args.format, args.output)
    exporter.run()


if __name__ == '__main__':
    main()
