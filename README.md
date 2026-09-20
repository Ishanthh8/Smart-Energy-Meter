# Smart Energy Meter & Consumption Monitor

A Python-based smart energy monitoring prototype that visualizes power consumption, calculates daily energy usage, estimates electricity cost, stores daily readings, and predicts the end-of-month bill.

## Features

- Real-time power monitoring in watts
- Simulation mode for development without hardware
- Serial input mode for real sensor/microcontroller data
- Daily energy calculation in kWh
- Configurable electricity rate
- CSV-based daily usage history
- Month-to-date energy tracking
- End-of-month bill estimation
- Live Matplotlib dashboard
- Project-relative data storage

## Project Structure

```text
Smart-Energy-Meter/
├── smart_energy_meter.py
├── README.md
├── requirements.txt
├── .gitignore
└── daily_usage.csv
```

`daily_usage.csv` is generated automatically when the program runs and is ignored by Git.

## Installation

Use the same Python interpreter that you use to run the project:

```bash
python3 -m pip install -r requirements.txt
```

## Run

```bash
python3 smart_energy_meter.py
```

The default mode is:

```python
MODE = "SIMULATION"
```

In simulation mode, 60 real seconds represent one simulated 24-hour day.

## Real Sensor Mode

Set:

```python
MODE = "REAL"
```

and configure the serial port:

```python
SERIAL_PORT = "/dev/cu.usbserial-XXXX"
BAUD_RATE = 9600
```

On macOS, the port will normally look like:

```text
/dev/cu.usbmodemXXXX
```

or:

```text
/dev/cu.usbserial-XXXX
```

The connected microcontroller should send power readings in watts, one reading per line:

```text
1250
1275
1210
```

## Energy Calculation

```text
Energy (kWh) = Power (W) × Time (hours) / 1000
```

## Estimated Bill

```text
Estimated Cost = Energy (kWh) × Rate (₹/kWh)
```

The bill is an estimate. Actual electricity bills can include slab rates, fixed charges, taxes, and other utility-specific charges.

## Data Storage

Daily readings are stored in:

```text
daily_usage.csv
```

The application stores the CSV beside the Python script, so it works correctly even when launched from a different terminal directory.

The CSV is intentionally excluded from Git using `.gitignore`.

## Technologies

- Python
- Matplotlib
- PySerial
- CSV
- Real-time data visualization
- Basic energy forecasting
