import socket
import ssl
import urllib.request

domain = input("Enter domain (e.g. example.com): ").strip()

print("\n===== DNS CHECK =====")
try:
    results = socket.getaddrinfo(domain, None)
    addresses = sorted({item[4][0] for item in results})
    for address in addresses:
        print("IP:", address)
except socket.gaierror as error:
    print("DNS Error:", error)

print("\n===== HTTPS CHECK =====")
try:
    context = ssl.create_default_context()
    with urllib.request.urlopen(
        "https://" + domain,
        timeout=10,
        context=context
    ) as response:
        print("Status:", response.status)
        print("Server:", response.headers.get("Server", "Unknown"))
except Exception as error:
    print("HTTPS Error:", error)
