import socket
import ssl
import urllib.request
import subprocess
from datetime import datetime

def run_command(args):
    try:
        return subprocess.run(
            args, capture_output=True, text=True, timeout=5
        ).stdout
    except Exception:
        return ""

def get_interfaces():
    interfaces = []
    output = run_command(["ip", "-o", "-4", "addr", "show"])

    for line in output.splitlines():
        parts = line.split()
        if len(parts) >= 4:
            name = parts[1]
            address = parts[3]
            if name == "lo":
                kind = "Loopback"
            elif name.startswith(("wlan", "wifi")):
                kind = "Wi-Fi"
            elif "lte" in name.lower() or name.startswith(("rmnet", "ccmni")):
                kind = "Mobile Data"
            else:
                kind = "Other"

            interfaces.append((name, kind, address))

    return interfaces

def get_gateway():
    output = run_command(["ip", "route", "show", "default"])
    for line in output.splitlines():
        parts = line.split()
        if "via" in parts:
            return parts[parts.index("via") + 1]
    return None

def run_diagnostics(domain):
    report = []

    def show(message):
        print(message)
        report.append(message)

    show("===== NETWORK DIAGNOSTIC v2.1 =====")
    show("Date: " + str(datetime.now()))
    show("Target: " + domain)

    show("\n===== NETWORK INTERFACES =====")
    interfaces = get_interfaces()

    if interfaces:
        for name, kind, address in interfaces:
            show(f"{name} | {kind} | {address}")
    else:
        show("No interfaces detected")

    show("\n===== DNS CHECK =====")
    try:
        addresses = sorted({
            item[4][0] for item in socket.getaddrinfo(domain, None)
        })
        for address in addresses:
            show("IP: " + address)
        show("DNS: SUCCESS")
    except Exception as error:
        show("DNS ERROR: " + str(error))

    show("\n===== INTERNET CHECK =====")
    try:
        request = urllib.request.Request(
            "https://www.google.com/generate_204"
        )
        with urllib.request.urlopen(request, timeout=10) as response:
            show("Internet: CONNECTED")
            show("HTTP Status: " + str(response.status))
    except Exception as error:
        show("Internet Check: FAILED - " + str(error))

    show("\n===== GATEWAY CHECK =====")
    gateway = get_gateway()
    show("Gateway: " + (gateway or "No default gateway exposed"))

    show("\n===== HTTPS CHECK =====")
    try:
        context = ssl.create_default_context()
        request = urllib.request.Request(
            "https://" + domain,
            headers={"User-Agent": "NetworkDiagnostic/2.1"}
        )
        with urllib.request.urlopen(
            request, timeout=10, context=context
        ) as response:
            show("HTTPS: SUCCESS")
            show("Status: " + str(response.status))
            show("Server: " + response.headers.get("Server", "Unknown"))
    except Exception as error:
        show("HTTPS ERROR: " + str(error))

    filename = "diagnostic_report.txt"
    with open(filename, "w") as file:
        file.write("\n".join(report))

    print("\nReport saved:", filename)
    print("===== DIAGNOSTIC COMPLETE =====")

if __name__ == "__main__":
    domain = input("Enter domain (e.g. example.com): ").strip()
    domain = domain.removeprefix("https://").removeprefix("http://")
    domain = domain.split("/")[0]

    if not domain or any(c.isspace() for c in domain):
        print("Invalid domain")
    else:
        run_diagnostics(domain)
