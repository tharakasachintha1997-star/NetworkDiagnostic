# NetworkDiagnostic

A Python-based network diagnostic and report analysis toolkit for
authorized network troubleshooting and educational learning.

## Features

### Network Diagnostic v2.7
- Network interface information
- Gateway detection
- DNS connectivity check
- Internet connectivity check
- HTTPS connectivity check
- IPv4 and IPv6 TCP connectivity checks
- Latency measurements
- Network quality score
- Automatic recommendations
- JSON and text reports

### Report Analyzer v2.8
- Reads saved JSON reports
- Displays latest network status
- Compares historical quality scores
- Calculates average, highest and lowest scores
- Shows score trends
- Displays IPv4 and IPv6 status

## Requirements

- Python 3
- Kali Linux, Linux or Termux

## Installation

```bash
git clone https://github.com/tharakasachintha1997-star/NetworkDiagnostic.git
cd NetworkDiagnostic
python3 network_check.py
python3 report_analyzer.py
python3 -m unittest discover -s tests -v
Purpose
Designed for educational purposes and authorized network troubleshooting.
Author
tharakasachintha1997-star
License
MIT No Attribution (MIT-0)
