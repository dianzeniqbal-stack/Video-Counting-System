# Video Counting System

Sistem penghitungan kendaraan otomatis berbasis **Computer Vision (YOLOv8)** yang memproses rekaman CCTV untuk menghitung jumlah kendaraan (mobil, bus, truk, motor) yang melintasi garis virtual.

## Arsitektur

```
video_counting/
├── api-videocounting.py      # API server (Flask, port 5093) — upload video & proses counting
├── client-videocounting.py   # Client server (Flask, port 5094) — serve frontend
├── main.py                   # Main engine — real-time RTSP stream + YOLO detection + HLS
├── api.py                    # API server (Flask, port 5000) — manajemen lokasi, JWT auth, data historis
├── websocket_server.py       # WebSocket Secure (WSS) server — broadcast real-time ke client
├── check_ping.py             # Monitoring CCTV — ping + broadcast status via WhatsApp
├── index.php                 # PHP frontend alternatif
├── client/
│   ├── index.html            # Frontend utama (HTML)
│   ├── script.js             # Frontend logic (JS)
│   └── style.css             # Frontend styling (CSS)
├── logs/
│   └── count.log             # Log proses counting
├── models/                   # Folder untuk model YOLO (.pt / .engine)
├── uploads/
│   ├── video.mp4             # Video yang diupload untuk diproses
│   └── form_data.json        # Metadata job (job_id, lokasi, waktu)
├── job_status.json           # Status job terakhir
├── job_status.json.save      # Backup status job
└── .vscode/
    └── sftp.json             # Konfigurasi SFTP deployment
```

## Komponen Utama

### 1. API Server (`api-videocounting.py`) — Port **5093**
- Endpoint upload video (`/api/upload_video`)
- Submit job counting (`/api/submit`)
- Cek status job (`/api/status/<job_id>`)
- Ambil daftar lokasi (`/api/getLocation`)
- Memproses video dengan YOLOv8 di background thread

### 2. Client Server (`client-videocounting.py`) — Port **5094**
- Serve frontend SPA (Single Page Application)
- Statis file server untuk `client/` folder

### 3. Main Engine (`main.py`)
- Real-time processing dari RTSP stream CCTV
- Deteksi kendaraan dengan YOLOv8 + BotSORT tracker
- Crossing detection pada garis virtual (hingga 4 garis)
- HLS streaming output video
- MJPEG stream untuk live view
- Menyimpan hasil ke database MySQL

### 4. API Management (`api.py`) — Port **5000**
- Manajemen lokasi CCTV (CRUD)
- Autentikasi JWT
- Konfigurasi garis virtual per lokasi
- Data historis counting (per menit/jam/hari)
- Restart/monitor proses AI per lokasi
- Integrasi WhatsApp notification

### 5. WebSocket Server (`websocket_server.py`) — Port **5555** (WSS)
- Broadcast real-time data ke semua client yang terhubung
- Menggunakan SSL/TLS (Let's Encrypt)

### 6. Monitoring (`check_ping.py`)
- Ping berkala ke IP CCTV
- Broadcast status (online/offline) + data counting ke grup WhatsApp

## Teknologi

- **Backend**: Python, Flask, Flask-JWT-Extended, Flask-CORS
- **Computer Vision**: Ultralytics YOLOv8, OpenCV, PyAV
- **Tracking**: BotSORT
- **Database**: MySQL
- **Frontend**: HTML, CSS, JavaScript (Vanilla)
- **Streaming**: HLS (FFmpeg), MJPEG
- **WebSocket**: websockets (Python)
- **Deployment**: SFTP (VS Code)

## Cara Menjalankan

### Prasyarat
```bash
pip install flask flask-cors flask-jwt-extended ultralytics opencv-python mysql-connector-python websockets av numpy bcrypt
```

### Jalankan API Server (Counting)
```bash
python api-videocounting.py
# Berjalan di http://0.0.0.0:5093
```

### Jalankan Client Server
```bash
python client-videocounting.py
# Berjalan di http://0.0.0.0:5094
```

### Jalankan Main Engine (Real-time)
```bash
python main.py <location_id>
```

### Jalankan WebSocket Server
```bash
python websocket_server.py
# WSS di wss://0.0.0.0:5555
```

## API Endpoints

| Method | Endpoint | Deskripsi |
|--------|----------|-----------|
| GET | `/api/getLocation` | Ambil daftar lokasi aktif |
| POST | `/api/upload_video` | Upload file video |
| POST | `/api/submit` | Submit job counting |
| GET | `/api/status/<job_id>` | Cek status job |
| POST | `/login` | Login (JWT) |
| POST | `/list_location` | List semua lokasi |
| POST | `/set_location` | Tambah/update lokasi |
| POST | `/del_location` | Nonaktifkan lokasi |
| POST | `/set_line` | Konfigurasi garis virtual |
| POST | `/get_data` | Data historis counting |
| POST | `/send_wa` | Kirim notifikasi WhatsApp |

## Lisensi

Proyek internal — Waskita Toll Road