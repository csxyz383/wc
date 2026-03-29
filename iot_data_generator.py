import queue
import json
import requests
from bs4 import BeautifulSoup
import socket
from urllib.parse import urljoin
import threading
import logging
import time
"""
IoT Device Data Generator
Simulates realistic sensor readings for multiple device types.
Usage:
    python iot_generator.py                  # 5 ticks, 1s interval, print to stdout
    python iot_generator.py --ticks 20 --interval 0.5
    python iot_generator.py --output data.jsonl
"""

import json
import math
import random
import time
import argparse
from datetime import datetime, timezone
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional


# ─────────────────────────────────────────────
#  Utilities
# ─────────────────────────────────────────────

def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.") + \
           f"{datetime.now(timezone.utc).microsecond // 1000:03d}Z"

def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))

def rnd(v: float, decimals: int = 2) -> float:
    return round(v, decimals)


# ─────────────────────────────────────────────
#  Base Device
# ─────────────────────────────────────────────

class DeviceBase(ABC):
    def __init__(self, device_id: str, device_type: str,
                 location: str, firmware: str):
        self.device_id    = device_id
        self.device_type  = device_type
        self.location     = location
        self.firmware     = firmware

    def _envelope(self, payload: dict) -> dict:
        return {
            "device_id":   self.device_id,
            "device_type": self.device_type,
            "location":    self.location,
            "timestamp":   utc_now(),
            "meta": {
                "firmware": self.firmware,
                "rssi_dbm": rnd(random.uniform(-90, -30), 0),
                "battery_pct": clamp(round(random.gauss(75, 10)), 0, 100),
            },
            "payload": payload,
        }

    @abstractmethod
    def generate(self) -> dict:
        pass


# ─────────────────────────────────────────────
#  1. Temperature & Humidity Sensor
# ─────────────────────────────────────────────

class TempHumiditySensor(DeviceBase):
    def __init__(self, device_id: str, location: str):
        super().__init__(device_id, "temp_humidity", location, "v3.1")
        self._temp = random.uniform(18, 28)
        self._hum  = random.uniform(40, 65)

    def generate(self) -> dict:
        self._temp = clamp(self._temp + random.gauss(0, 0.3), -10, 60)
        self._hum  = clamp(self._hum  + random.gauss(0, 0.5),   0, 100)
        t, h = self._temp, self._hum
        dew_point  = t - (100 - h) / 5.0
        heat_index = (-8.78 + 1.611*t + 2.338*h
                      - 0.146*t*h - 0.0123*t*t - 0.0164*h*h)
        return self._envelope({
            "temperature_c": rnd(t),
            "humidity_pct":  rnd(h),
            "dew_point_c":   rnd(dew_point),
            "heat_index_c":  rnd(heat_index),
        })


# ─────────────────────────────────────────────
#  2. GPS Tracker
# ─────────────────────────────────────────────

class GpsTracker(DeviceBase):
    def __init__(self, device_id: str, location: str,
                 lat: float, lon: float):
        super().__init__(device_id, "gps_tracker", location, "v5.0")
        self._lat   = lat
        self._lon   = lon
        self._speed = 0.0
        self._heading = random.uniform(0, 360)

    def generate(self) -> dict:
        self._lat     += random.gauss(0, 0.0001)
        self._lon     += random.gauss(0, 0.0001)
        self._speed    = clamp(self._speed + random.gauss(0, 2), 0, 120)
        self._heading  = (self._heading + random.gauss(0, 5)) % 360
        return self._envelope({
            "latitude":    rnd(self._lat, 6),
            "longitude":   rnd(self._lon, 6),
            "altitude_m":  rnd(clamp(random.gauss(250, 10), 0, 8848), 1),
            "speed_kmh":   rnd(self._speed, 1),
            "heading_deg": rnd(self._heading, 1),
            "satellites":  random.randint(4, 12),
            "hdop":        rnd(random.uniform(0.8, 2.5)),
            "fix_type":    random.choice(["3D", "3D", "3D", "2D"]),
        })


# ─────────────────────────────────────────────
#  3. Smart Energy Meter
# ─────────────────────────────────────────────

class EnergyMeter(DeviceBase):
    def __init__(self, device_id: str, location: str):
        super().__init__(device_id, "energy_meter", location, "v2.4")
        self._total_kwh = random.uniform(0, 5000)

    def generate(self) -> dict:
        voltage  = clamp(random.gauss(230, 3), 200, 260)
        current  = clamp(random.gauss(8, 2),   0,  32)
        pf       = clamp(random.gauss(0.92, 0.03), 0.7, 1.0)
        power_w  = voltage * current * pf
        self._total_kwh += power_w / 3_600_000
        return self._envelope({
            "voltage_v":       rnd(voltage),
            "current_a":       rnd(current),
            "active_power_w":  rnd(power_w),
            "reactive_power_var": rnd(power_w * math.tan(math.acos(pf))),
            "power_factor":    rnd(pf, 3),
            "frequency_hz":    rnd(random.gauss(50, 0.05), 3),
            "total_kwh":       rnd(self._total_kwh, 4),
        })


# ─────────────────────────────────────────────
#  4. Air Quality Monitor
# ─────────────────────────────────────────────

_AQI_CATEGORIES = [
    (50,  "Good"),
    (100, "Moderate"),
    (150, "Unhealthy for Sensitive Groups"),
    (200, "Unhealthy"),
    (300, "Very Unhealthy"),
    (500, "Hazardous"),
]

def _pm25_to_aqi(pm: float) -> tuple[int, str]:
    aqi = int(clamp(pm * 4.0, 0, 500))
    for threshold, label in _AQI_CATEGORIES:
        if aqi <= threshold:
            return aqi, label
    return 500, "Hazardous"

class AirQualityMonitor(DeviceBase):
    def __init__(self, device_id: str, location: str):
        super().__init__(device_id, "air_quality", location, "v4.2")
        self._pm25 = random.uniform(5, 20)
        self._co2  = random.uniform(400, 500)

    def generate(self) -> dict:
        self._pm25 = clamp(self._pm25 + random.gauss(0, 1.5),  0, 500)
        self._co2  = clamp(self._co2  + random.gauss(0, 10),  300, 5000)
        aqi, category = _pm25_to_aqi(self._pm25)
        return self._envelope({
            "pm2_5_ugm3":   rnd(self._pm25),
            "pm10_ugm3":    rnd(clamp(self._pm25 * 1.8 + random.gauss(0, 2), 0, 600)),
            "co2_ppm":      round(self._co2),
            "tvoc_ppb":     round(clamp(random.gauss(200, 50), 0, 1000)),
            "o3_ppb":       rnd(clamp(random.gauss(30, 5), 0, 200)),
            "no2_ppb":      rnd(clamp(random.gauss(20, 5), 0, 200)),
            "aqi":          aqi,
            "aqi_category": category,
        })


# ─────────────────────────────────────────────
#  5. Industrial Vibration Sensor
# ─────────────────────────────────────────────

class VibrationSensor(DeviceBase):
    def __init__(self, device_id: str, location: str):
        super().__init__(device_id, "vibration", location, "v6.0")
        self._fault = False

    def generate(self) -> dict:
        if random.random() < 0.03:          # 3% chance to flip fault state
            self._fault = not self._fault
        base  = 8.0 if self._fault else 1.5
        temp  = random.gauss(75 if self._fault else 45, 2)
        ax    = random.gauss(base, 0.4)
        ay    = random.gauss(base, 0.4)
        az    = random.gauss(9.81, 0.1)
        rms   = math.sqrt((ax**2 + ay**2 + az**2) / 3)
        return self._envelope({
            "accel_x_g":      rnd(ax),
            "accel_y_g":      rnd(ay),
            "accel_z_g":      rnd(az),
            "rms_g":          rnd(rms),
            "peak_g":         rnd(rms * random.uniform(1.5, 2.5)),
            "freq_hz":        rnd(random.gauss(120 if self._fault else 60, 3), 1),
            "bearing_temp_c": rnd(temp),
            "fault_detected": self._fault,
        })


# ─────────────────────────────────────────────
#  6. Smart Water Flow Meter
# ─────────────────────────────────────────────

class WaterFlowMeter(DeviceBase):
    def __init__(self, device_id: str, location: str):
        super().__init__(device_id, "water_flow", location, "v1.8")
        self._total_liters = random.uniform(0, 100_000)
        self._leak = False

    def generate(self) -> dict:
        if random.random() < 0.02:
            self._leak = not self._leak
        flow = clamp(random.gauss(2.5 if not self._leak else 8.0, 0.3), 0, 20)
        pressure = clamp(random.gauss(3.5, 0.2), 0, 10)
        self._total_liters += flow / 60          # flow in L/min → L per tick
        return self._envelope({
            "flow_rate_lpm":   rnd(flow),
            "pressure_bar":    rnd(pressure),
            "temperature_c":   rnd(random.gauss(18, 1)),
            "total_liters":    rnd(self._total_liters, 1),
            "leak_detected":   self._leak,
            "valve_open":      True,
        })


# ─────────────────────────────────────────────
#  7. Access Control / Smart Door
# ─────────────────────────────────────────────

_USERS   = [f"USR{i:03d}" for i in range(1, 11)]
_METHODS = ["card", "pin", "biometric", "mobile_app"]

class AccessControl(DeviceBase):
    def __init__(self, device_id: str, location: str):
        super().__init__(device_id, "access_control", location, "v2.1")
        self._door_open = False

    def generate(self) -> dict:
        event   = random.random() < 0.15
        granted = event and random.random() < 0.85
        if event:
            self._door_open = granted
        return self._envelope({
            "door_open":       self._door_open,
            "event_triggered": event,
            "access_granted":  granted,
            "user_id":         random.choice(_USERS) if granted else "unknown",
            "auth_method":     random.choice(_METHODS) if granted else "card",
            "failed_attempts": 0 if granted else random.randint(1, 3),
        })


# ─────────────────────────────────────────────
#  8. Weather Station
# ─────────────────────────────────────────────

class WeatherStation(DeviceBase):
    def __init__(self, device_id: str, location: str):
        super().__init__(device_id, "weather_station", location, "v3.5")
        self._temp      = random.uniform(10, 35)
        self._pressure  = random.uniform(1005, 1025)
        self._wind      = random.uniform(0, 20)

    def generate(self) -> dict:
        self._temp     = clamp(self._temp     + random.gauss(0, 0.2), -20, 50)
        self._pressure = clamp(self._pressure + random.gauss(0, 0.5), 950, 1050)
        self._wind     = clamp(self._wind     + random.gauss(0, 1),     0, 120)
        conditions     = random.choices(
            ["Clear", "Cloudy", "Overcast", "Rain", "Thunderstorm"],
            weights=[40, 25, 15, 15, 5]
        )[0]
        return self._envelope({
            "temperature_c":   rnd(self._temp),
            "humidity_pct":    rnd(clamp(random.gauss(60, 10), 0, 100)),
            "pressure_hpa":    rnd(self._pressure),
            "wind_speed_kmh":  rnd(self._wind, 1),
            "wind_direction":  random.choice(["N","NE","E","SE","S","SW","W","NW"]),
            "rainfall_mm":     rnd(clamp(random.gauss(0, 0.5), 0, 50), 1),
            "uv_index":        round(clamp(random.gauss(4, 2), 0, 11)),
            "conditions":      conditions,
        })


# ─────────────────────────────────────────────
#  Fleet / Device Manager
# ─────────────────────────────────────────────
idx=0
class IoTFleet:
    def __init__(self):
        self._devices: list[DeviceBase] = []

    def add(self, device: DeviceBase) -> "IoTFleet":
        self._devices.append(device)
        return self

    def tick(self) -> list[dict]:
        return [d.generate() for d in self._devices]

    def stream(self, ticks: int, interval: float,
               sink=print, as_json: bool = True):
        for i in range(ticks):
            for reading in self.tick():
                msg = json.dumps(reading) if as_json else reading
                sink(msg)
            if i < ticks - 1:
                time.sleep(interval)
    
    def dump_json(self):
        global idx
        import os
        os.makedirs("data/iot", exist_ok=True)
        for i in self._devices:
            with open(f"data/iot/data_{idx}.json", "w") as f:
                json.dump(i.generate(), f,indent=2)
            idx+=1


# ─────────────────────────────────────────────
#  main
# ─────────────────────────────────────────────

def build_fleet() -> IoTFleet:
    fleet = IoTFleet()
    fleet.add(TempHumiditySensor("TH-001",  "Warehouse-A"))
    fleet.add(TempHumiditySensor("TH-002",  "Server-Room-B"))
    fleet.add(GpsTracker        ("GPS-001", "Fleet-Truck-1",  28.6139,  77.2090))
    fleet.add(GpsTracker        ("GPS-002", "Fleet-Truck-2",  19.0760,  72.8777))
    fleet.add(EnergyMeter       ("EM-001",  "Factory-Floor"))
    fleet.add(AirQualityMonitor ("AQ-001",  "Office-Lobby"))
    fleet.add(VibrationSensor   ("VIB-001", "CNC-Machine-3"))
    fleet.add(WaterFlowMeter    ("WF-001",  "Pump-Station-1"))
    fleet.add(AccessControl     ("AC-001",  "Main-Entrance"))
    fleet.add(WeatherStation    ("WS-001",  "Rooftop"))
    return fleet

x=0
y=0

def generate_data():
    global x,y,idx
    n=random.randint(1,10)
    random_integer=[random.randint(1,10) for _ in range(n)]

    fleet = IoTFleet()

    for i in random_integer:
        if i==1:
            fleet.add(TempHumiditySensor(f"TH-00{x}",  f"Warehouse-{y}"))
            x+=1
            y+=1
        elif i==2:
            fleet.add(TempHumiditySensor(f"TH-00{x}",  f"Server-Room-{y}"))
            x+=1
            y+=1
        elif i==3:
            fleet.add(GpsTracker        (f"GPS-00{x}", f"Fleet-Truck-{y}",  28.6139,  77.2090))
            x+=1
            y+=1
        elif i==4:
            fleet.add(GpsTracker        (f"GPS-00{x}", f"Fleet-Truck-{y}",  19.0760,  72.8777))
            x+=1
            y+=1
        elif i==5:
            fleet.add(EnergyMeter       (f"EM-00{x}",  f"Factory-Floor-{y}"))
            x+=1
            y+=1
        elif i==6:
            fleet.add(AirQualityMonitor (f"AQ-00{x}",  f"Office-Lobby-{y}"))
            x+=1
            y+=1
        elif i==7:
            fleet.add(VibrationSensor   (f"VIB-00{x}", f"CNC-Machine-{y}"))
            x+=1
            y+=1
        elif i==8:
            fleet.add(WaterFlowMeter    (f"WF-00{x}",  f"Pump-Station-{y}"))
            x+=1
            y+=1
        elif i==9:
            fleet.add(AccessControl     (f"AC-00{x}",  f"Main-Entrance-{y}"))
            x+=1
            y+=1
        elif i==10:
            fleet.add(WeatherStation    (f"WS-00{x}",  f"Rooftop-{y}"))
            x+=1
            y+=1
    fleet.dump_json()

def init_app():
    while True:
        generate_data()
        time.sleep(2)
        

if __name__ == "__main__":
    init_app()


    
    
    


'''def main():
    parser = argparse.ArgumentParser(description="IoT Device Data Generator")
    parser.add_argument("--ticks",    type=int,   default=5,    help="Number of ticks")
    parser.add_argument("--interval", type=float, default=1.0,  help="Seconds between ticks")
    parser.add_argument("--output",   type=str,   default=None, help="Write to .jsonl file")
    parser.add_argument("--pretty",   action="store_true",      help="Pretty-print JSON")
    args = parser.parse_args()

    fleet = build_fleet()

    if args.output:
        with open(args.output, "w") as f:
            def file_sink(msg):
                f.write(msg + "\n")
                print(msg)       # also echo to stdout
            fleet.stream(args.ticks, args.interval, sink=file_sink)
        print(f"\n✓ Written to {args.output}")
    else:
        indent = 2 if args.pretty else None
        def stdout_sink(msg):
            if args.pretty:
                print(json.dumps(json.loads(msg), indent=2))
            else:
                print(msg)
        fleet.stream(args.ticks, args.interval, sink=stdout_sink)'''

