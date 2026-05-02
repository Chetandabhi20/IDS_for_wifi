#!/usr/bin/env python3
"""
Wi-Fi IDS Simulator - Generates simulated ESP32-S3 serial data
===============================================================

This utility simulates the ESP32-S3 serial output for testing the wifi_ids.py
script without requiring actual hardware.

It creates a virtual serial port pair (on Linux/macOS) or simulates data
(on Windows).

Usage:
    # Test the parser by piping simulated data
    python3 simulate_esp32.py | python3 wifi_ids.py COM3
    
    # Or just generate sample data
    python3 simulate_esp32.py --duration 30
"""

import sys
import time
import random
import argparse
from datetime import datetime


def generate_random_mac():
    """Generate a random MAC address."""
    return ':'.join([f'{random.randint(0, 255):02X}' for _ in range(6)])


def generate_random_rssi():
    """Generate a realistic RSSI value (dBm)."""
    return random.randint(-90, -30)


def generate_random_channel():
    """Generate a random Wi-Fi channel (1-13 for 2.4GHz)."""
    return random.randint(1, 13)


def simulate_normal_activity(event_count=20):
    """Simulate normal Wi-Fi activity."""
    events = []
    
    for _ in range(event_count):
        event_type = random.choice(['ASSOC', 'DISAS', 'DEAUTH'])
        src_mac = generate_random_mac()
        dst_mac = generate_random_mac()
        rssi = generate_random_rssi()
        channel = generate_random_channel()
        
        events.append(f"{event_type}, {src_mac}, {dst_mac}, {rssi}, {channel}")
    
    return events


def simulate_attack_scenario():
    """Simulate a deauthentication attack (rapid deauth frames)."""
    events = []
    
    # Setup: Client associates with AP
    client_mac = generate_random_mac()
    ap_mac = generate_random_mac()
    
    events.append(f"ASSOC, {client_mac}, {ap_mac}, {generate_random_rssi()}, {generate_random_channel()}")
    
    # Normal activity
    for _ in range(3):
        events.append(f"DEAUTH, {generate_random_mac()}, {generate_random_mac()}, {generate_random_rssi()}, {generate_random_channel()}")
    
    # ATTACK: 7 deauth frames from same source to same destination within 1 second
    attacker_mac = generate_random_mac()
    target_mac = generate_random_mac()
    channel = generate_random_channel()
    
    for i in range(7):
        rssi = random.randint(-80, -50)  # Strong signal (close range attack)
        events.append(f"DEAUTH, {attacker_mac}, {target_mac}, {rssi}, {channel}")
    
    # More normal activity after attack
    for _ in range(5):
        events.append(f"DISAS, {generate_random_mac()}, {generate_random_mac()}, {generate_random_rssi()}, {generate_random_channel()}")
    
    return events


def print_events(events, delay=0.5):
    """Print events to stdout with realistic timing."""
    for event in events:
        print(event)
        sys.stdout.flush()
        time.sleep(delay)


def main():
    """Main simulator function."""
    
    parser = argparse.ArgumentParser(
        description='Simulate ESP32-S3 Wi-Fi sniffer serial output'
    )
    parser.add_argument(
        '--duration',
        type=int,
        default=30,
        help='Duration in seconds (default: 30)'
    )
    parser.add_argument(
        '--delay',
        type=float,
        default=0.5,
        help='Delay between events in seconds (default: 0.5)'
    )
    parser.add_argument(
        '--scenario',
        choices=['normal', 'attack', 'mixed'],
        default='mixed',
        help='Simulation scenario (default: mixed)'
    )
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Show simulation info on stderr'
    )
    
    args = parser.parse_args()
    
    if args.verbose:
        print("\n" + "="*70, file=sys.stderr)
        print("ESP32-S3 Wi-Fi Sniffer Simulator", file=sys.stderr)
        print("="*70, file=sys.stderr)
        print(f"Scenario:     {args.scenario}", file=sys.stderr)
        print(f"Duration:     {args.duration} seconds", file=sys.stderr)
        print(f"Event Delay:  {args.delay} seconds", file=sys.stderr)
        print("="*70, file=sys.stderr)
        print("Output Format: EVENT_TYPE, SOURCE_MAC, DESTINATION_MAC, RSSI, CHANNEL", file=sys.stderr)
        print("="*70 + "\n", file=sys.stderr)
    
    try:
        start_time = time.time()
        events_sent = 0
        
        if args.scenario == 'normal':
            # Generate normal events for the duration
            while time.time() - start_time < args.duration:
                events = simulate_normal_activity(event_count=1)
                print_events(events, delay=args.delay)
                events_sent += len(events)
        
        elif args.scenario == 'attack':
            # Simulate multiple attacks
            while time.time() - start_time < args.duration:
                events = simulate_attack_scenario()
                print_events(events, delay=args.delay / 2)  # Faster for attack
                events_sent += len(events)
                time.sleep(3)  # Pause between attacks
        
        elif args.scenario == 'mixed':
            # Mix of normal activity and attacks
            while time.time() - start_time < args.duration:
                if random.random() < 0.7:  # 70% normal activity
                    events = simulate_normal_activity(event_count=random.randint(1, 3))
                else:  # 30% attack simulation
                    events = simulate_attack_scenario()
                
                print_events(events, delay=args.delay / 2)
                events_sent += len(events)
        
        if args.verbose:
            elapsed = time.time() - start_time
            print(f"\nSimulation ended.", file=sys.stderr)
            print(f"Events sent:  {events_sent}", file=sys.stderr)
            print(f"Time elapsed: {elapsed:.1f} seconds", file=sys.stderr)
            print(f"Event rate:   {events_sent / elapsed:.1f} events/sec", file=sys.stderr)
    
    except KeyboardInterrupt:
        if args.verbose:
            elapsed = time.time() - start_time
            print(f"\n\nSimulation interrupted.", file=sys.stderr)
            print(f"Events sent:  {events_sent}", file=sys.stderr)
            print(f"Time elapsed: {elapsed:.1f} seconds", file=sys.stderr)
        sys.exit(0)


if __name__ == "__main__":
    main()
