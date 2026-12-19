#include <TinyGPSPlus.h>
#include <HardwareSerial.h>
#include <PulseSensorPlayground.h>
#include <Wire.h>
#include <LiquidCrystal_I2C.h>

// Pin Definitions
#define RX_PIN_GPS 16
#define TX_PIN_GPS 17
#define SIM800L_TX 18
#define SIM800L_RX 19
#define BUTTON_PIN 2
const int PulseWire = 35;
int Threshold = 550;  // Adjust this threshold based on your sensor reading

// Global Variables
TinyGPSPlus gps;
PulseSensorPlayground pulseSensor;
LiquidCrystal_I2C lcd(0x27, 20, 4);
HardwareSerial gpsSerial(1);
HardwareSerial sim800l(2);

int lastBPM = 0;  // Store last BPM value

void setup() {
  Serial.begin(115200);
  gpsSerial.begin(9600, SERIAL_8N1, RX_PIN_GPS, TX_PIN_GPS);
  sim800l.begin(9600, SERIAL_8N1, SIM800L_TX, SIM800L_RX);

  pinMode(BUTTON_PIN, INPUT_PULLDOWN);
  pinMode(4, OUTPUT);
  pinMode(0, OUTPUT);

  pulseSensor.analogInput(PulseWire);
  pulseSensor.setThreshold(Threshold);

  if (pulseSensor.begin()) {
    Serial.println("Pulse Sensor Initialized!");
  }

  lcd.init();
  lcd.backlight();
  lcd.setCursor(0, 0);
  lcd.print("BPM: ");
  lcd.setCursor(0, 1);
  lcd.print("Initializing...");

  // Initialize GSM Module
  initializeGSM();
}

void loop() {
  // Handle GPS Data
  while (gpsSerial.available() > 0) {
    char c = gpsSerial.read();
    gps.encode(c);
  }

  // GPS and GSM Status Display
  displayGPSGSMStatus();

  // BPM Sensing Logic
  if (pulseSensor.sawStartOfBeat()) {
    int myBPM = pulseSensor.getBeatsPerMinute();
    int myBPM1 = myBPM - 150;

    Serial.println("\u2665  A HeartBeat Happened!");
    Serial.print("BPM: ");
    if (myBPM1 > 0) {
      Serial.println(myBPM1);
      lastBPM = myBPM1;
      lcd.setCursor(5, 0);
      lcd.print("    ");  // Clear previous BPM display
      lcd.setCursor(5, 0);
      lcd.print(lastBPM);
    }
  }

  // Handle Button Press to Send SMS
  if (digitalRead(BUTTON_PIN) == HIGH) {
    Serial.println("Button Pressed! Preparing SMS...");
    lcd.setCursor(0, 1);
    lcd.print("Preparing SMS... ");
    delay(1000);

    // Get the current SMS data (Pulse rate, GPS, etc.)
    String smsData = getSMSData();

    // Send SMS with the data
    sendSMS("9080191868", smsData.c_str());  // Replace with the desired number

    lcd.setCursor(0, 1);
    lcd.print("SMS Sent!        ");
    delay(2000);  // Display SMS sent confirmation
  }

  // Optional: Add a small delay to avoid sending multiple messages too quickly
  delay(100);  // Adjust delay as necessary
}

void displayGPSGSMStatus() {
  // Display GPS Status on LCD
  if (gps.location.isValid()) {
    lcd.setCursor(0, 2);
    lcd.print("GPS: OK          ");
    lcd.setCursor(0, 3);
    lcd.print("Lat: " + String(gps.location.lat(), 6) + " Lng: " + String(gps.location.lng(), 6));
  } else {
    lcd.setCursor(0, 2);
    lcd.print("GPS: No Signal   ");
  }

  // Display GSM Status on LCD
  if (sendCommand("AT")) {
    lcd.setCursor(0, 3);
    lcd.print("GSM: OK          ");
  } else {
    lcd.setCursor(0, 3);
    lcd.print("GSM: Error       ");
  }
}

String getSMSData() {
  String smsData;

  // Location Information
  if (gps.location.isValid()) {
    smsData += "Location:\n";
    smsData += "- Latitude: " + String(gps.location.lat(), 6) + "\n";
    smsData += "- Longitude: " + String(gps.location.lng(), 6) + "\n";
  } else {
    smsData += "Location: Unavailable\n";
  }

  // Date and Time Information
  if (gps.date.isValid() && gps.time.isValid()) {
    smsData += "Date & Time:\n";
    smsData += "- Date: " + String(gps.date.day()) + "/" + String(gps.date.month()) + "/" + String(gps.date.year()) + "\n";

    int hour = gps.time.hour();
    int minute = gps.time.minute();
    minute += 30;
    if (minute >= 60) {
      minute -= 60;
      hour += 1;
    }
    hour += 5;
    if (hour >= 24) hour -= 24;

    char timeBuffer[10];
    sprintf(timeBuffer, "%02d:%02d:%02d", hour, minute, gps.time.second());
    smsData += "- Local Time: " + String(timeBuffer) + "\n";
  } else {
    smsData += "Date & Time: Unavailable\n";
  }

  // Pulse Rate Information (even if not detected)
  smsData += "Current Pulse Rate:\n";
  if (lastBPM > 0) {
    smsData += "- BPM: " + String(lastBPM) + "\n";
  } else {
    smsData += "- BPM: No pulse detected\n";
  }

  // Google Maps Link (if location available)
  if (gps.location.isValid()) {
    smsData += "Google Maps:\n";
    smsData += "https://www.google.com/maps?q=" + String(gps.location.lat(), 6) + "," + String(gps.location.lng(), 6) + "\n";
  }

  // Critical Alert (optional)
  smsData += "-----------------------------------\n";
  smsData += "Critical Alert: Low Pulse - " + String(lastBPM) + " BPM\n";
  smsData += "Please seek medical advice if necessary.\n";

  return smsData;
}

void initializeGSM() {
  // Send AT command to GSM module
  if (sendCommand("AT")) {
    lcd.setCursor(0, 1);
    lcd.print("AT OK           ");
  } else {
    lcd.setCursor(0, 1);
    lcd.print("AT ERROR        ");
  }
  delay(2000);

  // Set SMS mode to text
  if (sendCommand("AT+CMGF=1")) {
    lcd.setCursor(0, 1);
    lcd.print("SMS Mode OK     ");
  } else {
    lcd.setCursor(0, 1);
    lcd.print("SMS Mode ERROR  ");
  }
  delay(2000);
}

bool sendCommand(const char *command) {
  sim800l.println(command);
  delay(500);

  String response = "";
  while (sim800l.available()) {
    char c = sim800l.read();
    response += c;
    Serial.write(c);
  }

  return response.indexOf("OK") != -1;
}

void sendSMS(const char *phoneNumber, const char *message) {
  if (sendCommand("AT+CMGF=1")) {
    sim800l.print("AT+CMGS=\"");
    sim800l.print(phoneNumber);
    sim800l.println("\"");
    delay(1000); 
    sim800l.print(message);
    delay(500);
    sim800l.write(26);  // Send CTRL+Z (ASCII 26)
    delay(7000);  // Increased timeout to 7 seconds
    Serial.println("SMS Sent Successfully!");
  } else {
    Serial.println("Failed to set SMS mode!");
  }
}

