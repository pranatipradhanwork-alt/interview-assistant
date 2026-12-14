"""Wait for Cloudflare's free tunnel to print its https link, then show it as a
QR code in the terminal so the phone can open it with the camera.

Why a tunnel: phones only allow the microphone on https pages. The tunnel
gives the Mac app a temporary https address (new each time) for free.
"""
import re
import sys
import time
from pathlib import Path

import qrcode

log = Path(sys.argv[1])
pattern = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")

for _ in range(60):  # wait up to 30 s
    match = pattern.search(log.read_text(errors="ignore")) if log.exists() else None
    if match:
        url = match.group(0)
        qr = qrcode.QRCode(border=1)
        qr.add_data(url)
        qr.print_ascii(invert=True)
        print(f"\n  Phone link: {url}\n  Scan the QR code, then enter your PIN.\n"
              "  A brand-new link can take about a minute to start working.\n")
        sys.exit(0)
    time.sleep(0.5)

print("Could not get a tunnel link. Check your internet and try again.")
sys.exit(1)
