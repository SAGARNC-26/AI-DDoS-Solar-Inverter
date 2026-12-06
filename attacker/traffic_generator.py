
import random
import time
from collections import Counter


class TrafficGenerator:
    """
    Generates synthetic network traffic records for local testing.
    Does not send packets or contact external systems.
    """

    def __init__(self):
        self.sequence = 0

    def generate(self, mode="normal", duration=10):
        records = []
        start_time = time.time()

        while time.time() - start_time < duration:
            self.sequence += 1

            if mode == "normal":
                source_ip = f"192.0.2.{random.randint(1, 30)}"
                packet_size = random.randint(400, 900)
                interval = random.uniform(0.08, 0.15)

            elif mode == "attack":
                source_ip = f"198.51.100.{random.randint(1, 100)}"
                packet_size = random.randint(600, 1200)
                interval = random.uniform(0.005, 0.015)

            else:
                raise ValueError("Mode must be 'normal' or 'attack'")

            records.append({
                "source_ip": source_ip,
                "packet_size": packet_size,
                "timestamp": time.time(),
            })

            time.sleep(interval)

        return records


if __name__ == "__main__":
    generator = TrafficGenerator()

    print("Generating synthetic attack-like traffic...")
    traffic = generator.generate(mode="attack", duration=5)

    print(f"Generated records: {len(traffic)}")
    print("Sample records:")
    for record in traffic[:5]:
        print(record)
