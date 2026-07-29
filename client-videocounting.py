from flask import Flask, send_from_directory
import os

app = Flask(__name__, static_folder='client', static_url_path='')

# Route utama - serve index.html
@app.route('/')
def index():
    return send_from_directory('client', 'index.html')

# Route untuk static files (CSS, JS, dll)
@app.route('/static/<path:filename>')
def static_files(filename):
    return send_from_directory('client', filename)

if __name__ == '__main__':
    # Pastikan folder client ada
    if not os.path.exists('client'):
        print("ERROR: Folder 'client' tidak ditemukan!")
        print("Silakan buat folder 'client' dan masukkan index.html, style.css, script.js")
        exit(1)

    print("""
╔═══════════════════════════════════════════════════════╗
║       Video Counting Client Server                    ║
╠═══════════════════════════════════════════════════════╣
║  Server berjalan di: http://0.0.0.0:5094              ║
║  Akses via:                                           ║
║    • http://localhost:5094                            ║
║    • http://127.0.0.1:5094                            ║
║                                                       ║
║  Pastikan API server (api-videocounting.py)           ║
║  sudah berjalan di port 5093                           ║
║                                                       ║
║  Tekan CTRL+C untuk menghentikan server               ║
╚═══════════════════════════════════════════════════════╝
    """)

    app.run(host='0.0.0.0', port=5094, debug=False, threaded=True)
