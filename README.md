# adc-voltage-monitor
Real-time ADC voltage monitoring system with ESP32 + Python GUI. Features live graphing, statistics, data logging, and FreeRTOS task management.

## Features
- Real-time voltage graphing
- Live statistics
- CSV/PNG export
- FreeRTOS task management

## Hardware
- ESP32
- Potentiometer on ADC pin (GPIO0)
- 2 LEDs on GPIO12 & GPIO13

## Installation
1. Upload ESP32 firmware
2. Install Python deps: `pip install -r requirements.txt`
3. Run: `python monitoring_gui.py`

## Usage
- Space: Pause/Resume
- C: Clear data
- S: Save CSV
- P: Save PNG
- A: Auto range
- M: Sample/Time mode