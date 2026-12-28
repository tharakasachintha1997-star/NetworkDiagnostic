#!/usr/bin/env python3

import glob
import json
import os
from statistics import mean

VERSION = "2.8"

def load_reports():
    reports = []

    for path in sorted(glob.glob("reports/report_*.json")):
        try:
            with open(path, encoding="utf-8") as file:
                data = json.load(file)

            reports.append(data)

        except (OSError, json.JSONDecodeError):
            print(f"SKIPPED: {os.path.basename(path)}")

    return reports


def main():
    print("=" * 45)
    print(f" NETWORK REPORT ANALYZER v{VERSION}")
    print("=" * 45)

    reports = load_reports()

    if not reports:
        print("No valid JSON reports found.")
        return

    print(f"\nTotal reports: {len(reports)}")

    latest = reports[-1]

    print("\n===== LATEST REPORT =====")
    print("Date:", latest.get("date", "Unknown"))
    print("Target:", latest.get("target", "Unknown"))
    print("Score:", latest.get("quality_score", "N/A"))
    print("Quality:", latest.get("network_quality", "N/A"))
    print("Overall:", latest.get("overall", "N/A"))

    print("\n===== CONNECTIVITY =====")

    versions = latest.get("ip_versions", {})
    connectivity = latest.get("ip_connectivity", {})

    for family in ("ipv4", "ipv6"):
        available = versions.get(family, False)
        result = connectivity.get(family, {})
        status = result.get("status", False)

        print(
            f"{family.upper()}: "
            f"{'AVAILABLE' if available else 'UNAVAILABLE'} | "
            f"TCP: {'PASS' if status else 'FAIL'}"
        )

    print("\n===== LATENCY =====")

    for section in ("dns", "internet", "https"):
        result = latest.get(section, {})
        latency = result.get("response_ms")

        if isinstance(latency, (int, float)):
            print(f"{section.upper()}: {latency:.2f} ms")
        else:
            print(f"{section.upper()}: N/A")

    print("\n===== SCORE HISTORY =====")

    scores = []

    for index, report in enumerate(reports, 1):
        score = report.get("quality_score")

        if isinstance(score, (int, float)):
            scores.append(score)
            print(
                f"{index}. "
                f"{report.get('date', 'Unknown')} | "
                f"{score}/100 | "
                f"{report.get('network_quality', 'N/A')}"
            )

    if scores:
        print("\n===== SUMMARY =====")
        print(f"Average score: {mean(scores):.1f}/100")
        print(f"Highest score: {max(scores)}/100")
        print(f"Lowest score: {min(scores)}/100")

        if len(scores) >= 2:
            change = scores[-1] - scores[0]
            print(f"Score change: {change:+.1f}")

            if change > 0:
                print("Trend: IMPROVING")
            elif change < 0:
                print("Trend: DECLINING")
            else:
                print("Trend: STABLE")

    print("\n===== ANALYSIS COMPLETE =====")


if __name__ == "__main__":
    main()
