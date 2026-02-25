# BootloaderEmulator

Legacy desktop tool for testing and flashing a microcontroller bootloader over a serial port.

This repository contains a Python/Tkinter GUI (`Bootloader_Tester.py`) that connects to a target device, performs bootloader commands (identify/read/write/erase), and flashes Motorola S-record (`.s19`) files.

## What It Does

- Connects to a serial COM port (`9600` baud, `1s` timeout).
- Performs a bootloader handshake using `ACK/NACK` and a wakeup header.
- Supports bootloader commands:
  - `Identify`
  - `Read`
  - `Write` (random test data)
  - `Erase Sector`
  - `Erase Application`
  - `Flash S-Record File` (`.s19`)
- Computes and sends CRC-16 (table-based) for bootloader frames.

## Files

- `Bootloader_Tester.py`: Main GUI application.
- `Test.py`: Small serial script used to send wakeup frames manually (test/debug).
- `JLR_CHG_WAKEUPMICRO_FLASH.s19`: Example S-record firmware file.
- `Porter_icon.ico`: GUI icon used by the Tkinter app.

## Requirements

This code is written for **Python 2.x** (not Python 3) and uses the Python 2 Tkinter module names:

- `Tkinter`
- `ttk`
- `tkMessageBox`
- `tkFileDialog`
- `thread`

Install dependencies:

- `pyserial` (Python 2 compatible version)
- Tkinter runtime (usually bundled with Python 2 on Windows)

Example (if Python 2 + pip2 are available):

```bash
pip2 install pyserial
```

## Running

```bash
python2 Bootloader_Tester.py
```

Notes:

- On Windows, the app expects `Porter_icon.ico` in the same directory.
- The code auto-populates serial ports using platform-specific scanning (`COMx`, `/dev/tty*`, etc.).
- The GUI assumes at least one serial port is present; otherwise startup may fail when selecting the first dropdown item.

## GUI Workflow (How To Use)

### 1. Connect to the Target

1. Launch `Bootloader_Tester.py`.
2. Select the correct serial port in `Select COM port`.
3. Click `Connect`.
4. Wait for console messages showing the handshake and connection success.

The tool distinguishes two target states during connection:

- `APPLICATION_NOT_PRESENT`: Bootloader already active.
- `APPLICATION_PRESENT`: Application is running and may require wakeup frames before flashing.

### 2. Identify (Bootloader Info)

Use `Identify` to request:

- Bootloader version (4 bytes shown in the GUI)
- Start address
- End address

This is only enabled when the target is detected in bootloader mode.

### 3. Read Memory

Fill:

- `Start Address Of Block` (hex, e.g. `0x1E00`)
- `No.of Bytes` (decimal count)

Click `Read` to dump returned bytes to the console.

### 4. Write Memory (Test Data)

Fill:

- `Start Address Of Block` (hex)
- `No.of Bytes` (decimal)

Click `Write`.

The tool generates random bytes locally and sends them in bootloader write frames (chunked up to 64 bytes per frame in the implementation).

### 5. Erase

- `Erase Sector`: Enter a sector start address (hex) and click `Erase Sector`.
- `Erase Appl.`: Erases the configured application area automatically.

Configured application erase range in the script:

- Start sector: `0x0E00`
- End marker constant: `0x1FCF`
- Erase loop increments by `0x0200` (512-byte sectors) until `< 0x2000`

### 6. Flash an S-record (`.s19`) File

1. Click `Browse` and select an `.s19` file.
2. Click `Flash S-Rec File`.

Flash sequence implemented by the tool:

1. Validates the file looks like S-record (`S0` header + first `S1` line).
2. Performs wakeup/handshake if the application is currently running.
3. Erases the application area.
4. Parses each `S1` record and sends write frames for data whose address is in the application range.

Important behavior:

- The flasher currently processes **`S1` records** (16-bit address records).
- Records below the configured application start address are skipped.
- Some CRC/finalization write steps are present in comments but not active.

## Bootloader Protocol Notes (Inferred from Code)

Constants used by the tool:

- `ACK = 0xFC`
- `NACK = 0xED`
- `WAKEUP_HEADER = 0xE3`
- Commands:
  - `I` (Identify)
  - `R` (Read)
  - `W` (Write)
  - `E` (Erase)

The app uses a CRC-16 lookup table (`CalcCRC_OneData`) and appends CRC high/low bytes to command frames.

## `Test.py` (Wakeup Test Script)

`Test.py` is a minimal serial script that opens `COM1` and sends three predefined wakeup frames. It is useful for quick protocol experimentation but is not required for normal GUI use.

## Limitations / Modernization Notes

- Python 2-only codebase.
- Uses `thread` and shared globals heavily (no thread safety).
- Tkinter callbacks and thread interactions are fragile in modern Python environments.
- Flash parser supports `S1` records only (not `S2`/`S3`).
- Error handling is basic and mostly GUI message boxes.

## Quick Start (Windows, legacy environment)

1. Install Python 2.7.
2. Install `pyserial` for Python 2.
3. Connect target hardware over UART/USB serial.
4. Run `python2 Bootloader_Tester.py`.
5. Select COM port and click `Connect`.
6. Use `Identify` / `Read` / `Write` / `Erase`, or browse and flash an `.s19`.
