# 01 — Filling Tank (Timers)

Proyek otomasi **Filling Tank** berbasis timer menggunakan **Factory I/O** (`3 - Filling Tank (Timers)`), **Omron CX-Programmer / CX-Simulator**, **NetToCxSim v0.6.2 (FINS/TCP)**, dan **Python Bridge** (zero dependencies).

## Struktur Folder

```text
01-filling-tank/
├── README.md
├── .vscode/
│   ├── launch.json
│   └── settings.json
├── bridge/
│   └── bridge_filling_tank.py
├── factoryio/
│   └── Filling_Tank_Connected.factoryio
└── plc/
    ├── mnemonics_filling_tank.txt
    └── symbols_filling_tank.txt
```

## Peta Alamat I/O

| Simbol | Alamat Omron | Mapping Factory I/O | Keterangan |
| :--- | :---: | :---: | :--- |
| `BTN_FILL` | `W0.00` | `Input 0` (NO) | Tombol isi tangki (8 detik) |
| `BTN_DISCHARGE` | `W0.01` | `Input 1` (NC) | Tombol kuras tangki (8 detik) |
| `VALVE_FILL` | `W8.00` | `Coil 0` | Katup pengisian tangki |
| `VALVE_DISCHARGE` | `W8.01` | `Coil 1` | Katup pengosongan tangki |
| `LAMP_FILLING` | `W8.02` | `Coil 2` | Lampu indikator mengisi |
| `LAMP_DISCHARGING` | `W8.03` | `Coil 3` | Lampu indikator mengosongkan |
| `DISP_TIMER` | `D100` | `Holding Register 0` | Countdown timer (`0.1 s`) |

## Cara Kerja

- Tekan **`Fill`** (`W0.00`, NO / rising edge `DIFU W60.00`) → `Fill valve` & lampu `Filling` menyala **8 detik** (`TIM 0000 #80`), lalu mati otomatis.
- Tekan **`Discharge`** (`W0.01`, NC / falling edge `DIFD W60.01`) → `Discharge valve` & lampu `Discharging` menyala **8 detik** (`TIM 0001 #80`), lalu mati otomatis.
- Dilengkapi interlock sehingga pengisian dan pengosongan tidak aktif bersamaan.

## Cara Menjalankan

1. **CX-Programmer**: buat project baru (misal `CP1H`) → tempel `plc/symbols_filling_tank.txt` ke *Global Symbols* → tempel `plc/mnemonics_filling_tank.txt` ke *Mnemonics View* → **Work Online Simulator** (`RUN / Monitor`).
2. **NetToCxSim v0.6.2**: pastikan **FINS TCP Server** aktif di `127.0.0.1:9600` (`PLC: 1 | HMI: 10`).
3. **Factory I/O**: buka `factoryio/Filling_Tank_Connected.factoryio` → cek `Modbus TCP/IP Server` (`Port 502`, `Slave ID 1`) → tekan **Play**.
4. **VS Code**: buka folder `01-filling-tank` → tekan **`F5`** untuk menjalankan bridge.
