import serial
import math
import time

SERIAL_PORT = "COM3"
BAUD_RATE = 115200

open_value = 125
closed_value = 250
latest_raw_grip = 0
last_hand_status = "Open"

try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    time.sleep(2)
    print("ESP32 connected on", SERIAL_PORT)
except Exception as e:
    ser = None
    print("ESP32 not connected:", e)

def calibrate_open():
    global open_value
    open_value = latest_raw_grip
    print("Open calibrated:", open_value)
    return open_value

def calibrate_closed():
    global closed_value
    closed_value = latest_raw_grip
    print("Closed calibrated:", closed_value)
    return closed_value

def get_sensor_data():
    global latest_raw_grip, last_hand_status

    if ser is None:
        return None

    try:
        line = ser.readline().decode(errors="ignore").strip()

        if not line:
            return None

        values = line.split(",")

        if len(values) == 8:
            thumb = int(values[0])
            index = int(values[1])
            middle = int(values[2])
            ring = int(values[3])
            little = int(values[4])

            ax = int(values[5])
            ay = int(values[6])
            az = int(values[7])

            imu_angle = math.degrees(math.atan2(ay, az))

            grip_raw = (thumb + index) // 2
            latest_raw_grip = grip_raw

            if closed_value != open_value:
                grip_percent = int(
                    (grip_raw - open_value) * 100 /
                    (closed_value - open_value)
                )
            else:
                grip_percent = 0

            grip_percent = max(0, min(100, grip_percent))

            if grip_percent > 60:
                hand_status = "Closed"
            elif grip_percent < 40:
                hand_status = "Open"
            else:
                hand_status = last_hand_status

            last_hand_status = hand_status

            return {
                "thumb": thumb,
                "index": index,
                "middle": middle,
                "ring": ring,
                "little": little,
                "imu_angle": imu_angle,
                "grip": grip_percent,
                "hand_status": hand_status,
                "open_value": open_value,
                "closed_value": closed_value
            }

    except Exception as e:
        print("IMU reader error:", e)

    return None