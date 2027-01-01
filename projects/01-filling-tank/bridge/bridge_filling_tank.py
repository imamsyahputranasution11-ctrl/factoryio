#!/usr/bin/env python3
"""
Bridge Python: Filling_Tank_Connected.factoryio <-> NetToCxSim v0.6.2 (FINS/TCP)
Zero external dependencies (library standar Python saja).
"""

import argparse
import socket
import struct
import sys
import time

FINS_HOST = "127.0.0.1"
FINS_PORT = 9600
FINS_DA1 = 1   # Node PLC di NetToCxSim
FINS_SA1 = 10  # Node HMI/PC di NetToCxSim

MODBUS_HOST = "127.0.0.1"
MODBUS_PORT = 502
MODBUS_UNIT_ID = 1

POLL_INTERVAL = 0.05  # 50 ms


class FinsTcpClient:
    AREA_WR_WORD = 0xB1
    AREA_DM_WORD = 0x82

    def __init__(self, host: str, port: int, da1: int = 1, sa1: int = 10, timeout: float = 2.0):
        self.host = host
        self.port = port
        self.da1 = da1
        self.sa1 = sa1
        self.timeout = timeout
        self.sid = 0
        self.sock: socket.socket | None = None

    def connect(self) -> None:
        self.close()
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(self.timeout)
        sock.connect((self.host, self.port))
        self.sock = sock
        sock.sendall(struct.pack(">4sIIII", b"FINS", 12, 0, 0, self.sa1))
        hdr = self._recv_exact(8)
        magic, length = struct.unpack(">4sI", hdr)
        if magic != b"FINS":
            raise RuntimeError(f"Magic FINS/TCP tidak valid: {magic!r}")
        body = self._recv_exact(length)
        cmd, err, client_node, server_node = struct.unpack(">IIII", body[:16])
        if cmd != 1 or err != 0:
            raise RuntimeError(f"Handshake FINS/TCP gagal: cmd={cmd}, err=0x{err:08X}")
        if client_node:
            self.sa1 = client_node & 0xFF
        if server_node:
            self.da1 = server_node & 0xFF

    def _recv_exact(self, n: int) -> bytes:
        assert self.sock is not None
        buf = bytearray()
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise ConnectionError("Koneksi FINS/TCP terputus")
            buf.extend(chunk)
        return bytes(buf)

    def _send_and_recv(self, pdu: bytes) -> bytes:
        assert self.sock is not None
        self.sid = (self.sid + 1) & 0xFF
        fins_hdr = struct.pack("BBBBBBBBBB", 0x80, 0x00, 0x02, 0x00, self.da1, 0x00, 0x00, self.sa1, 0x00, self.sid)
        frame = fins_hdr + pdu
        self.sock.sendall(struct.pack(">4sIII", b"FINS", 8 + len(frame), 2, 0) + frame)
        hdr = self._recv_exact(8)
        magic, length = struct.unpack(">4sI", hdr)
        if magic != b"FINS":
            raise RuntimeError(f"Magic FINS/TCP tidak valid: {magic!r}")
        body = self._recv_exact(length)
        cmd, err = struct.unpack(">II", body[:8])
        if cmd != 2 or err != 0:
            raise RuntimeError(f"FINS/TCP frame error: cmd={cmd}, err=0x{err:08X}")
        resp = body[8:]
        if resp[12:14] != b"\x00\x00":
            raise RuntimeError(f"FINS Error End Code: {resp[12:14].hex().upper()}")
        return resp[14:]

    def read_words(self, area: int, start_word: int, count: int) -> list[int]:
        data = self._send_and_recv(struct.pack(">BB B H B H", 1, 1, area, start_word, 0, count))
        return list(struct.unpack(f">{count}H", data[: count * 2]))

    def write_words(self, area: int, start_word: int, values: list[int]) -> None:
        payload = struct.pack(f">{len(values)}H", *[v & 0xFFFF for v in values])
        self._send_and_recv(struct.pack(">BB B H B H", 1, 2, area, start_word, 0, len(values)) + payload)

    def close(self) -> None:
        if self.sock:
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None


class ModbusTcpClient:
    def __init__(self, host: str, port: int, unit_id: int = 1, timeout: float = 2.0):
        self.host = host
        self.port = port
        self.unit_id = unit_id
        self.timeout = timeout
        self.tid = 0
        self.sock: socket.socket | None = None

    def connect(self) -> None:
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect((self.host, self.port))

    def close(self) -> None:
        if self.sock:
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None

    def _recv_exact(self, n: int) -> bytes:
        assert self.sock is not None
        buf = bytearray()
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise ConnectionError("Koneksi Modbus TCP terputus")
            buf.extend(chunk)
        return bytes(buf)

    def _request(self, pdu: bytes) -> bytes:
        assert self.sock is not None
        self.tid = (self.tid + 1) & 0xFFFF
        self.sock.sendall(struct.pack(">HHHB", self.tid, 0, len(pdu) + 1, self.unit_id) + pdu)
        _, _, length, _ = struct.unpack(">HHHB", self._recv_exact(7))
        body = self._recv_exact(length - 1)
        if body[0] & 0x80:
            raise RuntimeError(f"Modbus exception FC={body[0]:#x} code={body[1]}")
        return body

    def read_discrete_inputs(self, start: int, count: int) -> list[bool]:
        data = self._request(struct.pack(">BHH", 0x02, start, count))[2:]
        return [bool((data[i // 8] >> (i % 8)) & 1) for i in range(count)]

    def write_multiple_coils(self, start: int, values: list[bool]) -> None:
        buf = bytearray((len(values) + 7) // 8)
        for i, val in enumerate(values):
            if val:
                buf[i // 8] |= 1 << (i % 8)
        self._request(struct.pack(">BHHB", 0x0F, start, len(values), len(buf)) + bytes(buf))

    def write_single_register(self, addr: int, val: int) -> None:
        self._request(struct.pack(">BHH", 0x06, addr, val & 0xFFFF))


def run_test() -> None:
    fins = FinsTcpClient(FINS_HOST, FINS_PORT, FINS_DA1, FINS_SA1)
    try:
        fins.connect()
        w8 = fins.read_words(FinsTcpClient.AREA_WR_WORD, 8, 1)[0]
        d100 = fins.read_words(FinsTcpClient.AREA_DM_WORD, 100, 1)[0]
        print(f"[OK] NetToCxSim aktif! W8=0x{w8:04X}, D100={d100}")
    except Exception as exc:
        print(f"[GAGAL] {exc}")
        sys.exit(1)
    finally:
        fins.close()


def run_bridge() -> None:
    print("=== Bridge Filling Tank (Factory I/O <-> NetToCxSim FINS/TCP) ===")
    fins = FinsTcpClient(FINS_HOST, FINS_PORT, FINS_DA1, FINS_SA1)
    mb = ModbusTcpClient(MODBUS_HOST, MODBUS_PORT, MODBUS_UNIT_ID)
    last_print = 0.0
    try:
        while True:
            try:
                fins.connect()
                print(f"[OK] Terhubung ke NetToCxSim (PLC={fins.da1}, HMI={fins.sa1}).")
                mb.connect()
                print("[OK] Terhubung ke Factory I/O Modbus TCP Server.")
                while True:
                    # 1. Baca Fill (0) & Discharge (1) -> W0.00, W0.01
                    ins = mb.read_discrete_inputs(0, 2)
                    w0 = (1 if ins[0] else 0) | (2 if ins[1] else 0)
                    fins.write_words(FinsTcpClient.AREA_WR_WORD, 0, [w0])

                    # 2. Baca W8.00..W8.03 -> tulis Coils 0..3
                    w8 = fins.read_words(FinsTcpClient.AREA_WR_WORD, 8, 1)[0]
                    coils = [bool((w8 >> b) & 1) for b in range(4)]
                    mb.write_multiple_coils(0, coils)

                    # 3. Baca Timer Display D100 -> tulis Holding Register 0 (opsional jika register aktif)
                    d100 = fins.read_words(FinsTcpClient.AREA_DM_WORD, 100, 1)[0]
                    try:
                        mb.write_single_register(0, d100)
                    except Exception:
                        pass

                    now = time.monotonic()
                    if now - last_print >= 1.0:
                        last_print = now
                        print(
                            f"[RUN] FillBtn={int(ins[0])} DischBtn={int(ins[1])} | "
                            f"FillValve={int(coils[0])} DischValve={int(coils[1])} | Timer={d100}"
                        )
                    time.sleep(POLL_INTERVAL)
            except KeyboardInterrupt:
                raise
            except Exception as exc:
                print(f"[WAIT] {exc} — mencoba ulang dalam 2 detik...")
                mb.close()
                fins.close()
                time.sleep(2.0)
    except KeyboardInterrupt:
        print("\n[STOP] Bridge dihentikan.")
    finally:
        mb.close()
        fins.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--test", action="store_true")
    if p.parse_args().test:
        run_test()
    else:
        run_bridge()
