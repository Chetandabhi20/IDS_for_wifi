/*
 * ESP32-S3 Wi-Fi Packet Sniffer for Intrusion Detection System
 * 
 * Purpose: Captures raw 802.11 Management frames in promiscuous mode,
 *          filters for specific event types, and logs to Serial for
 *          host-side analysis.
 *
 * Key Features:
 * - Promiscuous mode packet capture
 * - Non-blocking channel hopping (1-13 @ 2.4GHz)
 * - Management frame filtering (Association Request, Disassociation, Deauthentication)
 * - Memory-safe callback processing
 * - CSV output format for easy parsing
 */

#include <esp_wifi.h>
#include <WiFi.h>

// ============================================================================
// FRAME TYPE AND SUBTYPE DEFINITIONS (802.11 Standard)
// ============================================================================

// Frame Type field (bits 3-2 of Frame Control)
#define FRAME_TYPE_MANAGEMENT         0x00
#define FRAME_TYPE_CONTROL            0x01
#define FRAME_TYPE_DATA               0x02

// Management Frame Subtypes (bits 7-4 of Frame Control)
#define MGMT_SUBTYPE_ASSOC_REQUEST    0x00
#define MGMT_SUBTYPE_ASSOC_RESPONSE   0x01
#define MGMT_SUBTYPE_REASSOC_REQUEST  0x02
#define MGMT_SUBTYPE_REASSOC_RESPONSE 0x03
#define MGMT_SUBTYPE_PROBE_REQUEST    0x04
#define MGMT_SUBTYPE_PROBE_RESPONSE   0x05
#define MGMT_SUBTYPE_DISASSOCIATION   0x0A
#define MGMT_SUBTYPE_AUTHENTICATION   0x0B
#define MGMT_SUBTYPE_DEAUTHENTICATION 0x0C

// ============================================================================
// CONSTANTS
// ============================================================================

// Serial communication
#define SERIAL_BAUD_RATE              115200

// Channel hopping parameters
// REDUCED SPEED: 800ms between channel changes (Testing Phase)
// Original: 300ms for faster scanning
#define CHANNEL_HOP_INTERVAL_MS        800      // Milliseconds between channel changes (reduced for testing)
#define MIN_CHANNEL                    1        // 2.4GHz minimum
#define MAX_CHANNEL                    13       // 2.4GHz maximum

// ============================================================================
// GLOBAL VARIABLES
// ============================================================================

// Channel hopping state
unsigned long lastChannelHopTime = 0;
uint8_t currentChannel = 1;

// Packet statistics (optional, for debugging)
uint32_t totalPacketsReceived = 0;
uint32_t managementFramesFiltered = 0;
uint32_t targetEventsCaptured = 0;

// ============================================================================
// FORWARD DECLARATIONS
// ============================================================================

void wifiSnifferCallback(void* buf, wifi_promiscuous_pkt_type_t type);
void performChannelHop(void);
void printMacAddress(uint8_t* mac);

// ============================================================================
// SETUP FUNCTION
// ============================================================================

void setup() {
  // Initialize Serial communication at 115200 baud
  Serial.begin(SERIAL_BAUD_RATE);
  delay(100);
  
  Serial.println("\n=====================================================");
  Serial.println("   ESP32-S3 Wi-Fi Packet Sniffer - IDS Sensor");
  Serial.println("   (Testing Phase - Reduced Speed Mode)");
  Serial.println("=====================================================");
  Serial.println();
  
  // Initialize Wi-Fi stack in Station mode (not connected to any network)
  // MODE: WIFI_MODE_STA = Station mode
  // This starts the Wi-Fi hardware without connecting to an AP
  WiFi.mode(WIFI_MODE_STA);
  WiFi.disconnect(false);  // Turn off WiFi radio to prevent automatic scanning
  
  delay(100);
  
  // =========================================================================
  // PROMISCUOUS MODE INITIALIZATION
  // =========================================================================
  // Promiscuous mode allows the ESP32 to capture ALL frames on the current
  // channel, not just frames addressed to this device.
  
  esp_err_t enableResult = esp_wifi_set_promiscuous(true);
  if (enableResult != ESP_OK) {
    Serial.printf("ERROR: Failed to enable promiscuous mode (code: %d)\n", enableResult);
    while(1) { delay(1000); }  // Halt on critical error
  }
  
  // Register the RX callback: this function will be invoked for EACH captured packet
  esp_wifi_set_promiscuous_rx_cb(wifiSnifferCallback);
  
  // Set initial channel
  esp_wifi_set_channel(currentChannel, WIFI_SECOND_CHAN_NONE);
  
  Serial.println("✓ Promiscuous mode enabled");
  Serial.println("✓ RX callback registered");
  Serial.println("✓ Monitoring channels 1-13 (2.4GHz)");
  Serial.println();
  Serial.println("EVENT_TYPE, SOURCE_MAC, DESTINATION_MAC, RSSI, CHANNEL");
  Serial.println("-----  LISTENING  -----");
}

// ============================================================================
// MAIN LOOP
// ============================================================================

void loop() {
  // Non-blocking channel hopping implementation
  // This ensures we scan across the full 2.4GHz spectrum without blocking
  // the main loop or missing packets.
  
  unsigned long currentTime = millis();
  
  // Check if it's time to hop to the next channel
  if (currentTime - lastChannelHopTime >= CHANNEL_HOP_INTERVAL_MS) {
    lastChannelHopTime = currentTime;
    performChannelHop();
  }
  
  // Small delay to prevent watchdog timeout
  // The only real work happens in the RX callback (interrupt context)
  delay(10);
}

// ============================================================================
// CHANNEL HOPPING
// ============================================================================

/*
 * performChannelHop()
 * Cycles through Wi-Fi channels 1-13 to capture traffic from the entire
 * 2.4GHz spectrum. This is done via timer (non-blocking).
 */
void performChannelHop(void) {
  // Move to next channel, wrapping around at MAX_CHANNEL
  currentChannel++;
  if (currentChannel > MAX_CHANNEL) {
    currentChannel = MIN_CHANNEL;
  }
  
  // Update the Wi-Fi MAC layer to listen on the new channel
  esp_wifi_set_channel(currentChannel, WIFI_SECOND_CHAN_NONE);
}

// ============================================================================
// PACKET SNIFFER CALLBACK (INTERRUPT CONTEXT)
// ============================================================================

/*
 * wifiSnifferCallback(void* buf, wifi_promiscuous_pkt_type_t type)
 *
 * This callback is invoked by the Wi-Fi hardware driver for EVERY captured
 * frame while in promiscuous mode. The function runs in interrupt context,
 * so it MUST be:
 *   - Fast (minimal processing)
 *   - Non-blocking (no delays, no malloc/free)
 *   - Reentrant-safe (if needed)
 *
 * Parameters:
 *   buf  - Pointer to wifi_promiscuous_pkt_t structure containing the frame
 *   type - Frame type (management, control, data, etc.)
 *
 * The frame structure:
 *   typedef struct {
 *       wifi_pkt_rx_ctrl_t rx_ctrl;  // RX metadata (RSSI, channel, etc.)
 *       uint8_t payload[...];         // 802.11 MAC frame data
 *   } wifi_promiscuous_pkt_t;
 */
void wifiSnifferCallback(void* buf, wifi_promiscuous_pkt_type_t type) {
  // Cast the raw buffer to the proper structure
  wifi_promiscuous_pkt_t *pkt = (wifi_promiscuous_pkt_t *)buf;
  
  // Point to the beginning of the 802.11 frame data
  uint8_t *frame = pkt->payload;
  
  // =========================================================================
  // FRAME CONTROL FIELD PARSING
  // =========================================================================
  // The Frame Control field is the first 2 bytes of any 802.11 MAC frame.
  // Structure (little-endian on ESP32):
  //   Byte 0 (bits 0-7):   [Subtype:4bits][Type:2bits][ProtVer:2bits]
  //   Byte 1 (bits 8-15):  [Flags:8bits]
  //
  // For this sniffer, we care about:
  //   Type (bits 3-2):     0x0 = Management frame
  //   Subtype (bits 7-4):  Various subtypes (see constants above)
  
  uint16_t frameControl = frame[0] | (frame[1] << 8);
  
  // Extract Type: bits 3-2 of frame control
  // Bitwise operation: shift right by 2, then mask the lowest 2 bits
  uint8_t frameType = (frameControl >> 2) & 0x03;
  
  // Extract Subtype: bits 7-4 of frame control
  // Bitwise operation: shift right by 4, then mask the lowest 4 bits
  uint8_t frameSubtype = (frameControl >> 4) & 0x0F;
  
  // =========================================================================
  // FILTER 1: MANAGEMENT FRAMES ONLY
  // =========================================================================
  if (frameType != FRAME_TYPE_MANAGEMENT) {
    return;  // Not a management frame, discard
  }
  
  managementFramesFiltered++;
  
  // =========================================================================
  // FILTER 2: SPECIFIC MANAGEMENT FRAME SUBTYPES
  // =========================================================================
  // We only care about:
  //   0x00 = Association Request
  //   0x0A = Disassociation
  //   0x0C = Deauthentication
  
  const char* eventType = NULL;
  
  switch(frameSubtype) {
    case MGMT_SUBTYPE_ASSOC_REQUEST:
      eventType = "ASSOC_REQ";
      break;
    
    case MGMT_SUBTYPE_DISASSOCIATION:
      eventType = "DISASSOC";
      break;
    
    case MGMT_SUBTYPE_DEAUTHENTICATION:
      eventType = "DEAUTH";
      break;
    
    default:
      // This is a management frame, but not one we care about (e.g., Probe Request)
      return;
  }
  
  targetEventsCaptured++;
  
  // =========================================================================
  // MAC ADDRESS EXTRACTION
  // =========================================================================
  // 802.11 MAC frame structure for Management frames:
  //   Bytes 0-1:   Frame Control
  //   Bytes 2-3:   Duration/ID
  //   Bytes 4-9:   Destination MAC Address
  //   Bytes 10-15: Source MAC Address
  //   Bytes 16-21: BSSID (Access Point MAC)
  //   [Sequence Control and optional parameters follow]
  
  uint8_t destMac[6], srcMac[6];
  
  memcpy(destMac, &frame[4], 6);   // Destination MAC at offset 4
  memcpy(srcMac, &frame[10], 6);   // Source MAC at offset 10
  
  // =========================================================================
  // RSSI (SIGNAL STRENGTH)
  // =========================================================================
  // The RX control structure contains the Received Signal Strength Indicator
  // This is a signed integer where negative values indicate signal strength
  // (typical range: -30dBm to -100dBm)
  
  int8_t rssi = pkt->rx_ctrl.rssi;
  
  // =========================================================================
  // OUTPUT FORMATTING
  // =========================================================================
  // Format: EVENT_TYPE, SOURCE_MAC, DESTINATION_MAC, RSSI, CHANNEL
  // Example: DEAUTH, A1:B2:C3:D4:E5:F6, 11:22:33:44:55:66, -65, 6
  //
  // Using printf with %02X ensures each MAC byte is zero-padded to 2 hex digits
  
  Serial.printf("%s, %02X:%02X:%02X:%02X:%02X:%02X, %02X:%02X:%02X:%02X:%02X:%02X, %d, %d\n",
    eventType,
    srcMac[0], srcMac[1], srcMac[2], srcMac[3], srcMac[4], srcMac[5],
    destMac[0], destMac[1], destMac[2], destMac[3], destMac[4], destMac[5],
    rssi,
    currentChannel);
}

// ============================================================================
// OPTIONAL UTILITY FUNCTIONS
// ============================================================================

/*
 * printMacAddress(uint8_t* mac)
 * Pretty-print a MAC address in the format: XX:XX:XX:XX:XX:XX
 * (Currently not used in the main callback, but available for debugging)
 */
void printMacAddress(uint8_t* mac) {
  Serial.printf("%02X:%02X:%02X:%02X:%02X:%02X",
    mac[0], mac[1], mac[2], mac[3], mac[4], mac[5]);
}
