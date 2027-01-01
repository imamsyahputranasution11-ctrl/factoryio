# Factory I/O — Koleksi Proyek Otomasi PLC

Repositori ini berisi kumpulan proyek simulasi otomasi industri menggunakan **Factory I/O**, **Omron CX-Programmer / CX-Simulator**, **NetToCxSim (FINS/TCP)**, dan **Python Bridge** (tanpa dependensi `pip install`).

## Struktur Repositori

```text
factoryio/
├── .gitignore
├── README.md
└── projects/
    └── 01-filling-tank/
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

## Daftar Proyek

| No | Proyek | Kategori | Komunikasi | Status |
| :---: | :--- | :--- | :--- | :---: |
| 01 | [Filling Tank](./projects/01-filling-tank) | Filling Tank (Timers) | Modbus TCP/IP Server ↔ Python ↔ NetToCxSim (FINS/TCP) | Selesai |

## Persyaratan Umum

- **Factory I/O** (driver `Modbus TCP/IP Server`, Port `502`, Slave ID `1`)
- **Omron CX-One / CX-Programmer** + **CX-Simulator**
- **NetToCxSim** (`FINS TCP Server`, Port `9600`, `PLC: 1 | HMI: 10`)
- **Python 3.10+** (library standar saja, tanpa `pip install`)
- **VS Code** (opsional, cukup tekan **`F5`** untuk menjalankan bridge)

## Menambahkan Proyek Baru

1. Buat subfolder baru di dalam `projects/`, contoh: `projects/02-sorting-station/`.
2. Gunakan struktur standar: `plc/`, `factoryio/`, `bridge/`, `.vscode/`, dan `README.md`.
3. Tambahkan baris baru pada tabel **Daftar Proyek** di atas.
