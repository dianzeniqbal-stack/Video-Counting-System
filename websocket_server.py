import asyncio
import websockets
import json
import ssl

connected_clients = set()  # Menyimpan semua klien yang terhubung

async def handler(websocket):
    global connected_clients
    print(f"Klien terhubung: {websocket.remote_address}")

    connected_clients.add(websocket)  # Tambah klien ke daftar
    
    try:
        async for message in websocket:
            data = json.loads(message)
            print(f"Pesan dari klien: {data}")

            # Kirim pesan ke semua klien yang terhubung
            await broadcast(data)

    except websockets.exceptions.ConnectionClosedError:
        print(f"Koneksi terputus: {websocket.remote_address}")
    finally:
        connected_clients.remove(websocket)  # Hapus klien saat terputus

async def broadcast(message):
    if connected_clients:
        message_json = json.dumps(message)
        await asyncio.gather(*[client.send(message_json) for client in connected_clients])

async def main():
    # Konfigurasi SSL Context
    ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    
    # Path ke sertifikat Let's Encrypt Anda
    cert_path = "/etc/letsencrypt/live/waskita-tollroad.app-intracs.co.id/fullchain.pem"
    key_path = "/etc/letsencrypt/live/waskita-tollroad.app-intracs.co.id/privkey.pem"
    
    try:
        ssl_context.load_cert_chain(certfile=cert_path, keyfile=key_path)
        
        # Jalankan server dengan parameter ssl
        async with websockets.serve(handler, "0.0.0.0", 5555, ssl=ssl_context):
            print("WebSocket Secure (WSS) berjalan di wss://0.0.0.0:5555")
            await asyncio.Future()  # Run forever
            
    except Exception as e:
        print(f"Gagal memuat sertifikat SSL: {e}")

    # server = await websockets.serve(handler, "0.0.0.0", 5555)
    # print("WebSocket Server berjalan di ws://0.0.0.0:5555")
    # await server.wait_closed()

asyncio.run(main())
