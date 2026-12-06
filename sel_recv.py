#!/usr/bin/env python3
# Usage : sudo ./sel_recv.py
import fcntl, os, socket, struct, termios, threading

PORT = 5799
TOKEN = b"change-moi"
text = b""

def recv_exact(c, n):
    buf = b""
    while len(buf) < n:
        d = c.recv(n - len(buf))
        if not d:
            raise EOFError
        buf += d
    return buf

def server():
    global text
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", PORT))
    srv.listen(5)
    while True:
        c, _ = srv.accept()
        try:
            c.settimeout(5)
            line = b""
            while not line.endswith(b"\n"):
                line += recv_exact(c, 1)
                if len(line) > 100:
                    raise ValueError
            if line[:-1] != TOKEN:
                continue
            n = struct.unpack(">I", recv_exact(c, 4))[0]
            if n < 1_000_000:
                text = recv_exact(c, n)
        except Exception:
            pass
        finally:
            c.close()

def inject(data):
    vt = open("/sys/class/tty/tty0/active").read().strip()   # ex. "tty1"
    fd = os.open("/dev/" + vt, os.O_RDWR)
    try:
        for b in data:
            fcntl.ioctl(fd, termios.TIOCSTI, bytes([b]))
    finally:
        os.close(fd)

threading.Thread(target=server, daemon=True).start()

mouse = open("/dev/input/mice", "rb", buffering=0)
middle_was_down = False
while True:
    pkt = mouse.read(3)
    if len(pkt) < 3 or not (pkt[0] & 0x08):    # paquet mal aligné
        continue
    middle = bool(pkt[0] & 0x04)
    if middle and not middle_was_down and text:
        inject(text)
    middle_was_down = middle
