#!/usr/bin/env python3
"""
Test Utility for ESP32-S3 Wi-Fi IDS Serial Communication
=========================================================

This utility helps verify that the ESP32-S3 is correctly connected and 
sending data in the expected format.

Usage:
    python3 test_serial_connection.py /dev/ttyACM0
    python3 test_serial_connection.py COM3
"""

import serial
import sys
import time
from serial.tools import list_ports


def list_available_ports():
    """List all available serial ports."""
    ports = []
    for port in list_ports.comports():
        ports.append(port.device)
    return ports


def test_connection(port_name, baudrate=115200, timeout=3):
    """Test serial connection and verify data format."""
    
    print(f"\n{'=' * 70}")
    print(f"Testing Serial Connection: {port_name}")
    print(f"{'=' * 70}\n")
    
    try:
        # Try to connect
        print(f"[*] Attempting to connect to {port_name} at {baudrate} baud...")
        ser = serial.Serial(port_name, baudrate=baudrate, timeout=1)
        
        print(f"[✓] SUCCESS: Connected to {port_name}")
        print(f"[*] Waiting for data from ESP32-S3 (10 seconds)...\n")
        
        # Data collection and validation
        valid_lines = 0
        invalid_lines = 0
        events = {'ASSOC': 0, 'DISAS': 0, 'DEAUTH': 0}
        start_time = time.time()
        
        print("Received Data:")
        print("-" * 70)
        
        while time.time() - start_time < timeout:
            if ser.in_waiting:
                try:
                    line = ser.readline().decode('utf-8', errors='ignore').strip()
                    
                    if line:
                        print(f"  {line}")
                        
                        # Validate format
                        parts = [p.strip() for p in line.split(',')]
                        
                        if len(parts) == 5:
                            event_type, src_mac, dst_mac, rssi, channel = parts
                            
                            # Validate each field
                            valid = True
                            
                            # Check event type
                            if event_type.upper() not in ['ASSOC', 'DISAS', 'DEAUTH']:
                                valid = False
                            else:
                                events[event_type.upper()] += 1
                            
                            # Check MAC format (basic)
                            if not all(':' in mac for mac in [src_mac, dst_mac]):
                                valid = False
                            
                            # Check RSSI is number
                            try:
                                int(rssi)
                            except ValueError:
                                valid = False
                            
                            # Check channel is number
                            try:
                                ch = int(channel)
                                if ch < 1 or ch > 14:
                                    valid = False
                            except ValueError:
                                valid = False
                            
                            if valid:
                                valid_lines += 1
                            else:
                                invalid_lines += 1
                        else:
                            invalid_lines += 1
                
                except Exception as e:
                    print(f"  [ERROR] Decode error: {str(e)}")
                    invalid_lines += 1
        
        print("-" * 70)
        ser.close()
        
        print(f"\n[✓] Connection closed\n")
        print(f"Data Statistics:")
        print(f"  Valid Lines:     {valid_lines}")
        print(f"  Invalid Lines:   {invalid_lines}")
        print(f"  ASSOC Events:    {events['ASSOC']}")
        print(f"  DISAS Events:    {events['DISAS']}")
        print(f"  DEAUTH Events:   {events['DEAUTH']}")
        
        if valid_lines > 0:
            print(f"\n[✓] SUCCESS: ESP32-S3 is sending valid data!")
            print(f"[✓] You can now run: python3 wifi_ids.py {port_name}")
            return True
        else:
            print(f"\n[!] WARNING: No valid data received")
            print(f"[!] Verify ESP32-S3 firmware is running and in promiscuous mode")
            return False
    
    except serial.SerialException as e:
        print(f"\n[✗] ERROR: Could not connect to {port_name}")
        print(f"  Exception: {str(e)}\n")
        
        print("Troubleshooting:")
        print("  1. Verify the port name is correct")
        print("  2. Ensure ESP32-S3 is connected via USB")
        print("  3. Check Device Manager (Windows) or lsusb (Linux)")
        print("  4. Try installing USB driver (CH340 common)")
        print("  5. Try a different USB port")
        return False
    
    except Exception as e:
        print(f"\n[✗] UNEXPECTED ERROR: {str(e)}")
        return False


def main():
    """Main function."""
    
    # Check for port argument
    if len(sys.argv) < 2:
        print("Usage: python3 test_serial_connection.py <serial_port>")
        print("\nAvailable Serial Ports:")
        
        available = list_available_ports()
        if available:
            for port in available:
                print(f"  - {port}")
        else:
            print("  (No serial ports detected)")
        
        print("\nExamples:")
        print("  python3 test_serial_connection.py /dev/ttyACM0    (Linux)")
        print("  python3 test_serial_connection.py /dev/ttyUSB0    (Linux)")
        print("  python3 test_serial_connection.py COM3             (Windows)")
        print("  python3 test_serial_connection.py /dev/cu.usbmodem14201  (macOS)")
        
        sys.exit(1)
    
    port = sys.argv[1]
    success = test_connection(port, timeout=10)
    
    if success:
        print("\n" + "=" * 70)
        print("TEST PASSED - Your setup is ready!")
        print("=" * 70)
        sys.exit(0)
    else:
        print("\n" + "=" * 70)
        print("TEST FAILED - Check the troubleshooting steps above")
        print("=" * 70)
        sys.exit(1)


if __name__ == "__main__":
    main()
