#!/usr/bin/env python3
"""
Wi-Fi IDS - System Verification Script
========================================
This script checks if your system is properly configured to run the IDS.

Usage: python3 verify_setup.py
"""

import sys
import subprocess
import os

def print_header(text):
    """Print formatted header"""
    print("\n" + "="*70)
    print(f"  {text}")
    print("="*70)

def print_status(check_name, status, message=""):
    """Print check status"""
    status_symbol = "✓" if status else "✗"
    status_text = "PASS" if status else "FAIL"
    print(f"[{status_symbol}] {check_name}: {status_text}")
    if message:
        print(f"    → {message}")

def check_root():
    """Check if running as root"""
    return os.geteuid() == 0

def check_python_version():
    """Check Python version"""
    version = sys.version_info
    return version.major == 3 and version.minor >= 6

def check_scapy():
    """Check if Scapy is installed"""
    try:
        import scapy
        return True, scapy.__version__
    except ImportError:
        return False, None

def check_aircrack():
    """Check if aircrack-ng suite is installed"""
    try:
        result = subprocess.run(['which', 'airmon-ng'], 
                              capture_output=True, text=True)
        return result.returncode == 0
    except:
        return False

def check_wireless_interface():
    """Check for wireless interfaces"""
    try:
        result = subprocess.run(['iwconfig'], 
                              capture_output=True, text=True, stderr=subprocess.STDOUT)
        output = result.stdout
        
        interfaces = []
        for line in output.split('\n'):
            if 'IEEE 802.11' in line:
                interface = line.split()[0]
                interfaces.append(interface)
        
        return interfaces
    except:
        return []

def check_monitor_mode():
    """Check if any interface is in monitor mode"""
    try:
        result = subprocess.run(['iwconfig'], 
                              capture_output=True, text=True, stderr=subprocess.STDOUT)
        output = result.stdout
        
        monitor_interfaces = []
        for line in output.split('\n'):
            if 'Mode:Monitor' in line:
                interface = line.split()[0]
                monitor_interfaces.append(interface)
        
        return monitor_interfaces
    except:
        return []

def main():
    """Main verification function"""
    print_header("Wi-Fi IDS System Verification")
    
    all_checks_passed = True
    
    # Check 1: Root privileges
    print("\n[1] Checking Root Privileges...")
    is_root = check_root()
    if is_root:
        print_status("Root Access", True, "Running with sudo/root privileges")
    else:
        print_status("Root Access", False, "Please run with: sudo python3 verify_setup.py")
        all_checks_passed = False
    
    # Check 2: Python version
    print("\n[2] Checking Python Version...")
    py_version = check_python_version()
    version_str = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    if py_version:
        print_status("Python Version", True, f"Version {version_str} (OK)")
    else:
        print_status("Python Version", False, f"Version {version_str} (Need 3.6+)")
        all_checks_passed = False
    
    # Check 3: Scapy
    print("\n[3] Checking Scapy Installation...")
    scapy_installed, scapy_version = check_scapy()
    if scapy_installed:
        print_status("Scapy Library", True, f"Version {scapy_version} installed")
    else:
        print_status("Scapy Library", False, "Not installed")
        print("    → Install with: sudo apt install python3-scapy")
        all_checks_passed = False
    
    # Check 4: Aircrack-ng
    print("\n[4] Checking Aircrack-ng Suite...")
    aircrack_installed = check_aircrack()
    if aircrack_installed:
        print_status("Aircrack-ng", True, "airmon-ng found")
    else:
        print_status("Aircrack-ng", False, "Not installed")
        print("    → Install with: sudo apt install aircrack-ng")
        all_checks_passed = False
    
    # Check 5: Wireless interfaces
    print("\n[5] Checking Wireless Interfaces...")
    interfaces = check_wireless_interface()
    if interfaces:
        print_status("Wireless Interfaces", True, f"Found {len(interfaces)} interface(s)")
        for iface in interfaces:
            print(f"    → {iface}")
    else:
        print_status("Wireless Interfaces", False, "No wireless interfaces found")
        print("    → Check VM network adapter settings")
        print("    → Ensure adapter is in 'Bridged' mode")
        all_checks_passed = False
    
    # Check 6: Monitor mode
    print("\n[6] Checking Monitor Mode Status...")
    monitor_interfaces = check_monitor_mode()
    if monitor_interfaces:
        print_status("Monitor Mode", True, f"Found {len(monitor_interfaces)} interface(s) in monitor mode")
        for iface in monitor_interfaces:
            print(f"    → {iface} (READY TO USE)")
    else:
        print_status("Monitor Mode", False, "No interfaces in monitor mode")
        print("    → Enable with: sudo airmon-ng start wlan0")
        print("    → (This is OK if you haven't enabled it yet)")
    
    # Final summary
    print_header("Verification Summary")
    
    if all_checks_passed:
        print("\n✓ ALL CRITICAL CHECKS PASSED!")
        print("\nYour system is ready to run the Wi-Fi IDS.")
        
        if monitor_interfaces:
            print(f"\nTo start the IDS, run:")
            print(f"    sudo python3 wifi_ids.py {monitor_interfaces[0]}")
        else:
            print("\nNext steps:")
            print("1. Enable monitor mode: sudo airmon-ng start wlan0")
            print("2. Run the IDS: sudo python3 wifi_ids.py wlan0mon")
    else:
        print("\n✗ SOME CHECKS FAILED")
        print("\nPlease fix the issues above before running the IDS.")
        print("Refer to SETUP_GUIDE.md for detailed instructions.")
    
    print("\n" + "="*70 + "\n")
    
    return 0 if all_checks_passed else 1

if __name__ == "__main__":
    sys.exit(main())