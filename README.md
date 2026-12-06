# X → T mouse selection sharing

Select text with the mouse on a desktop machine (**X**, running XFCE / X11) and paste it with the middle mouse button into a text-only Linux console on another machine (**T**), over the LAN.

## Use case

Two computers are connected to the same LAN. Computer T is short of memory, so it runs no X server and is used only through text consoles. Computer X runs an X server and is used to browse the web. You want to select text in the browser on X with the mouse and paste it, with the mouse, into a terminal on T.

- **X** runs XFCE: a full graphical desktop with a mouse, where text can be selected and copied as usual.
- **T** has no graphical environment at all, only text terminals on Linux consoles (with a mouse).

The goal was to keep the familiar mouse workflow across the two machines: select text on X with the mouse, then paste it on T with the mouse, without retyping it and without going through a file transfer, an intermediate editor or a terminal multiplexer. The standard tools do not cover this, because the X11 selection only exists inside X, and a bare Linux console has no clipboard that a remote program can fill.

These two scripts bridge that gap: one runs on X and sends the selection over the network, the other runs on T and turns a middle click into the pasted text.

Two small Python scripts:

| Script | Runs on | Role |
|---|---|---|
| `sel_send.py` | X | Watches the X11 PRIMARY selection (the text highlighted with the mouse) and sends it to T over TCP whenever it changes. |
| `sel_recv.py` | T | Listens for the text, keeps the latest one, and on a middle click types it into the active virtual console. |

## How it works

1. On X, `sel_send.py` polls the PRIMARY selection with `xclip` every 0.3 s.
2. When the selection changes, it opens a TCP connection to T (port 5799) and sends a shared token followed by the text.
3. On T, `sel_recv.py` stores the most recent text.
4. It also reads raw mouse events from `/dev/input/mice`. On a middle-button press, it injects the stored text into the currently active virtual terminal using the `TIOCSTI` ioctl, as if it had been typed on the keyboard.

## Requirements

**On X**

- Linux with an X11 session (XFCE or any other)
- Python 3
- `xclip` (`sudo apt install xclip`)

**On T**

- Linux text console with a mouse
- Python 3
- Root access (needed to read `/dev/input/mice` and to use `TIOCSTI`)
- `gpm` stopped (see below)

## Setup

### 1. Choose a shared token

Edit the `TOKEN` value in **both** scripts and set the same secret string in each.

### 2. Prepare T

Recent kernels (6.2 and later) disable `TIOCSTI` by default. Re-enable it:

```sh
sudo sysctl dev.tty.legacy_tiocsti=1
```

To make it persistent, add `dev.tty.legacy_tiocsti=1` to a file in `/etc/sysctl.d/`.

Stop `gpm`, otherwise a middle click would also paste its own, older selection buffer:

```sh
sudo systemctl stop gpm
```

If `/dev/input/mice` does not exist, load the module:

```sh
sudo modprobe mousedev
```

Make sure the firewall on T allows incoming TCP connections on port 5799.

### 3. Run

On T (as root):

```sh
sudo python3 sel_recv.py
```

On X:

```sh
python3 sel_send.py IP_OF_T
```

### 4. Use

Select text with the mouse on X, then middle-click in the console on T.

## Security notes

- The token is only a minimal safeguard. Traffic is **not encrypted**. Use this on a trusted LAN only, and never expose port 5799 to the Internet.
- Pasted text is typed into the console exactly as it was selected. Multi-line text pasted into a shell **will execute the commands**. Check what you select before pasting.
- `sel_recv.py` runs as root and injects keystrokes into your console. Anyone who knows the token and can reach T on port 5799 can make T type text on its active terminal.

## Troubleshooting

| Symptom | Likely cause and fix |
|---|---|
| `PermissionError` on `/dev/input/mice` | The script is not running as root. Use `sudo`. |
| `Operation not permitted` when pasting | `dev.tty.legacy_tiocsti` is still `0`. Run the `sysctl` command above. |
| Text is pasted twice | `gpm` is still running. Stop it. |
| Nothing arrives on T | Wrong IP, firewall blocking port 5799, or the tokens differ between the two scripts. |
| Middle click has no effect | Your mouse may send 4-byte packets (IntelliMouse mode). The packet parsing in `sel_recv.py` must be adapted, or switched to `python-evdev`. |

## Limitations

- Only the PRIMARY selection (text highlighted with the mouse) is shared, not the CLIPBOARD (`Ctrl+C`).
- Text is limited to 1 MB.
- Transfer is one-way, from X to T.
- The text is injected into whichever virtual console is active, not into a specific one.
# localCopyRemotePaste
