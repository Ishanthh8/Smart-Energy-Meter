import csv
import calendar
import random
import time
from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.animation as animation

try:
    import serial
except ImportError:
    serial = None
    print("PySerial is not installed. Install it with: python3 -m pip install pyserial")


# ============================================================
# CONFIGURATION
# ============================================================

MODE = "SIMULATION"          # Use "REAL" only after installing PySerial
SERIAL_PORT = "COM3"         # macOS example: /dev/cu.usbserial-XXXX
BAUD_RATE = 9600

ELECTRICITY_RATE = 6.0       # Estimated ₹ per kWh
UPDATE_INTERVAL = 1000       # Dashboard update interval in milliseconds

# In simulation mode, 60 real seconds represent one simulated day.
SIMULATION_DURATION = 60
SIMULATED_DAY_SECONDS = 24 * 60 * 60

# Always store generated data beside this Python file.
BASE_DIR = Path(__file__).resolve().parent
CSV_FILE = BASE_DIR / "daily_usage.csv"


# ============================================================
# SERIAL CONNECTION
# ============================================================

ser = None

if MODE == "REAL":
    if serial is None:
        print("PySerial is required for REAL mode.")
        print("Install it with: python3 -m pip install pyserial")
        print("Continuing in SIMULATION mode.")
        MODE = "SIMULATION"
    else:
        try:
            ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
            print(f"Connected to {SERIAL_PORT} at {BAUD_RATE} baud.")
        except Exception as e:
            print(f"Serial connection failed: {e}")
            print("Switching to simulation mode.")
            MODE = "SIMULATION"


# ============================================================
# DATA STATE
# ============================================================

start_time = time.time()
last_update_time = start_time

time_data = []
power_data = []

energy_today_kwh = 0.0


# ============================================================
# CSV FUNCTIONS
# ============================================================

def ensure_csv():
    """Create the daily usage CSV with a header if needed."""
    try:
        with open(CSV_FILE, "x", newline="") as file:
            csv.writer(file).writerow(["date", "energy_kwh"])
    except FileExistsError:
        pass


def save_daily_data(energy_kwh):
    """Save or update today's energy reading."""
    date = datetime.now().strftime("%Y-%m-%d")
    rows = []

    try:
        with open(CSV_FILE, "r", newline="") as file:
            reader = csv.DictReader(file)

            for row in reader:
                if row.get("date") and row.get("energy_kwh"):
                    rows.append(row)

    except FileNotFoundError:
        pass

    updated = False

    for row in rows:
        if row["date"] == date:
            row["energy_kwh"] = f"{energy_kwh:.3f}"
            updated = True
            break

    if not updated:
        rows.append({
            "date": date,
            "energy_kwh": f"{energy_kwh:.3f}"
        })

    with open(CSV_FILE, "w", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["date", "energy_kwh"]
        )

        writer.writeheader()
        writer.writerows(rows)


def get_monthly_prediction_from_csv():
    """Return month-to-date energy and estimated end-of-month bill."""

    try:
        current_month = datetime.now().strftime("%Y-%m")
        data = []

        with open(CSV_FILE, "r", newline="") as file:
            reader = csv.DictReader(file)

            for row in reader:
                if row.get("date", "").startswith(current_month):
                    try:
                        data.append(float(row["energy_kwh"]))
                    except (ValueError, KeyError):
                        continue

        if not data:
            return 0.0, 0.0

        total_energy = sum(data)

        days_in_month = calendar.monthrange(
            datetime.now().year,
            datetime.now().month
        )[1]

        average_daily_energy = total_energy / len(data)

        predicted_month_energy = (
            average_daily_energy * days_in_month
        )

        predicted_bill = (
            predicted_month_energy * ELECTRICITY_RATE
        )

        return total_energy, predicted_bill

    except FileNotFoundError:
        return 0.0, 0.0


# ============================================================
# POWER INPUT
# ============================================================

def get_simulated_power():
    """Generate realistic-looking household power consumption."""
    base_load = random.uniform(300, 1800)
    fluctuation = random.uniform(-100, 100)

    return max(
        0.0,
        base_load + fluctuation
    )


def get_real_power():
    """
    Read power in watts from a serial device.

    Expected device output:
        1250
        1275
        1210
    """

    if MODE != "REAL" or ser is None:
        return get_simulated_power()

    try:
        if ser.in_waiting:
            raw = (
                ser.readline()
                .decode("utf-8", errors="ignore")
                .strip()
            )

            if raw:
                return float(raw)

    except (ValueError, UnicodeDecodeError):
        pass

    except Exception:
        pass

    return None


# ============================================================
# DASHBOARD INITIALIZATION
# ============================================================

ensure_csv()

fig = plt.figure(figsize=(10, 7))

grid = fig.add_gridspec(2, 2)

ax_power = fig.add_subplot(grid[0, :])
ax_energy = fig.add_subplot(grid[1, 0])
ax_bill = fig.add_subplot(grid[1, 1])


# Real-time power graph
ax_power.set_title("Real-Time Power Usage")
ax_power.set_xlabel("Time")
ax_power.set_ylabel("Power (W)")
ax_power.set_ylim(0, 2500)

power_line, = ax_power.plot(
    [],
    [],
    lw=2
)


# Daily energy graph
ax_energy.set_title("Today's Energy Consumption")
ax_energy.set_ylabel("Energy (kWh)")
ax_energy.set_ylim(0, 1)

energy_bar = ax_energy.bar(
    ["Energy"],
    [0]
)


# Monthly bill graph
ax_bill.set_title("Predicted End-of-Month Bill")
ax_bill.set_ylabel("Estimated Cost (₹)")
ax_bill.set_ylim(0, 100)

bill_bar = ax_bill.bar(
    ["Bill"],
    [0]
)


fig.suptitle(
    "Smart Energy Meter & Consumption Monitor",
    fontsize=15,
    fontweight="bold"
)

plt.tight_layout()


# ============================================================
# UPDATE FUNCTION
# ============================================================

def update(frame):
    global energy_today_kwh
    global last_update_time

    now = time.time()

    real_elapsed = now - start_time

    power = get_real_power()

    # Keep the previous reading if the real sensor
    # temporarily does not provide a value.
    if power is None:
        power = power_data[-1] if power_data else 0.0


    # --------------------------------------------------------
    # SIMULATION TIME SCALING
    # --------------------------------------------------------

    if MODE == "SIMULATION":

        simulated_elapsed = (
            real_elapsed / SIMULATION_DURATION
        ) * SIMULATED_DAY_SECONDS

        simulated_dt = (
            (now - last_update_time)
            / SIMULATION_DURATION
        ) * SIMULATED_DAY_SECONDS

    else:

        simulated_elapsed = real_elapsed

        simulated_dt = (
            now - last_update_time
        )


    simulated_dt = max(
        0.0,
        simulated_dt
    )


    # --------------------------------------------------------
    # ENERGY CALCULATION
    #
    # Energy (kWh)
    # = Power (W) × Time (hours) / 1000
    # --------------------------------------------------------

    energy_today_kwh += (
        power
        * simulated_dt
        / 3600
        / 1000
    )

    last_update_time = now


    # --------------------------------------------------------
    # POWER GRAPH
    # --------------------------------------------------------

    time_data.append(
        simulated_elapsed
    )

    power_data.append(
        power
    )

    if len(time_data) > 120:
        time_data.pop(0)
        power_data.pop(0)

    power_line.set_data(
        time_data,
        power_data
    )


    if MODE == "SIMULATION":

        ax_power.set_xlim(
            max(0, simulated_elapsed - 300),
            max(300, simulated_elapsed + 10)
        )

    else:

        ax_power.set_xlim(
            max(0, real_elapsed - 60),
            max(60, real_elapsed + 5)
        )


    # --------------------------------------------------------
    # MONTHLY BILL PREDICTION
    # --------------------------------------------------------

    elapsed_days = max(
        simulated_elapsed / SIMULATED_DAY_SECONDS,
        1 / SIMULATED_DAY_SECONDS
    )

    projected_daily_energy = (
        energy_today_kwh / elapsed_days
    )

    days_in_month = calendar.monthrange(
        datetime.now().year,
        datetime.now().month
    )[1]

    predicted_bill = (
        projected_daily_energy
        * days_in_month
        * ELECTRICITY_RATE
    )


    # --------------------------------------------------------
    # ENERGY DISPLAY
    # --------------------------------------------------------

    for text in ax_energy.texts:
        text.set_visible(False)

    energy_bar[0].set_height(
        energy_today_kwh
    )

    ax_energy.bar_label(
        energy_bar,
        labels=[
            f"{energy_today_kwh:.3f} kWh"
        ]
    )

    ax_energy.set_ylim(
        0,
        max(
            1,
            energy_today_kwh * 1.5
        )
    )


    # --------------------------------------------------------
    # BILL DISPLAY
    # --------------------------------------------------------

    for text in ax_bill.texts:
        text.set_visible(False)

    bill_bar[0].set_height(
        predicted_bill
    )

    ax_bill.bar_label(
        bill_bar,
        labels=[
            f"₹{predicted_bill:.2f}"
        ]
    )

    ax_bill.set_ylim(
        0,
        max(
            100,
            predicted_bill * 1.5
        )
    )


    # --------------------------------------------------------
    # END OF SIMULATED DAY
    # --------------------------------------------------------

    if (
        MODE == "SIMULATION"
        and real_elapsed >= SIMULATION_DURATION
    ):

        save_daily_data(
            energy_today_kwh
        )

        total_kwh, csv_bill = (
            get_monthly_prediction_from_csv()
        )

        print()
        print("=" * 45)
        print("SIMULATED DAY COMPLETED")
        print("=" * 45)
        print(
            f"Today's energy       : "
            f"{energy_today_kwh:.3f} kWh"
        )
        print(
            f"Month-to-date energy: "
            f"{total_kwh:.3f} kWh"
        )
        print(
            f"Predicted bill       : "
            f"₹{csv_bill:.2f}"
        )
        print("=" * 45)

        plt.close()


    return (
        power_line,
        energy_bar,
        bill_bar
    )


# ============================================================
# RUN
# ============================================================

ani = animation.FuncAnimation(
    fig,
    update,
    interval=UPDATE_INTERVAL,
    blit=False,
    cache_frame_data=False
)

plt.show()


if ser is not None:
    ser.close()
