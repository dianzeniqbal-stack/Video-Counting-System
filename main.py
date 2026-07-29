import cv2
from ultralytics import YOLO
import mysql.connector
import sys, datetime, ast, os, time
import asyncio
import json
from datetime import datetime, timedelta
import threading
import bcrypt, hashlib
import subprocess
import signal
import numpy as np
import ssl
import av
import glob
from flask_cors import CORS
from flask import Flask, Response, request, jsonify, send_from_directory, make_response
import logging


# BASE_PATH = "/home/user/counting_app/"
# logging.basicConfig(filename=BASE_PATH + "logs/count.log", level=logging.INFO)

# app = Flask(__name__, static_url_path=BASE_PATH + 'Events')
# CORS(app)

# # Load YOLOv8 model
# # model = YOLO("best-704900.pt")  # Ganti dengan model kamu jika perlu
# model = YOLO("best-704900.engine") 


# # Hanya deteksi kendaraan berikut
# VEHICLE_CLASSES = ['car', 'bus', 'truck']
# VEHICLE_CLASS_IDS = [2, 4, 3]
# # VEHICLE_CLASS_IDS = [2, 5, 7, 3]

# # Warna setelah crossing
# COLOR_MAPPING = {
#     'car': (0, 255, 0),         # Hijau
#     'bus': (0, 0, 255),         # Merah
#     'truck': (255, 255, 0),     # Kuning
# }

# tracker_config = { 
#     "tracker_type": "botsort",
#     "track_buffer": 30,           # ~ max_age
#     "match_thresh": 0.8,          # IOU threshold
#     "track_high_thresh": 0.6,     # deteksi diterima untuk tracking
#     "1": 0.1,      # deteksi dipertimbangkan untuk pencocokan
#     "new_track_thresh": 0.6       # ambang threshold untuk track baru
# }

# # Garis crossing: (x1, y1, x2, y2, line_id)
# lines = []
# arrows = []
# # State tracking
# crossed_ids = set()
# prev_bboxes = {}

# modify = 0
# crossing_counts = {}  # Dictionary {line_id: {"car": 0, "motorcycle": 0, ...}}
# line_label = {}
# output_frame = None
# origin_frame = None
# todayDate_before = datetime.now().strftime("%Y-%m-%d")
# process = None
# legend_box = {}
# frame_lock = threading.Lock()

# # ----------------------------------------------------------------API------------------------------------------------------------------------------------

# def run_flask():
#     # context = ssl.SSLContext(ssl.PROTOCOL_TLS)
#     # context.load_cert_chain('key_https/cert.pem', 'key_https/key.pem')
#     app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
#     # app.run(host='0.0.0.0', port=5000, debug=False, threaded=True, ssl_context=('/etc/letsencrypt/live/waskita-tollroad.app-intracs.co.id/fullchain.pem', '/etc/letsencrypt/live/waskita-tollroad.app-intracs.co.id/privkey.pem'))


# @app.route('/hls')
# def serve_hls():
#     response = make_response(send_from_directory(BASE_PATH + 'Events', 'hls.m3u8'))
#     response.headers['Access-Control-Allow-Origin'] = '*'
#     response.headers['Access-Control-Allow-Methods'] = 'GET, OPTIONS'
#     response.headers['Access-Control-Allow-Headers'] = 'Origin, Content-Type, Accept'
#     response.headers['Cross-Origin-Resource-Policy'] = 'cross-origin'
#     return response

# @app.after_request
# def after_request(response):
#     response.headers['Access-Control-Allow-Origin'] = '*'
#     response.headers['Access-Control-Allow-Headers'] = 'Content-Type,Authorization'
#     response.headers['Access-Control-Allow-Methods'] = 'GET,PUT,POST,DELETE,OPTIONS'
#     return response

# @app.route('/<path:filename>')
# def serve_segments(filename):
#     # misal segment_hls_000.ts
#     return send_from_directory(BASE_PATH + 'Events', filename)

# @app.route('/mjpeg')
# def video_feed():
#     return Response(generate("processed"), mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/stream')
# def stream():
#     return Response(generate("origin"), mimetype='multipart/x-mixed-replace; boundary=frame')

# def generate(type):
#     global output_frame, origin_frame
    
#     while True:
#         try :
#             _frame = origin_frame
#             if type == "processed":
#                 _frame = output_frame

#             with frame_lock:
#                 frame_copy = _frame.copy() if _frame is not None else None

#             if frame_copy is None:
#                 time.sleep(0.01)
#                 continue

#             # Pastikan frame valid (opsional)
#             if not isinstance(frame_copy, np.ndarray):
#                 logging.warning(f"[{datetime.now()}] Invalid frame type")
#                 # print("Invalid frame type")
#                 continue

#             # Encode frame ke JPEG
#             ret, buffer = cv2.imencode('.jpg', frame_copy)
#             if not ret:
#                 logging.warning(f"[{datetime.now()}] Frame encoding failed")
#                 # print("Frame encoding failed")
#                 continue

#             frame = buffer.tobytes()

#             # Kirim frame sebagai bagian dari MJPEG stream
#             yield (b'--frame\r\n'
#                 b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
            
#             time.sleep(0.025)
#         except Exception as e:
#             logging.error(f"[{datetime.now()}] MJPEG streaming error: {e}")
#             # print("MJPEG streaming error:", str(e))
#             time.sleep(0.1)

# @app.route('/set_line', methods=["POST"])
# def set_line():
#     global modify
#     data = request.json
#     sql = data.get("sql")
#     # print(sql)
#     # insert into 
#     mydb = open_connection()
#     mycursor = mydb.cursor(dictionary=True)
#     sql = data.get("sql")
#     mycursor.execute(sql)
#     mydb.commit()
#     mycursor.close()
#     mydb.close()

#     modify = 1

#     return jsonify(msg="success"), 200

# # --------------------------------------------------------------------END OF API--------------------------------------------------------------------------------

# def open_connection():
#     try:
#         mydb = mysql.connector.connect(host="localhost",user="program",password="program",database="counting_app")
#         return mydb
#     except Exception as e:
#         logging.error(f"[{datetime.now()}] Database error : {e}")
#         # print(e)

# def load_location():
#     try:
#         today = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
#         mydb = open_connection()
#         mycursor = mydb.cursor(dictionary=True)
#         sql = """SELECT * FROM location ORDER BY location_id ASC LIMIT 1"""
#         # print(sql)
#         mycursor.execute(sql)
#         res = mycursor.fetchone()
#         mycursor.close()
#         mydb.close()
#         # print(ast.literal_eval(res['line1']))
#         return res
#     except Exception as e:
#         logging.error(f"[{datetime.now()}] Load location error : {e}")
#         # print("load_location " + str(e))

# def get_current_livecount():
#     global legend_box
#     try:
#         today = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
#         mydb = open_connection()
#         mycursor = mydb.cursor(dictionary=True)
#         sql = """SELECT a.*, b.line1_label, b.line2_label, b.line3_label, b.line4_label FROM live_count a, location b WHERE a.location_id = b.location_id"""
#         # print(sql)
#         mycursor.execute(sql)
#         result = mycursor.fetchall()
#         mycursor.close()
#         mydb.close()

#         for res in result:
#             line_id = int(res["line_id"])
#             if line_id == 1 : label = res["line1_label"]
#             if line_id == 2 : label = res["line2_label"]
#             if line_id == 3 : label = res["line3_label"]
#             if line_id == 4 : label = res["line4_label"]
#             # legend_box[label] = {"car" : res["car"], "motorbike" : res["motorcycle"], "bus" : res["bus"], "truck" : res["truck"]}
#             legend_box[label] = {"car" : res["car"], "bus" : res["bus"], "truck" : res["truck"]}
#         # print(ast.literal_eval(res['line1']))
#         return legend_box
#     except Exception as e:
#         logging.error(f"[{datetime.now()}] get_current_livecount : {e}")
#         # print("get_current_livecount " + str(e))

# def load_lines(res):
#     global lines, crossing_counts, line_id_counter, line_label
    
#     today = datetime.now().strftime("%Y-%m-%d")
#     try:
#         if res['line1'] is not None and len(str(res['line1'])) > 1:
#             lines.append(ast.literal_eval(res['line1']))
#             line_label[int(ast.literal_eval(res['line1'])[-1])] = "Line 1"
#             if res['line1_label'] is not None:
#                 line_label[int(ast.literal_eval(res['line1'])[-1])] = str(res['line1_label'])

#         if res['line2'] is not None and len(str(res['line2'])) > 1:
#             lines.append(ast.literal_eval(res['line2']))
#             line_label[int(ast.literal_eval(res['line2'])[-1])] = "Line 2"
#             if res['line2_label'] is not None:
#                 line_label[int(ast.literal_eval(res['line2'])[-1])] = str(res['line2_label'])

#         if res['line3'] is not None and len(str(res['line3'])) > 1:
#             lines.append(ast.literal_eval(res['line3']))
#             line_label[int(ast.literal_eval(res['line3'])[-1])] = "Line 3"
#             if res['line3_label'] is not None:
#                 line_label[int(ast.literal_eval(res['line3'])[-1])] = str(res['line3_label'])

#         if res['line4'] is not None and len(str(res['line4'])) > 1:
#             lines.append(ast.literal_eval(res['line4']))
#             line_label[int(ast.literal_eval(res['line4'])[-1])] = "Line 4"
#             if res['line4_label'] is not None:
#                 line_label[int(ast.literal_eval(res['line4'])[-1])] = str(res['line4_label'])

#         if len(lines) > 0:
#             line_id_counter = max(line[-1] for line in lines) + 1
#             for _, _, _, _, line_id in lines:
#                 data_current = data_line_current(line_id)
#                 # print(data_current)
#                 if data_current is not None:
#                     if str(today) != str(data_current['tgl']):
#                         crossing_counts[line_id] = {cls: 0 for cls in VEHICLE_CLASSES}
#                     else:
#                         crossing_counts[line_id] = {'car': int(data_current['car']), 'bus': int(data_current['bus']), 'truck': int(data_current['truck']), 'motorcycle': int(data_current['motorcycle'])}
#                 else:
#                     crossing_counts[line_id] = {cls: 0 for cls in VEHICLE_CLASSES}
#         # print(crossing_counts)
#         return True
#     except Exception as e:
#         logging.error(f"[{datetime.now()}] load_lines : {e}")
#         # print("load_lines " + str(e))

# def data_line_current(line_id):
#     try:
#         mydb = open_connection()
#         mycursor = mydb.cursor(dictionary=True)
#         sql = """SELECT *, DATE(`timestamp`) as tgl
#         FROM live_count WHERE line_id = """ + str(line_id)
#         # print(sql)
#         mycursor.execute(sql)
#         res = mycursor.fetchone()
#         mycursor.close()
#         mydb.close()

#         return res
#     except Exception as e:
#         logging.error(f"[{datetime.now()}] data_line_current : {e}")
#         print("data_line_current " + str(e))

# def resetDataHarian():
#     try:
#         mydb = open_connection()
#         mycursor = mydb.cursor()
#         sql = "TRUNCATE TABLE live_count"
#         # print(sql)
#         mycursor.execute(sql)
#         mydb.commit()
#         mycursor.close()
#         mydb.close()

#         return True
#     except Exception as e:
#         logging.error(f"[{datetime.now()}] resetHarian : {e}")
#         print("resetDataHarian " + str(e))
#         return False

# def writeToDB(data):
#     try:
#         today = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
#         data = data + (today, )
#         mydb = open_connection()
#         mycursor = mydb.cursor()
#         sql = """INSERT INTO live_count (location_id,line_id,car,bus,truck,motorcycle,`timestamp`, reset) 
#                 VALUES ("""+str(data[0])+""", """+str(data[1])+""", """+str(data[2])+""", """+str(data[3])+""", """+str(data[4])+""", """+str(data[5])+""", '"""+str(data[6])+"""', 0) 
#                 ON DUPLICATE KEY UPDATE 
#                 car=car+"""+str(data[2])+""",
#                 bus=bus+"""+str(data[3])+""",
#                 truck=truck+"""+str(data[4])+""",
#                 motorcycle=motorcycle+"""+str(data[5])+""",
#                 `timestamp`= '"""+str(data[6])+"""',
#                 reset = 0
#                 """
#         # print(sql)
#         mycursor.execute(sql)
#         mydb.commit()
#         mycursor.close()

#         return True
#     except Exception as e:
#         logging.error(f"[{datetime.now()}] writeDB : {e}")
#         print("writeToDB " + str(e))

# def draw_lines(frame, lines):
#     global arrows
#     for line in lines:
#         x1, y1, x2, y2, line_id = line

#         # Gambar garis utama
#         cv2.line(frame, (x1, y1), (x2, y2), (0, 255, 255), 1)

#         # Label
#         label = f"{line_label[int(line_id)]}"
#         cv2.putText(frame, label, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (0, 0, 0), 2,cv2.LINE_AA)
#         cv2.putText(frame, label, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (255, 255, 255), 1,cv2.LINE_AA)

#         current_time = time.time()
#         new_arrows = []
#         for arrow in arrows:
#             if current_time - arrow['timestamp'] <= 1.0:
#                 cv2.arrowedLine(
#                     frame, arrow['start'], arrow['end'], color=(255, 0, 0),
#                     thickness=1, tipLength=0.2
#                 )
#                 if int(line_id) == int(arrow['line_id']):
#                     cv2.line(frame, (x1, y1), (x2, y2), (0, 0, 255), 1)
#                 new_arrows.append(arrow)  # keep if still within 1 sec

#         arrows = new_arrows  # only keep active arrows

# def get_extended_arrow_points(prev_centroid, cur_centroid, extension=10):
#     x1, y1 = float(prev_centroid[0]), float(prev_centroid[1])
#     x2, y2 = float(cur_centroid[0]), float(cur_centroid[1])

#     dx = x2 - x1
#     dy = y2 - y1
#     length = (dx**2 + dy**2)**0.5

#     if length == 0:
#         return prev_centroid, cur_centroid  # Tidak ada pergerakan

#     # Normalisasi
#     dx /= length
#     dy /= length

#     # Perpanjang titik
#     extended_start = (int(x1 - dx * extension), int(y1 - dy * extension))
#     extended_end   = (int(x2 + dx * extension), int(y2 + dy * extension))

#     return extended_start, extended_end

# def is_crossing_line(prev, curr, line):
#     # print(prev, curr, line)
#     global arrows
#     line_x1, line_y1, line_x2, line_y2, line_id = line
#     prev_x = prev[0]
#     prev_y = prev[1]
#     x = curr[0]
#     y = curr[1]

#     def side_of_line(px, py):
#         """Menghitung apakah titik berada di atas (+) atau di bawah (-) garis."""
#         return (line_x2 - line_x1) * (py - line_y1) - (line_y2 - line_y1) * (px - line_x1)

#     def is_within_line_segment(px, py):
#         """Pastikan titik berada dalam rentang garis (bukan di luar ujung)."""
#         min_x, max_x = min(line_x1, line_x2), max(line_x1, line_x2)
#         min_y, max_y = min(line_y1, line_y2), max(line_y1, line_y2)
#         return min_x <= px <= max_x and min_y <= py <= max_y

#     prev_side = side_of_line(prev_x, prev_y)
#     curr_side = side_of_line(x, y)

#     # Objek dianggap melintasi garis jika:
#     # - Posisi berubah sisi (+ → - atau - → +)
#     # - Titik sebelum dan sesudah ada di dalam rentang garis
#     crossed = (prev_side * curr_side < 0) and (is_within_line_segment(prev_x, prev_y) or is_within_line_segment(x, y))
    
#     if not crossed:
#         return {"crossed": False}
    
#     # Tentukan arah gerakan (dx, dy)
#     dx = x - prev_x
#     dy = y - prev_y

#     # Deteksi apakah garis lebih horizontal, vertikal, atau diagonal
#     if abs(line_x2 - line_x1) > abs(line_y2 - line_y1):  # lebih horizontal
#         direction_move = "down" if dy > 0 else "up"
#     elif abs(line_y2 - line_y1) > abs(line_x2 - line_x1):  # lebih vertikal
#         direction_move = "right" if dx > 0 else "left"
#     else:
#         direction_move = "diagonal"

#     # Sisi berdasarkan hasil side_of_line
#     side_from = "side A" if prev_side < 0 else "side B"
#     side_to = "side B" if curr_side > 0 else "side A"

#     prev_centroid = (int(prev_x), int(prev_y))
#     curr_centroid = (int(x), int(y))

#     start, end = get_extended_arrow_points(prev_centroid, curr_centroid)

#     arrows.append({
#         'line_id' : line_id,
#         'start': start,
#         'end': end,
#         'timestamp': time.time()
#     })

#     return {
#         "crossed": True,
#         "from": side_from,
#         "to": side_to,
#         "direction": direction_move
#     }
    
#     # return (prev_side * curr_side < 0) and (is_within_line_segment(prev_x, prev_y) or is_within_line_segment(x, y))

# def draw_horizontal_legend_boxes(frame, vehicle_counts_per_line):
#     frame_height, frame_width = frame.shape[:2]

#     font = cv2.FONT_HERSHEY_SIMPLEX
#     font_scale = 0.3
#     thickness = 1
#     padding = 5
#     line_spacing = int(40 * font_scale)

#     # Tentukan ukuran box per line
#     num_lines = len(vehicle_counts_per_line)
#     box_width = 100  # lebar tiap kolom box
#     box_height = (len(next(iter(vehicle_counts_per_line.values()))) + 1) * line_spacing + 2 * padding

#     total_width = num_lines * (box_width + 10)
#     start_x = frame_width - total_width - 10
#     start_y = 10

#     # Iterasi setiap line
#     for idx, (line_name, counts) in enumerate(vehicle_counts_per_line.items()):
#         box_x = start_x + idx * (box_width + 10)
#         box_y = start_y

#         # Draw box
#         cv2.rectangle(frame, (box_x, box_y), (box_x + box_width, box_y + box_height), (0, 0, 0), -1)
#         cv2.rectangle(frame, (box_x, box_y), (box_x + box_width, box_y + box_height), (255, 255, 255), 1)

#         # Draw text: Line title
#         y_offset = box_y + padding + line_spacing
#         cv2.putText(frame, line_name, (box_x + padding, y_offset), font, font_scale, (255, 255, 255), thickness, cv2.LINE_AA)

#         # Draw each count
#         for i, (label, count) in enumerate(counts.items()):
#             y_offset += line_spacing
#             text = f"{label:<10}: {count}"
#             cv2.putText(frame, text, (box_x + padding, y_offset), font, font_scale, (255, 255, 255), thickness, cv2.LINE_AA)

#     return frame

# def draw_vehicle_table(frame, vehicle_data):
#     font = cv2.FONT_HERSHEY_SIMPLEX
#     font_scale = 0.3
#     font_thickness = 1
#     row_height = 14
#     margin = 3
#     row_spacing = 4
#     col_padding = 3
#     header_color = (240, 240, 240)
#     text_color = (255, 255, 255)
#     number_color = (100, 255, 240)
#     line_color = (80, 80, 80)

#     headers = ["Lines", "Cars", "Buses", "Trucks"]
#     rows = [headers]
#     for line, count in vehicle_data.items():
#         row = [
#             line,
#             str(count.get('car', 0)),
#             str(count.get('bus', 0)),
#             str(count.get('truck', 0))
#         ]
#         rows.append(row)

#     # Hitung lebar kolom
#     col_widths = []
#     for i in range(len(headers)):
#         max_text = max(len(row[i]) for row in rows)
#         text_size = cv2.getTextSize("W" * max_text, font, font_scale, font_thickness)[0][0]
#         col_widths.append(text_size + col_padding)

#     table_width = sum(col_widths) + margin * 2
#     table_height = len(rows) * (row_height + row_spacing) + margin * 2 - row_spacing

#     # Posisi kanan atas
#     x0 = frame.shape[1] - table_width - 10
#     y0 = 10

#     # Background semi-transparan
#     overlay = frame.copy()
#     cv2.rectangle(overlay, (x0, y0), (x0 + table_width, y0 + table_height), (0, 0, 0), -1)
#     cv2.addWeighted(overlay, 0.5, frame, 0.5, 0, frame)

#     # Gambar baris
#     y = y0 + margin + row_height
#     for i, row in enumerate(rows):
#         x = x0 + margin
#         for j, cell in enumerate(row):
#             # Warna
#             color = header_color if i == 0 else number_color if cell.isdigit() else text_color
#             # Jika angka, ratakan kanan
#             if cell.isdigit():
#                 text_size = cv2.getTextSize(cell, font, font_scale, font_thickness)[0]
#                 text_x = x + col_widths[j] - text_size[0] - col_padding // 2
#             else:
#                 text_x = x
#             cv2.putText(frame, cell, (text_x, y), font, font_scale, color, font_thickness, cv2.LINE_AA)
#             x += col_widths[j]
#         y += row_height + row_spacing

#         if i == 0:
#             cv2.line(frame, (x0 + margin, y - row_spacing // 2),
#                      (x0 + table_width - margin, y - row_spacing // 2), line_color, 1)

#     return frame


# def process_frame(frame, lines):
#     global prev_bboxes, crossed_ids, legend_box

#     results = model.track(source=frame, device=0, persist=True, tracker="botsort.yaml", verbose=False)
#     #results = model.track(source=frame, persist=True, tracker=tracker_config, conf=0.4, verbose=False)
    
#     if not results or not results[0].boxes:
#         return frame

#     boxes = results[0].boxes

#     if boxes.id is None or len(boxes.id) == 0:
#         return frame  # Tidak ada objek yang terdeteksi

            
#     active_ids = set()  # Untuk menyimpan track_id yang masih aktif

#     for box, track_id in zip(boxes.data, boxes.id):
#         # print(box[:7].cpu().numpy())
#         x1, y1, x2, y2, _ ,conf, cls = box[:7].cpu().numpy()
#         class_id = int(cls)
#         confidence = float(conf) 

#         if class_id not in VEHICLE_CLASS_IDS:
#             # skip apabila bukan car, bus, truck, motorcycle
#             continue
        
#         #Jika waktu < 6 dan > 18
#         # car
#         if class_id == 2 and confidence < 0.65 : 
#              continue
#         #bus
#         if class_id == 4 and confidence < 0.8 : 
#              continue
#         #truk
#         if class_id == 3 and confidence < 0.65 : 
#              continue
             
#         track_id = int(track_id) if track_id is not None else -1
#         class_name = model.names[class_id]
#         active_ids.add(track_id)

#         center = ((x1 + x2) / 2, (y1 + y2) / 2)
#         prev_center = prev_bboxes.get(track_id, center)
#         prev_bboxes[track_id] = center

#         if track_id not in crossed_ids:
#             for line in lines:
#                 iscrossing = is_crossing_line(prev_center, center, line)
                
#                 if iscrossing["crossed"]:
#                     # print(iscrossing)
#                     line_id = line[4]
#                     if track_id in crossed_ids:
#                         continue 
#                     crossed_ids.add(track_id)
#                     has_crossed = True

#                     # INSERT TO DB
#                     # print(class_id)
#                     data = ()
#                     if class_id == 2:
#                         data = (1, line_id, 1, 0, 0, 0)
#                     # elif class_id == 1:
#                     #     data = (1, line_id, 0, 0, 0, 1)
#                     elif class_id == 4:
#                         data = (1, line_id, 0, 1, 0, 0)
#                     elif class_id == 3:
#                         data = (1, line_id, 0, 0, 1, 0)
#                     else:
#                         data = (1, line_id, 0, 0, 0, 0)

#                     # if class_id == 2:
#                     #     data = (1, line_id, 1, 0, 0, 0)
#                     # elif class_id == 3:
#                     #     data = (1, line_id, 0, 0, 0, 1)
#                     # elif class_id == 5:
#                     #     data = (1, line_id, 0, 1, 0, 0)
#                     # elif class_id == 7:
#                     #     data = (1, line_id, 0, 0, 1, 0)
#                     # else:
#                     #     data = (1, line_id, 0, 0, 0, 0)

#                     writeToDB(data)
#                     break

#         if track_id in crossed_ids:
#             color = COLOR_MAPPING[class_name]
#             cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), color, 2)
#             label = f"ID {track_id} {class_name}"
#             cv2.putText(frame, label, (int(x1), int(y1)-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
#         else:
#             # print(color)
#             # Gambar bounding box dan label
#             cv2.circle(frame, (int(center[0]), int(center[1])), 4, (170, 170, 170), 1)
#             cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (170, 170, 170), 1)
#             label = f"ID {track_id}"
#             cv2.putText(frame, label, (int(x1), int(y1)-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (170, 170, 170), 2)
            

#     # Bersihkan prev_bboxes agar hanya menyimpan ID yang masih aktif
#     active_ids = set(int(box_id) for box_id in boxes.id.cpu().numpy())
#     prev_bboxes = {k: v for k, v in prev_bboxes.items() if k in active_ids}

#     return frame

# def detect_and_count(source):
#     global lines, modify, output_frame, todayDate_before, process, legend_box, origin_frame, start_time

#     def open_container():
#         return av.open(
#             source,
#             options={
#                 "rtsp_transport": "tcp",
#                 "buffer_size": "1000000",
#                 "max_delay": "5000000",
#                 "stimeout": "5000000"
#             }
#         )

#     retry_count = 0
#     max_retries = 5
#     delay_between_reconnect = 3  # detik
#     last_frame_time = datetime.now()

#     while True:
#         try:
#             container = open_container()
#             logging.info(f"[{datetime.now()}] Connected to RTSP stream.")
#             print("[INFO] Terhubung ke RTSP stream")
#             for package in container.demux():
#                 for data_frame in package.decode():
#                     if data_frame.key_frame:
#                         continue

#                     if data_frame.pts is None:
#                         continue

#                     # Reset waktu terakhir frame diterima
#                     last_frame_time = datetime.now()

#                     timestamp_seconds = float(data_frame.pts * data_frame.time_base)
#                     absolute_time = start_time + timedelta(seconds=timestamp_seconds)

#                     frame = data_frame.to_ndarray(format="bgr24")
#                     frame = cv2.resize(frame, (640, 480))
#                     origin_frame = frame.copy()

#                     processed_frame = process_frame(frame, lines)
#                     get_current_livecount()
#                     draw_vehicle_table(processed_frame, legend_box)
#                     draw_lines(processed_frame, lines)
#                     output_frame = processed_frame.copy()

#                     process.stdin.write(output_frame.tobytes())

#                     if cv2.waitKey(1) & 0xFF == ord("q"):
#                         logging.info(f"[{datetime.now()}] Terminate by user.")
#                         print("[INFO] Dihentikan oleh pengguna.")
#                         return

#                     todayDate = datetime.now().strftime("%Y-%m-%d")
#                     if str(todayDate) != str(todayDate_before):
#                         resetDataHarian()
#                     todayDate_before = todayDate

#                 if modify == 1:
#                     sys.exit(1)
#                     # loc = load_location()
#                     # resLine = load_lines(loc)
#                     # modify = 0
#                     # container.close()
#                     # logging.info(f"[{datetime.now()}] Reset line.")
#                     # raise Exception("Reset Line.")

#                 # # ⏱️ Watchdog check: timeout jika tidak ada frame > 5 detik
#                 # if datetime.now() - last_frame_time > timedelta(seconds=5):
#                 #     logging.warning(f"[{datetime.now()}] No frame while 5 seconds")
#                 #     raise TimeoutError("Tidak ada frame selama 5 detik")
#                 # break
#             # Jika keluar dari loop karena alasan tak terduga
#             raise Exception("Keluar dari loop demux/decode")

#         except Exception as e:
#             logging.warning(f"[{datetime.now()}] An error occurred while reading the stream : {e}")
#             print(f"[WARNING] Terjadi error saat membaca stream: {e}")
#             retry_count += 1
#             if retry_count > max_retries:
#                 logging.error(f"[{datetime.now()}] Failed to reconnect after several attempts. [Send notify...]")
#                 print("[ERROR] Gagal reconnect setelah beberapa kali percobaan. Keluar.")
#                 retry_count = 0
#                 sys.exit(1)
#                 # # hit notify gagal connect ke cctv
#                 # continue
#             logging.info(f"[{datetime.now()}] Try to reconnect in {delay_between_reconnect} seconds...")
#             print(f"[INFO] Mencoba reconnect dalam {delay_between_reconnect} detik (percobaan ke-{retry_count})...")
#             time.sleep(delay_between_reconnect)


# if __name__ == "__main__":
#     logging.info(f"[{datetime.now()}] Program start...")
#     print("Program start...")
#     # time.sleep(10)

#     flask_thread = threading.Thread(target=run_flask)
#     flask_thread.daemon = True
#     flask_thread.start()

#     # Load basic info
#     loc = load_location()

#     # Load garis dari file jika ada
#     resLine = load_lines(loc)

#     output_dir = BASE_PATH + "Events"
#     os.makedirs(output_dir, exist_ok=True)

#     for f in glob.glob(f"{output_dir}/segment_hls_*.ts"):
#         os.remove(f)

#     # Hapus file m3u8 lama
#     m3u8_file = f"{output_dir}/hls.m3u8"
#     if os.path.exists(m3u8_file):
#         os.remove(m3u8_file)

#      # Ambil waktu awal dalam format yang diinginkan
#     start_time = datetime.now()
#     start_time_str = start_time.strftime("%Y-%m-%d %H:%M:%S")
    
#     # Simpan metadata ke file JSON
#     info = {
#         "location_id": 1,
#         "start_time": start_time_str,
#         "python_pid": os.getpid()
#     }

#     with open(os.path.join(output_dir, "start_info.json"), "w") as f:
#         json.dump(info, f, indent=4)

#     # # Baca waktu awal dari file JSON
#     # with open(os.path.join(output_dir, "start_info.json"), "r") as f:
#     #     metadata = json.load(f)

#     # start_time_str = metadata["start_time"]
#     # start_time = datetime.strptime(start_time_str, "%Y-%m-%d %H:%M:%S")

#     # source = output_dir + "/base_" + str(PORT) + ".m3u8"

#     source = loc["rtsp_address"]

#     ffmpeg_cmd = [
#         'ffmpeg', '-y',
#         '-f', 'rawvideo',
#         '-vcodec', 'rawvideo',
#         '-pix_fmt', 'bgr24',
#         '-s', '640x480',
#         '-r', '25',
#         '-i', '-',
#         '-vf', 'format=yuv420p',
#         '-c:v', 'libx264',
#         '-preset', 'ultrafast',
#         '-f', 'hls',
#         '-hls_time', '4',
#         '-hls_list_size', '10',
#         '-hls_flags', 'delete_segments+append_list',
#         '-hls_allow_cache', '0',
#         '-hls_segment_filename', f'{output_dir}/segment_hls_%03d.ts',
#         f'{output_dir}/hls.m3u8'
#     ]
#     process = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)
    
#     currdata = get_current_livecount()

#     detect_and_count(source)
