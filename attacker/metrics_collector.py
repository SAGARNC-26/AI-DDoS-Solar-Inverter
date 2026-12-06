"""
import math
from collections import Counter


class MetricsCollector:

    def calculate(self, records, duration):
        if not records or duration <= 0:
            raise ValueError("Records and positive duration are required")

        packet_count = len(records)

        # Network traffic metrics
        pps = packet_count / duration

        total_bytes = sum(
            record["packet_size"] for record in records
        )

        bps = (total_bytes * 8) / duration

        avg_packet_size = total_bytes / packet_count

        # Source IP metrics
        ip_counts = Counter(
            record["source_ip"] for record in records
        )

        unique_ips = len(ip_counts)

        max_requests_per_ip = max(ip_counts.values())

        # Shannon entropy of source IP distribution
        entropy = 0.0

        for count in ip_counts.values():
            probability = count / packet_count
            entropy -= probability * math.log2(probability)

        return {
            "pps": round(pps, 2),
            "bps": round(bps, 2),
            "avg_packet_size": round(avg_packet_size, 2),
            "unique_ips": unique_ips,
            "max_requests_per_ip": max_requests_per_ip,
            "ip_entropy": round(entropy, 4),
        }


if __name__ == "__main__":
    from traffic_generator import TrafficGenerator
    import time

    generator = TrafficGenerator()

    duration = 5

    print("Generating synthetic traffic...")
    start = time.time()
    records = generator.generate("attack", duration)
    elapsed = time.time() - start

    collector = MetricsCollector()
    metrics = collector.calculate(records, elapsed)

    print("\nNETWORK TRAFFIC METRICS")
    print("-" * 35)

    for name, value in metrics.items():
        print(f"{name}: {value}")
        """
import math
from collections import Counter


class MetricsCollector:

    def calculate(self, records, duration):
        if not records or duration <= 0:
            raise ValueError("Records and positive duration are required")

        packet_count = len(records)

        # Network traffic metrics
        pps = packet_count / duration

        total_bytes = sum(
            record["packet_size"] for record in records
        )

        bps = (total_bytes * 8) / duration

        avg_packet_size = total_bytes / packet_count

        # Source IP metrics
        ip_counts = Counter(
            record["source_ip"] for record in records
        )

        unique_ips = len(ip_counts)

        max_requests_per_ip = max(ip_counts.values())

        # Shannon entropy of source IP distribution
        entropy = 0.0

        for count in ip_counts.values():
            probability = count / packet_count
            entropy -= probability * math.log2(probability)

        # Identify simulated source IPs and their traffic counts
        source_ip_counts = dict(ip_counts)

        # Sort IPs by number of generated records
        top_source_ips = [
            {
                "ip": ip,
                "requests": count
            }
            for ip, count in ip_counts.most_common(10)
        ]

        return {
            "pps": round(pps, 2),
            "bps": round(bps, 2),
            "avg_packet_size": round(avg_packet_size, 2),
            "unique_ips": unique_ips,
            "max_requests_per_ip": max_requests_per_ip,
            "ip_entropy": round(entropy, 4),

            # New fields for simulated IP blocking
            "source_ip_counts": source_ip_counts,
            "top_source_ips": top_source_ips,
        }


if __name__ == "__main__":
    from traffic_generator import TrafficGenerator
    import time

    generator = TrafficGenerator()

    duration = 5

    print("Generating synthetic traffic...")
    start = time.time()
    records = generator.generate("attack", duration)
    elapsed = time.time() - start

    collector = MetricsCollector()
    metrics = collector.calculate(records, elapsed)

    print("\nNETWORK TRAFFIC METRICS")
    print("-" * 35)

    for name, value in metrics.items():
        print(f"{name}: {value}")
