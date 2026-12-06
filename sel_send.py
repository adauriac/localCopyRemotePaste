#!/usr/bin/env python3
# Usage : ./sel_send.py IP_DE_T
import socket, struct, subprocess, sys, time

HOST = sys.argv[1]
PORT = 5799
TOKEN = b"change-moi"      # même valeur des deux côtés
last = None

while True:
    try:
        cur = subprocess.run(["xclip", "-o", "-selection", "primary"],
                             capture_output=True, timeout=2).stdout
    except Exception:
        cur = b""
    if cur and cur != last and len(cur) < 1_000_000:
        try:
            with socket.create_connection((HOST, PORT), timeout=3) as s:
                s.sendall(TOKEN + b"\n" + struct.pack(">I", len(cur)) + cur)
            last = cur
        except OSError:
            pass            # T injoignable, on réessaiera
    time.sleep(0.3)
