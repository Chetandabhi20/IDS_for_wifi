
# Wi-Fi IDS Testing Guide - Complete Step-by-Step Tutorial
**March 20, 2026**

---

## 🎯 Overview (Your Testing Journey)

You're about to test the Wi-Fi Intrusion Detection System. Here's what will happen:

1. **Upload Firmware** to ESP8266/ESP32-S3 board (5 minutes)
2. **Install Python Dependencies** on your laptop (2 minutes)
3. **Start IDS Monitor** (reads packets from device) (1 minute)
4. **Start Dashboard** (see live data in web browser) (1 minute)
5. **Monitor Network Traffic** and watch events in real-time!

**Total Setup Time:** ~10 minutes

---

## 📋 Prerequisites Checklist

Before starting, make sure you have:

- ✅ Arduino IDE installed on laptop
- ✅ USB cable to connect ESP8266/ESP32-S3 to laptop
- ✅ Python 3.6+ installed (`python --version`)
- ✅ WiFi router running (you mentioned your WiFi is on - perfect!)
- ✅ This project folder downloaded
- ✅ Virtual environment activated (you already have `.venv`)

---

## 🔧 STEP 1: Upload Firmware to Your Board (5 Minutes)

### ❓ Which board do you have?
- **Option A:** ESP8266 (smaller, lower power)
- **Option B:** ESP32-S3 (more powerful)

---

### **OPTION A: For ESP8266 Board**

#### Step 1.1: Add ESP8266 Board Support to Arduino IDE
1. Open **Arduino IDE**
2. Go to **File → Preferences**
3. Find the field: "Additional Boards Manager URLs"
4. Paste this URL:
   ```
   http://arduino.esp8266.com/stable/package_esp8266com_index.json
   ```
5. Click **OK**

#### Step 1.2: Install ESP8266 Board Package
1. Go to **Tools → Board → Boards Manager**
2. Search for: `esp8266`
3. Click on **"esp8266 by ESP8266 Community"** 
4. Click **Install** (wait 2-3 minutes)
5. Click **Close**

#### Step 1.3: Select the Correct Board Settings
1. Go to **Tools → Board** → Select **"Generic ESP8266 Module"**
2. Go to **Tools → Upload Speed** → Select **115200**
3. Go to **Tools → Flash Size** → Select **"4M (1M SPIFFS)"** or **"4M (3M SPIFFS)"**
4. Go to **Tools → Port** → Select your COM port (e.g., **COM3**, **COM4**, etc.)

#### Step 1.4: Open & Upload the Firmware
1. In Arduino IDE: **File → Open**
2. Navigate to: `wifi_ids_mark1\firmware\esp8266_wifi_sniffer.ino`
3. Click **Upload** (⬆️ button at top)
4. **Wait** for the message: `"Leaving... Hard resetting via RTS pin..."` (means SUCCESS!)

---

### **OPTION B: For ESP32-S3 Board**

#### Step 1.1: Add ESP32 Board Support to Arduino IDE
1. Open **Arduino IDE**
2. Go to **File → Preferences**
3. Find the field: "Additional Boards Manager URLs"
4. Paste this URL:
   ```
   https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json
   ```
5. Click **OK**

#### Step 1.2: Install ESP32 Board Package
1. Go to **Tools → Board → Boards Manager**
2. Search for: `esp32`
3. Click on **"ESP32 by Espressif Systems"**
4. Click **Install** (wait 3-4 minutes - it's large)
5. Click **Close**

#### Step 1.3: Select the Correct Board Settings
1. Go to **Tools → Board** → Select **"ESP32-S3"** (or similar)
2. Go to **Tools → Upload Speed** → Select **921600**
3. Go to **Tools → Port** → Select your COM port (e.g., **COM3**, **COM4**, etc.)

#### Step 1.4: Open & Upload the Firmware
1. In Arduino IDE: **File → Open**
2. Navigate to: `wifi_ids_mark1\firmware\esp32_wifi_sniffer.ino`
3. Click **Upload** (⬆️ button at top)
4. **Wait** for the message: `"Leaving... Hard resetting via RTS pin..."` (SUCCESS!)

---

### ✅ Verify Upload Was Successful

After upload completes:

1. **Tools → Serial Monitor** (or press Ctrl+Shift+M)
2. Make sure **baud rate = 115200** (bottom right of Serial Monitor)
3. You should see output like:
   ```
   =====================================================
      ESP8266 Wi-Fi Packet Sniffer - IDS Sensor
      (Testing Phase - Reduced Speed Mode)
   =====================================================

   ✓ Promiscuous mode enabled
   ✓ RX callback registered
   ✓ Monitoring channels 1-13 (2.4GHz)
   ✓ Channel hop interval: 800ms (reduced speed)

   EVENT_TYPE, SOURCE_MAC, DESTINATION_MAC, RSSI, CHANNEL
   -----  LISTENING  -----
   ```

4. **If you see this**, the firmware uploaded successfully! ✅
5. Wait a few seconds - you should start seeing packets like:
   ```
   ASSOC, A1:B2:C3:D4:E5:F6, 11:22:33:44:55:66, -65, 6
   DEAUTH, F6:E5:D4:C3:B2:A1, 66:55:44:33:22:11, -73, 11
   ```

6. **If nothing appears:**
   - Make sure your WiFi router is on (you said it is ✓)
   - RSSI values = signal strength from nearby devices
   - Takes a few seconds to see traffic

---

## 🐍 STEP 2: Install Python Dependencies (2 Minutes)

The project needs 2 libraries: **pyserial** (for USB communication) and **flask** (for web dashboard)

### Step 2.1: Check Your Virtual Environment is Active

Open **PowerShell** and navigate to your project:

```powershell
cd c:\Users\cheta\Desktop\wifi_ids_mark1
```

Your terminal should show:
```
(.venv) C:\Users\cheta\Desktop\wifi_ids_mark1>
```

If you see `(.venv)` at the start = **Virtual environment is active** ✅

If NOT, run:
```powershell
.\.venv\Scripts\Activate.ps1
```

### Step 2.2: Install Required Libraries

```powershell
pip install pyserial flask
```

**Wait** for it to finish. You should see:
```
Successfully installed flask-X.X.X pyserial-X.X.X
```

### ✅ Verify Installation

```powershell
python -c "import serial; import flask; print('✓ All libraries installed correctly')"
```

---

## 🚀 STEP 3: Start the IDS Monitor (1 Minute)

The **IDS Monitor** reads packets from your USB-connected board and logs them.

### Step 3.1: Identify Your Serial Port

**Windows:**
1. Open **Device Manager** (press `Win+X` → Device Manager)
2. Look for **"Ports (COM & LPT)"**
3. Expand it
4. You should see something like:
   - `Silicon Labs CP210x USB to UART Bridge (COM3)` ← **This is your port!**
   - Or `USB Serial Device (COM4)`
   - Or similar

**Remember the COM port number** (e.g., COM3, COM4, etc.)

### Step 3.2: Start the IDS Monitor

In **PowerShell**, run:

```powershell
python wifi_ids.py COM3
```

**Replace `COM3` with YOUR serial port** from Step 3.1

### ✅ Expected Output

You should see:

```
======================================================================
Wi-Fi Intrusion Detection System (IDS) - SERIAL INPUT
======================================================================
Serial Port: COM3
Baud Rate: 115200
Log File: wifi_ids_log.txt
Deauth Attack Threshold: 5 frames/second
======================================================================

Monitoring for events... (Press Ctrl+C to stop)

✓ Connected to COM3
[2026-03-20 14:32:15] IDS started successfully
[2026-03-20 14:32:15] Monitoring interface: COM3
...
```

### ⚠️ Troubleshooting

**❌ Error: "Serial port could not be opened"**
- Check Device Manager - is your board listed?
- Try unplugging USB, waiting 2 seconds, plugging back in
- Try a different USB port on your laptop

**❌ Error: "Could not connect to serial port"**
- Make sure you're using the CORRECT COM port
- Check if Arduino IDE can connect to the same port in Serial Monitor

**❌ Different port names on Linux/Mac:**
- Linux: `/dev/ttyUSB0` or `/dev/ttyACM0` (not COM3)
- Mac: `/dev/cu.usbserial-XXXXX`

---

## 🌐 STEP 4: Start the Flask Dashboard (1 Minute)

The **Flask Dashboard** shows packet events in a beautiful web interface with charts and stats.

### Step 4.1: Open a NEW PowerShell Window

- **Don't close** the IDS Monitor window from Step 3!
- Open **another PowerShell window** (right-click on current one → Open in new window)
- Navigate to project folder again:
  ```powershell
  cd c:\Users\cheta\Desktop\wifi_ids_mark1
  ```

- Activate virtual environment:
  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```

### Step 4.2: Start Flask

```powershell
python app.py
```

### ✅ Expected Output

```
======================================================================
Wi-Fi IDS Flask Dashboard
======================================================================
Database file: wifi_ids_events.db
API Endpoint: http://localhost:5000/api/stats
API Endpoint: http://localhost:5000/api/logs
API Endpoint: http://localhost:5000/api/chart
Dashboard: http://localhost:5000/
======================================================================

Make sure wifi_ids.py is running in another terminal!
Press Ctrl+C to stop the Flask server

 * Serving Flask app 'app'
 * Debug mode: on
 * Running on http://127.0.0.1:5000

Press CTRL+C to quit
```

---

## 🌍 STEP 5: Open the Dashboard in Your Browser (10 Seconds)

### Step 5.1: Open Your Browser

- Open **Chrome**, **Firefox**, **Edge**, or any browser

- Copy-paste this URL:
  ```
  http://localhost:5000
  ```

### ✅ What You Should See

A **dark "hacker theme" dashboard** with:

1. **Green Title:** "⚡ Wi-Fi IDS DASHBOARD"
2. **5 Big Stat Cards:**
   - Total Events
   - Total Attacks (RED text)
   - Total Associations
   - Total Disassociations
   - Total Deauths

3. **24-Hour Chart** (if you've been running for a while)
   - Green bars = normal events
   - Red bars = attacks

4. **Recent Events Table** at bottom
   - Shows last 50 captured packets
   - Color-coded by event type
   - Auto-refreshes every 3 seconds

### ⏳ "Waiting for Data..." Message?

This is normal! The dashboard updates **every 3 seconds**, so:

- Wait 3-5 seconds for data to appear
- Make sure **both IDS Monitor and Flask are running**
- Check the IDS Monitor terminal - is it showing packets?

---

## 📊 STEP 6: Monitor and Test (5-10 Minutes)

Now your system is **LIVE**! Let's verify it's working.

### Activity Test 1: Check for Device Associations

**What to do:**
1. Open WiFi settings on your phone/laptop
2. **Connect to your WiFi network** (or reconnect to it)

**What you should see:**
- In the **IDS Monitor** terminal:
  ```
  [DEVICE JOIN] Client A1:B2:C3:D4:E5:F6 associating with AP...
  ```

- In the **Web Dashboard:**
  - The "Total Associations" card increases by 1
  - New event appears in the Events Table
  - Labels are GREEN or BLUE

### Activity Test 2: Wait for Deauthentication Frames

**What to do:**
1. Just **leave your network running**
2. Other devices connecting/disconnecting will naturally generate frames
3. **Wait 5-10 minutes**

**What you should see:**
- ASSOC, DISAS, and DEAUTH events populate the dashboard
- Chart starts filling with data
- Event counts increase

### Activity Test 3: Force an Attack (OPTIONAL - Advanced)

**Only if you want to test attack detection:**

1. Download free WiFi penetration tool: **Airgeddon** or **aircrack-ng**
2. Run a **deauth attack** on your test network
3. Generate 5+ deauth frames per second

**When attack occurs:**
- You'll see: `[!!! INTRUSION DETECTED !!!]` in terminal
- **RED alert** in dashboard
- "Total Attacks" card increments

💡 **Don't test on networks you don't own!**

---

## 📝 Understanding the Output

### Terminal Output (IDS Monitor window)

```
[DEVICE JOIN] Client A1:B2:C3:D4:E5:F6 associating with AP F6:E5:D4:C3:B2:A1 (RSSI: -65 dBm, Channel: 6)
```

**Breaking this down:**
- **[DEVICE JOIN]** = Event type
- **Client A1:B2:C3:D4:E5:F6** = Device connecting (MAC address)
- **AP F6:E5:D4:C3:B2:A1** = WiFi router (MAC address)
- **RSSI: -65 dBm** = Signal strength (closer = less negative, e.g., -50 is stronger than -80)
- **Channel: 6** = WiFi channel (1-13 available)

### CSV Format (from ESP8266/ESP32)

The firmware sends:
```
ASSOC, A1:B2:C3:D4:E5:F6, F6:E5:D4:C3:B2:A1, -65, 6
```

**Format:** `EVENT_TYPE, SOURCE_MAC, DEST_MAC, RSSI, CHANNEL`

---

## 📂 What Gets Created

After running, you'll see new files appear:

```
wifi_ids_events.db      ← SQLite database (saves all events)
wifi_ids_log.txt        ← Text log file (human-readable)
```

### View the Log File

Open `wifi_ids_log.txt` in any text editor to see:
```
[2026-03-20 14:32:15] IDS started successfully
[2026-03-20 14:32:15] Monitoring interface: COM3
[2026-03-20 14:33:22] [DEVICE JOIN] Client A1:B2:C3:D4:E5:F6...
[2026-03-20 14:34:15] [DEAUTH] Client A1:B2:C3:D4:E5:F6...
```

---

## 🛠️ Troubleshooting Common Issues

### Dashboard Shows "Waiting for data..."
**Cause:** No events detected yet  
**Solutions:**
1. Make sure **IDS Monitor is showing packets** in terminal
2. Wait 5 seconds (auto-refresh is every 3 seconds)
3. Check browser JavaScript console for errors (F12 → Console)
4. Refresh browser (Ctrl+R)

### No Serial Data in Terminal
**Cause:** Firmware not running or serial communication problem  
**Solutions:**
1. Check Arduino Serial Monitor (Tool → Serial Monitor)
2. Verify baud rate = 115200
3. Unplug USB, wait 2 seconds, plug back in
4. Reupload firmware (might be corrupted)

### "Port is in use" Error  
**Cause:** Another program using COM port  
**Solutions:**
1. Close Arduino Serial Monitor if open
2. Close any other serial terminal programs
3. Restart Arduino IDE
4. Restart your computer

### Dashboard API Returns Error
**Cause:** Database not initialized  
**Solutions:**
1. Let IDS Monitor run for 5 seconds to create database
2. Check `wifi_ids_events.db` exists in project folder
3. Delete `wifi_ids_events.db` and restart IDS Monitor (creates fresh database)

### Can't Find COM Port in Device Manager
**Cause:** USB driver not installed  
**Solutions:**
1. **For ESP8266:** Install Silicon Labs CP210x driver
   - Download: https://www.silabs.com/developers/usb-to-uart-bridge-vcp-drivers
   - Install the driver
   - Restart Arduino IDE

2. **For ESP32-S3:** Driver usually included with Arduino IDE
   - Try different USB port on your laptop
   - Update Arduino IDE to latest version

---

## 🎓 Understanding What's Happening Behind the Scenes

### The Data Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                 │
│  WiFi Router        USB Cable      Your Laptop                 │
│  (transmitting)  ─────────────→  (receiving)                   │
│                                       │                         │
│                                       ├→ ESP8266/ESP32          │
│                                       │  (packet sniffer)       │
│                                       │  Captures frames        │
│                                       │                         │
│                                       └→ Sends CSV via Serial   │
│                                          115200 baud            │
│                                          │                      │
│                      ┌──────────────────┘                       │
│                      │                                          │
│                      └→ wifi_ids.py (IDS Monitor)               │
│                         - Parses CSV                            │
│                         - Detects events (ASSOC/DISAS/DEAUTH)   │
│                         - Stores in SQLite database             │
│                         - Logs to file                          │
│                         │                                       │
│                         └→ app.py (Flask Dashboard)             │
│                            - Reads database                     │
│                            - Serves web page                    │
│                            - REST API endpoints                 │
│                            │                                    │
│                            └→ Browser (http://localhost:5000)   │
│                               Shows live dashboard              │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### What Each Event Means

| Event Type | Meaning | What It Shows |
|-----------|---------|--------------|
| **ASSOC** | Device joining WiFi | Client connects to AP |
| **DISAS** | Device leaving WiFi | Client disconnects from AP |
| **DEAUTH** | Single deauth frame | Disconnection request (normal or attack) |
| **ATTACK** | Multiple deauths/sec | Potential intrusion detected! |

---

## ✅ Testing Complete!

Once you see:
1. ✅ Firmware uploaded successfully
2. ✅ IDS Monitor showing packets
3. ✅ Flask Dashboard running at localhost:5000
4. ✅ Events appearing in dashboard

**Your Wi-Fi IDS system is WORKING!** 🎉

---

## 🔄 Next Steps

### To Stop Testing
1. Press **Ctrl+C** in Flask window
2. Press **Ctrl+C** in IDS Monitor window
3. Both will exit gracefully

### To Restart Later
1. Simply run `python wifi_ids.py COM3` again
2. The database `wifi_ids_events.db` persists all data
3. New events append to existing database

### To Clear All Data
```powershell
# Delete the database to start fresh
Remove-Item wifi_ids_events.db
Remove-Item wifi_ids_log.txt
```

---

## 📞 Need Help?

Common questions:

**Q: How long will this keep running?**  
A: Forever! Until you press Ctrl+C. No time limit.

**Q: Can I move my laptop around and it still works?**  
A: Yes! As long as USB connection stays alive.

**Q: Why does it say "Testing Phase - Reduced Speed"?**  
A: Channel hopping speed is 800ms instead of 300ms for stability during testing.

**Q: Will it detect someone attacking MY WiFi?**  
A: Yes! If someone runs a deauthentication attack, you'll see `[!!! INTRUSION DETECTED !!!]` message.

**Q: Can I use this to monitor my home WiFi?**  
A: Yes, this is perfect for home network security monitoring!

---

**Good luck with your testing! Let me know if you hit any snags.** 🚀

