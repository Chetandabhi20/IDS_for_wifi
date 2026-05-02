# ⚡ Wi-Fi IDS Testing - Quick Reference Card

## 🎯 Quick Summary (TL;DR)

```
1. Upload firmware   → Arduino IDE (3 minutes)
2. Install libs      → pip install pyserial flask (1 minute)
3. Start IDS Monitor → python wifi_ids.py COM3 (1 minute)
4. Start Dashboard   → python app.py (in new terminal) (1 minute)
5. Open browser      → http://localhost:5000
```

**Total Setup: ~10 minutes**

---

## 🔧 Firmware Upload Checklist

### For ESP8266:
- [ ] Arduino IDE → Preferences → Add URL: `http://arduino.esp8266.com/stable/package_esp8266com_index.json`
- [ ] Tools → Board Manager → Install "esp8266 by ESP8266 Community"
- [ ] Tools → Board → Select "Generic ESP8266 Module"
- [ ] Tools → Upload Speed → 115200
- [ ] Tools → Flash Size → 4M (1M SPIFFS)
- [ ] Tools → Port → COM3 (or your port)
- [ ] File → Open → `firmware/esp8266_wifi_sniffer.ino`
- [ ] Click Upload (⬆️)
- [ ] Wait for "Leaving... Hard resetting..." message

### For ESP32-S3:
- [ ] Arduino IDE → Preferences → Add URL: `https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json`
- [ ] Tools → Board Manager → Install "ESP32 by Espressif Systems"
- [ ] Tools → Board → Select "ESP32-S3"
- [ ] Tools → Upload Speed → 921600
- [ ] Tools → Port → COM3 (or your port)
- [ ] File → Open → `firmware/esp32_wifi_sniffer.ino`
- [ ] Click Upload (⬆️)
- [ ] Wait for "Leaving... Hard resetting..." message

---

## 🐍 Python Dependencies

```powershell
# Activate virtual environment
.\.venv\Scripts\Activate.ps1

# Install dependencies
pip install pyserial flask

# Verify installation
python -c "import serial; import flask; print('✓ OK')"
```

---

## 🚀 Two Terminals Required

### Terminal 1: IDS Monitor
```powershell
cd c:\Users\cheta\Desktop\wifi_ids_mark1
.\.venv\Scripts\Activate.ps1
python wifi_ids.py COM3
```

**Expected Output:**
```
✓ Connected to COM3
[DEVICE JOIN] Client A1:B2:C3:D4:E5:F6 ...
[DEAUTH] Client ...
```

### Terminal 2: Flask Dashboard
```powershell
cd c:\Users\cheta\Desktop\wifi_ids_mark1
.\.venv\Scripts\Activate.ps1
python app.py
```

**Expected Output:**
```
Running on http://127.0.0.1:5000
```

---

## 🌐 Access Dashboard

**URL:** `http://localhost:5000`

**What you see:**
- Green "Wi-Fi IDS Dashboard" title
- 5 stat cards (total events, attacks, etc.)
- 24-hour chart (green = normal, red = attacks)
- Recent events table (auto-refreshes every 3 seconds)

---

## 📋 Serial Port Finder (Windows)

1. Open **Device Manager** (Win+X)
2. Expand **"Ports (COM & LPT)"**
3. Look for:
   - `Silicon Labs CP210x USB to UART Bridge (COMx)` ← ESP8266
   - `USB Serial Device (COMx)` ← ESP32-S3

**Use that COMx number** (e.g., COM3) in commands

---

## 🐛 Quick Troubleshooting

| Problem | Solution |
|---------|----------|
| Serial port error | Check Device Manager for actual port name |
| "Waiting for data" | Wait 5 seconds, both terminals must be running |
| No events showing | Make sure WiFi router is on |
| 404 error in browser | Check Flask is running in Terminal 2 |
| Can't upload firmware | Reconnect USB, check correct board selected |

---

## 🎯 Testing Flow

1. **Upload firmware** ✅ (see messages on Serial Monitor)
2. **Terminal 1:** Run `python wifi_ids.py COM3` ✅ (see "Connected")
3. **Terminal 2:** Run `python app.py` ✅ (see "Running on http://127.0.0.1:5000")
4. **Browser:** Open `http://localhost:5000` ✅ (see dashboard)
5. **Wait:** See events appear in dashboard (give it 5-10 seconds)
6. **Connect WiFi:** On phone/laptop, connect to your network → See ASSOC event
7. **Disconnect:** Disconnect from network → See DISAS event

---

## 📁 Project Files

Key files for testing:

```
wifi_ids_mark1/
├── firmware/
│   ├── esp8266_wifi_sniffer.ino    ← Upload THIS
│   └── esp32_wifi_sniffer.ino      ← Or THIS
├── wifi_ids.py                      ← Terminal 1: Run THIS
├── app.py                           ← Terminal 2: Run THIS
├── templates/
│   └── index.html                   ← Dashboard (auto-served)
├── wifi_ids_events.db               ← Created automatically (database)
└── wifi_ids_log.txt                 ← Created automatically (log)
```

---

## ✅ Success Indicators

### Firmware Upload ✅
```
Leaving... Hard resetting via RTS pin...
```

### IDS Monitor Running ✅
```
✓ Connected to COM3
[2026-03-20 14:32:15] IDS started successfully
```

### Flask Running ✅
```
Running on http://127.0.0.1:5000
Press CTRL+C to quit
```

### Dashboard Loaded ✅
- Green title visible
- Stat cards showing 0 or positive numbers
- Events table (even if empty initially)

### Data Flowing ✅
```
EVENT_TYPE, SOURCE_MAC, DESTINATION_MAC, RSSI, CHANNEL
ASSOC, A1:B2:C3:D4:E5:F6, 11:22:33:44:55:66, -65, 6
DEAUTH, F6:E5:D4:C3:B2:A1, 66:55:44:33:22:11, -73, 11
```

---

## 🔐 Security Notes

- ✅ Default runs on `localhost` only (not accessible from network)
- ✅ Database is local SQLite (no cloud storage)
- ✅ Logs are local text files
- ✅ No personal data sent anywhere
- ⚠️ Don't use attack tools on networks you don't own

---

## 📞 Quick Help

**Can't find serial port?**
```powershell
# List all COM ports
[System.IO.Ports.SerialPort]::GetPortNames()
```

**Check if port is being used:**
```powershell
# See what's using COM3
Get-Process | Where-Object {$_.ProcessName -like "*serial*"}
```

**Kill Flask if stuck:**
```powershell
# Stop Flask server
Ctrl+C

# If that doesn't work, restart terminal
```

---

## 🎓 What's Happening

```
WiFi → ESP8266/ESP32 → USB → wifi_ids.py → SQLite → Flask → Browser
(packets)  (sniffer)      (CSV)   (parser)  (storage) (API)  (dashboard)
```

Each WiFi packet = CSV line = stored in database = displayed in dashboard

---

## 🚨 Attack Detection

When **5+ deauth frames per second** are detected:

- Terminal shows: `[!!! INTRUSION DETECTED !!!]`
- Database logs: event_type = 'ATTACK'
- Dashboard shows: RED alert in stat cards

---

## 🔄 Stopping & Restarting

```powershell
# Stop everything
Ctrl+C (in Terminal 1) → Ctrl+C (in Terminal 2)

# Restart everything
python wifi_ids.py COM3    # Terminal 1
python app.py              # Terminal 2 (in new window)
```

Data persists in `wifi_ids_events.db` - won't be lost!

---

## 📊 Output Formats

### Terminal (Human-Readable)
```
[DEVICE JOIN] Client A1:B2:C3:D4:E5:F6 associating with AP 11:22:33:44:55:66 (RSSI: -65 dBm, Channel: 6)
```

### CSV (From Firmware)
```
ASSOC, A1:B2:C3:D4:E5:F6, 11:22:33:44:55:66, -65, 6
```

### Database (SQLite)
```
id | timestamp | event_type | source_mac | dest_mac | rssi | channel | details
1  | 2026-03-20T14:32:15 | ASSOC | A1:B2:C3:D4:E5:F6 | 11:22:33:44:55:66 | -65 | 6 | Device associated
```

### Dashboard (JSON API)
```json
{
  "total_events": 42,
  "total_attacks": 0,
  "total_associations": 15,
  "total_disassociations": 15,
  "total_deauths": 12
}
```

---

## 🎯 Testing Goals for Today

- [ ] Firmware uploads successfully
- [ ] IDS Monitor shows serial data
- [ ] Flask starts without errors
- [ ] Dashboard loads in browser
- [ ] At least 1 event appears in dashboard
- [ ] Device connects to WiFi → See ASSOC event
- [ ] No errors in console

**If all ✅, your Wi-Fi IDS is working!**

---

**Created:** March 20, 2026  
**For:** Testing Phase  
**Status:** Ready to Deploy

