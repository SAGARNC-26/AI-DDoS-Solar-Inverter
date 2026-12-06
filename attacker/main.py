
import time

from traffic_generator import TrafficGenerator
from metrics_collector import MetricsCollector
from telemetry_sender import TelemetrySender


def run_simulation(mode="attack", duration=5):
    generator = TrafficGenerator()
    collector = MetricsCollector()
    sender = TelemetrySender()

    print("\n===================================")
    print(" SOLARGUARD - ATTACK SIMULATOR")
    print("===================================")

    print(f"\nSimulation mode: {mode.upper()}")
    print(f"Duration: {duration} seconds")

    start_time = time.time()

    print("\n[1/3] Generating synthetic traffic...")

    records = generator.generate(
        mode=mode,
        duration=duration
    )

    elapsed = time.time() - start_time

    print(f"Generated records: {len(records)}")

    print("\n[2/3] Calculating network metrics...")

    metrics = collector.calculate(records, elapsed)

    for key, value in metrics.items():
        print(f"{key}: {value}")

    print("\n[3/3] Sending telemetry to ML backend...")

    result = sender.send(metrics)

    if result and result.get("prediction"):
        print("\n===================================")
        print(" SIMULATION COMPLETED")
        print("===================================")
        print("Risk:", result["prediction"]["risk_level"])
        print("Final risk:", result["prediction"]["final_risk"])
    else:
        print("\nSimulation finished, but ML result is unavailable.")


if __name__ == "__main__":
    print("\nChoose simulation mode:")
    print("1. Normal traffic")
    print("2. Attack-like synthetic traffic")

    choice = input("\nEnter choice (1 or 2): ").strip()
    duration_input = input("Enter duration in seconds (1-10): ").strip()

    try:
        duration = int(duration_input)
    except ValueError:
        print("Invalid duration.")
        raise SystemExit(1)

    if not 1 <= duration <= 10:
        print("Duration must be between 1 and 10 seconds.")
        raise SystemExit(1)

    if choice == "1":
        run_simulation("normal", duration)
    elif choice == "2":
        run_simulation("attack", duration)
    else:
        print("Invalid choice.")
