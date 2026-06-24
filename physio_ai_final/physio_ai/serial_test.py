import serial
import time

SERIAL_PORT = "COM3"   # change to your ESP32 COM port
BAUD_RATE = 115200

ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
time.sleep(2)

while True:
    line = ser.readline().decode(errors="ignore").strip()
    print("RAW:", line)