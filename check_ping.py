import os
import time
import platform
import requests
import json
import mysql.connector
from datetime import datetime
from colorama import Fore, Style


# mapping cctv_name -> ip + id di database
HOSTS = {
    "Cerme Arah Lamongan": {"link": "https://waskita-tollroad.app-intracs.co.id:5001/video_feed", "ip": "10.20.12.11", "id": "1"},
    "Cerme Arah Surabaya": {"link": "https://waskita-tollroad.app-intracs.co.id:5002/video_feed","ip": "10.20.2.11", "id": "2"},
    
}

# interval kirim pesan (detik)
INTERVAL = 2400
API_URL = "http://172.29.100.7:10901/send_wa"

# konfigurasi database
DB_CONFIG = {
    "host": "localhost",
    "user": "pcs",
    "password": "123456",
    "database": "counting_app"
}

def ping(host: str) -> bool:
    param = "-n 1" if platform.system().lower() == "windows" else "-c 1"
    command = f"ping {param} {host} > nul 2>&1" if platform.system().lower() == "windows" else f"ping {param} {host} > /dev/null 2>&1"
    return os.system(command) == 0

def get_latest_count(cctv_id: str):
    """Ambil data terbaru dari tabel live_count berdasarkan cctv_id"""
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT location_id, timestamp, sum(car) as car, sum(bus) as bus, sum(truck) as truck, sum(motorcycle) as motor
            FROM live_count
            WHERE location_id = %s
        """, (cctv_id,))
        row = cursor.fetchone()

        cursor.close()
        conn.close()

        return row
    except Exception as e:
        print(f"[ERROR] Gagal query database {cctv_id}: {e}")
        return None

def main():
    status_last = {name: None for name in HOSTS}

    while True:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        message_lines = [f"STATUS CCTV ({now})\n"]

        for name, info in HOSTS.items():
            ip = info["ip"]
            cctv_id = info["id"]
            url = info["link"]
        
            online = ping(ip)
            status = "ONLINE ✅" if online else "OFFLINE ❌"

            if status_last[name] != status:
                if "ONLINE" in status:
                    print(f"[ALERT] {name} : sudah ONLINE kembali.")
                else:
                    print(f"[ALERT] {name} : terdeteksi OFFLINE.")

            status_last[name] = status
            message_lines.append(f"{name} : {status}")

            # ambil data live_count per cctv_id
            live_data = get_latest_count(cctv_id)
            if live_data:
                message_lines.append(
                    f"  🚗 {live_data['timestamp']} | Car: {live_data['car']}, Truck: {live_data['truck']}, Bus: {live_data['bus']} , Motor: {live_data['motor']}\n"
                )
                message_lines.append(f"Live Streaming : {url}\n\n")
            else:
                message_lines.append("  🚗 Tidak ada data kendaraan")

        message_lines.append("\nPesan Otomatis : Kami Akan infokan status cctv setiap 1 jam sekali, Terimakasih.")
        message_text = "\n".join(message_lines)

        payload = {
            "destination": "120363425391808287@g.us",
            "message": message_text,
            "isgroup": 1
        }

        try:
            headers = {"Content-Type": "application/json"}
            response = requests.post(API_URL, json=payload, headers=headers, timeout=10)
            print(f"[INFO] Broadcast terkirim, status code: {response.status_code}")
        except Exception as e:
            print(f"[ERROR] Gagal kirim broadcast: {e}")

        time.sleep(INTERVAL)

if __name__ == "__main__":
    main()
