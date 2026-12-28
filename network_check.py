#!/usr/bin/env python3

import json
import socket
import urllib.request
import urllib.error
import subprocess
import time
import re
import os
from datetime import datetime

VERSION = "2.7"
TIMEOUT = 5
REPORT = "diagnostic_report.txt"
HISTORY = "reports/history.log"

GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
RESET = "\033[0m"


def color_status(value):
    if value in ("PASS", "SUCCESS", "CONNECTED"):
        return f"{GREEN}{value}{RESET}"
    if value in ("FAIL", "FAILED", "DISCONNECTED"):
        return f"{RED}{value}{RESET}"
    return f"{YELLOW}{value}{RESET}"


def run_command(command):
    try:
        result = subprocess.run(
            command, capture_output=True,
            text=True, timeout=TIMEOUT
        )
        return result.stdout.strip() or "NOT AVAILABLE"
    except Exception:
        return "NOT AVAILABLE"


def get_interfaces():
    print("\n===== NETWORK INTERFACES =====")
    output = run_command(["ip", "-brief", "address"])
    print(output)
    return output


def get_gateway():
    print("\n===== GATEWAY CHECK =====")
    results = []

    for label, command in [
        ("IPv4", ["ip", "route", "show", "default"]),
        ("IPv6", ["ip", "-6", "route", "show", "default"])
    ]:
        output = run_command(command)
        match = re.search(r"\bvia\s+(\S+)", output)
        value = match.group(1) if match else "NOT EXPOSED"
        print(f"{label} Gateway: {value}")
        results.append(f"{label} Gateway: {value}")

    return results


def dns_check(domain):
    print("\n===== DNS CHECK =====")
    start = time.perf_counter()

    try:
        results = socket.getaddrinfo(domain, None)
        elapsed = (time.perf_counter() - start) * 1000
        addresses = sorted(set(item[4][0] for item in results))

        for ip in addresses:
            print("IP:", ip)

        print(f"DNS: SUCCESS ({elapsed:.2f} ms)")
        return addresses, elapsed

    except socket.gaierror as error:
        print("DNS: FAILED -", error)
        return [], None


def internet_check():
    print("\n===== INTERNET CHECK =====")
    start = time.perf_counter()

    try:
        request = urllib.request.Request(
            "https://www.google.com/generate_204",
            headers={"User-Agent": "NetworkDiagnostic/2.6"}
        )

        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            elapsed = (time.perf_counter() - start) * 1000
            print("Internet: CONNECTED")
            print("HTTP Status:", response.status)
            print(f"Response Time: {elapsed:.2f} ms")
            return True, elapsed, response.status

    except Exception as error:
        print("Internet: FAILED -", error)
        return False, None, None


def https_check(domain):
    print("\n===== HTTPS CHECK =====")
    start = time.perf_counter()

    try:
        request = urllib.request.Request(
            "https://" + domain,
            headers={"User-Agent": "NetworkDiagnostic/2.6"}
        )

        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            elapsed = (time.perf_counter() - start) * 1000
            print("HTTPS: SUCCESS")
            print("Status:", response.status)
            print(f"Response Time: {elapsed:.2f} ms")
            return True, elapsed, response.status

    except urllib.error.HTTPError as error:
        elapsed = (time.perf_counter() - start) * 1000
        print("HTTPS: REACHABLE (HTTP error)")
        print("Status:", error.code)
        return True, elapsed, error.code

    except Exception as error:
        print("HTTPS: FAILED -", error)
        return False, None, None



def family_connectivity(domain, family, label):
    print(f"\n===== {label} CONNECTIVITY =====")
    try:
        results = socket.getaddrinfo(
            domain, 443, family, socket.SOCK_STREAM
        )
    except OSError as error:
        print(f"{label}: UNAVAILABLE - {error}")
        return {"status": False, "response_ms": None, "address": None}

    for item in results:
        address = item[4][0]
        sock = socket.socket(family, socket.SOCK_STREAM)
        sock.settimeout(TIMEOUT)
        start = time.perf_counter()

        try:
            sock.connect(item[4])
            elapsed = (time.perf_counter() - start) * 1000
            print(f"{label}: CONNECTED")
            print("Address:", address)
            print(f"TCP Connect Time: {elapsed:.2f} ms")
            return {
                "status": True,
                "response_ms": round(elapsed, 2),
                "address": address
            }
        except OSError as error:
            print(f"{label} attempt failed:", error)
        finally:
            sock.close()

    return {"status": False, "response_ms": None, "address": None}


def latency_analysis(milliseconds):
    if milliseconds is None:
        return "UNAVAILABLE"
    if milliseconds < 100:
        return "LOW"
    if milliseconds < 300:
        return "MODERATE"
    if milliseconds < 800:
        return "HIGH"
    return "VERY HIGH"


def quality_score(dns_time, internet_time, https_time):
    score = 0

    if dns_time is not None:
        score += 30 if dns_time < 100 else (
            25 if dns_time < 300 else (
                18 if dns_time < 800 else 10
            )
        )

    if internet_time is not None:
        score += 40 if internet_time < 200 else (
            34 if internet_time < 500 else (
                25 if internet_time < 1000 else 15
            )
        )

    if https_time is not None:
        score += 30 if https_time < 200 else (
            25 if https_time < 500 else (
                18 if https_time < 1000 else 10
            )
        )

    return score


def network_quality(score):
    if score >= 90:
        return "EXCELLENT"
    if score >= 75:
        return "GOOD"
    if score >= 50:
        return "FAIR"
    if score > 0:
        return "SLOW"
    return "OFFLINE"


def recommendations(addresses, internet_ok, https_ok,
                    dns_time, internet_time, https_time):

    tips = []

    if not addresses:
        tips.append("Check DNS settings and internet configuration.")
    elif dns_time > 300:
        tips.append("DNS response is slow. Check your DNS connection.")

    if not internet_ok:
        tips.append("Check mobile data or Wi-Fi connectivity.")

    if not https_ok:
        tips.append("Check HTTPS access, device date and network restrictions.")

    if internet_time is not None and internet_time > 500:
        tips.append("Internet response is slow. Check network congestion.")

    if https_time is not None and https_time > 500:
        tips.append("HTTPS response is slow. Check network stability.")

    if not tips:
        tips.append("Network checks look healthy. No major issue detected.")

    return tips


def main():
    domain = input("Enter domain: ").strip().lower()

    pattern = (
        r"(?=.{1,253}$)"
        r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+"
        r"[a-z]{2,63}"
    )

    if not re.fullmatch(pattern, domain):
        print("Invalid domain name.")
        return

    date = datetime.now().astimezone().isoformat(timespec="seconds")

    print(f"\n===== NETWORK DIAGNOSTIC v{VERSION} =====")
    print("Date:", date)
    print("Target:", domain)

    interfaces = get_interfaces()
    gateways = get_gateway()

    addresses, dns_time = dns_check(domain)
    internet_ok, internet_time, http_status = internet_check()
    https_ok, https_time, https_status = https_check(domain)

    ipv4_test = family_connectivity(domain, socket.AF_INET, "IPv4")
    ipv6_test = family_connectivity(domain, socket.AF_INET6, "IPv6")

    ipv4 = any("." in ip for ip in addresses)
    ipv6 = any(":" in ip for ip in addresses)

    score = quality_score(dns_time, internet_time, https_time)
    quality = network_quality(score)

    checks = [bool(addresses), internet_ok, https_ok]
    overall = "PASS" if all(checks) else "PARTIAL / FAIL"

    tips = recommendations(
        addresses, internet_ok, https_ok,
        dns_time, internet_time, https_time
    )

    if not ipv4_test["status"]:
        tips.append("IPv4 TCP connection unavailable; check IPv4 support.")

    if not ipv6_test["status"]:
        tips.append("IPv6 TCP connection unavailable; check IPv6 support.")

    report = [
        f"===== NETWORK DIAGNOSTIC v{VERSION} =====",
        f"Date: {date}",
        f"Target: {domain}",
        "\n===== NETWORK INTERFACES =====",
        interfaces,
        "\n===== GATEWAY =====",
        *gateways,
        "\n===== SUMMARY =====",
        f"DNS: {'PASS' if addresses else 'FAIL'}",
        f"DNS Time: {dns_time:.2f} ms" if dns_time is not None else "DNS Time: N/A",
        f"Internet: {'PASS' if internet_ok else 'FAIL'}",
        f"Internet Time: {internet_time:.2f} ms" if internet_time is not None else "Internet Time: N/A",
        f"HTTP Status: {http_status}",
        f"HTTPS: {'PASS' if https_ok else 'FAIL'}",
        f"HTTPS Time: {https_time:.2f} ms" if https_time is not None else "HTTPS Time: N/A",
        f"HTTPS Status: {https_status}",
        f"IPv4 TCP: {'PASS' if ipv4_test['status'] else 'FAIL'}",
        f"IPv4 Connect Time: {ipv4_test['response_ms']} ms",
        f"IPv6 TCP: {'PASS' if ipv6_test['status'] else 'FAIL'}",
        f"IPv6 Connect Time: {ipv6_test['response_ms']} ms",
        f"HTTPS Latency Level: {latency_analysis(https_time)}",
        f"IPv4: {'AVAILABLE' if ipv4 else 'NOT FOUND'}",
        f"IPv6: {'AVAILABLE' if ipv6 else 'NOT FOUND'}",
        f"QUALITY SCORE: {score}/100",
        f"NETWORK QUALITY: {quality}",
        f"OVERALL: {overall}",
        "\n===== TROUBLESHOOTING =====",
        *[f"- {tip}" for tip in tips]
    ]

    output = "\n".join(report)
    print("\n" + output)

    print("\n===== COLORED STATUS =====")
    print("DNS:", color_status("PASS" if addresses else "FAIL"))
    print("Internet:", color_status("PASS" if internet_ok else "FAIL"))
    print("HTTPS:", color_status("PASS" if https_ok else "FAIL"))
    print("Score:", color_status(quality))
    print("Overall:", color_status("PASS" if overall == "PASS" else "FAIL"))

    os.makedirs("reports", exist_ok=True)
    safe_time = datetime.now().strftime("%Y%m%d_%H%M%S")

    data = {
        "version": VERSION,
        "date": date,
        "target": domain,
        "interfaces": interfaces,
        "gateways": gateways,
        "dns": {
            "status": bool(addresses),
            "addresses": addresses,
            "response_ms": dns_time
        },
        "internet": {
            "status": internet_ok,
            "http_status": http_status,
            "response_ms": internet_time
        },
        "https": {
            "status": https_ok,
            "http_status": https_status,
            "response_ms": https_time
        },
        "ip_versions": {
            "ipv4": ipv4,
            "ipv6": ipv6
        },
        "ip_connectivity": {
            "ipv4": ipv4_test,
            "ipv6": ipv6_test
        },
        "latency_analysis": {
            "https_level": latency_analysis(https_time)
        },
        "quality_score": score,
        "network_quality": quality,
        "recommendations": tips,
        "overall": overall
    }

    json_path = f"reports/report_{safe_time}.json"
    text_path = f"reports/report_{safe_time}.txt"

    with open(json_path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)

    with open(text_path, "w", encoding="utf-8") as file:
        file.write(output + "\n")

    with open(REPORT, "w", encoding="utf-8") as file:
        file.write(output + "\n")

    with open(HISTORY, "a", encoding="utf-8") as file:
        file.write(output + "\n" + "=" * 50 + "\n")

    print("\nJSON report saved:", json_path)
    print("Text report saved:", text_path)
    print("Report saved:", REPORT)
    print("History saved:", HISTORY)
    print("===== DIAGNOSTIC COMPLETE =====")


if __name__ == "__main__":
    main()
