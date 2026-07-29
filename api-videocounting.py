from flask import Flask, request, jsonify
import os, sys, time, ast
from datetime import datetime, timedelta
import mysql.connector
import json
import re
from ultralytics import YOLO
import requests
import shutil
import cv2
import math
import numpy as np
import importlib
import logging
from flask_cors import CORS
from werkzeug.utils import secure_filename
import threading


app = Flask(__name__)
CORS(app)

BASE_PATH = "/home/miy-ai/video_counting/"

model = YOLO("/home/miy-ai/counting_app/yolov8l.pt")
logging.basicConfig(filename=BASE_PATH + "logs/count.log", level=logging.INFO)

UPLOAD_FOLDER = BASE_PATH + "uploads"
MODEL_FOLDER = BASE_PATH + "models"
ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv'}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

VEHICLE_CLASS_IDS = [2, 4, 3, 1]
# VEHICLE_CLASS_IDS = [2, 5, 7, 3]


def open_connection():
    try:
        mydb = mysql.connector.connect(host="172.16.255.15",user="pcs",password="123456",database="video_counting")
        return mydb
    except Exception as e:
        logging.error(f"[{datetime.now()}] open_connection : " + str(e))

def load_location_by_id(id):
    try:
        mydb = open_connection()
        mycursor = mydb.cursor(dictionary=True)
        sql = "SELECT * FROM location WHERE location_id = %s"
        mycursor.execute(sql, (id,))
        res = mycursor.fetchone()
        mycursor.close()
        mydb.close()
        return res
    except Exception as e:
        logging.error(f"[{datetime.now()}] load_location_by_id : " + str(e))
        return None

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def load_lines_to_list(res, target_lines):
    """Load garis dari database ke list target (bukan global)."""
    if res['line1'] is not None and len(str(res['line1'])) > 1:
        target_lines.append(ast.literal_eval(res['line1']))
    if res['line2'] is not None and len(str(res['line2'])) > 1:
        target_lines.append(ast.literal_eval(res['line2']))
    if res['line3'] is not None and len(str(res['line3'])) > 1:
        target_lines.append(ast.literal_eval(res['line3']))
    if res['line4'] is not None and len(str(res['line4'])) > 1:
        target_lines.append(ast.literal_eval(res['line4']))

def is_crossing_line(prev, curr, line):
    line_x1, line_y1, line_x2, line_y2, line_id = line
    prev_x = prev[0]
    prev_y = prev[1]
    x = curr[0]
    y = curr[1]

    def side_of_line(px, py):
        """Menghitung apakah titik berada di atas (+) atau di bawah (-) garis."""
        return (line_x2 - line_x1) * (py - line_y1) - (line_y2 - line_y1) * (px - line_x1)

    def is_within_line_segment(px, py):
        """Pastikan titik berada dalam rentang garis (bukan di luar ujung)."""
        min_x, max_x = min(line_x1, line_x2), max(line_x1, line_x2)
        min_y, max_y = min(line_y1, line_y2), max(line_y1, line_y2)
        return min_x <= px <= max_x and min_y <= py <= max_y

    prev_side = side_of_line(prev_x, prev_y)
    curr_side = side_of_line(x, y)

    # Objek dianggap melintasi garis jika:
    # - Posisi berubah sisi (+ → - atau - → +)
    # - Titik sebelum dan sesudah ada di dalam rentang garis
    crossed = (prev_side * curr_side < 0) and (is_within_line_segment(prev_x, prev_y) or is_within_line_segment(x, y))
    
    if not crossed:
        return {"crossed": False}
    
    # Tentukan arah gerakan (dx, dy)
    dx = x - prev_x
    dy = y - prev_y

    # Deteksi apakah garis lebih horizontal, vertikal, atau diagonal
    if abs(line_x2 - line_x1) > abs(line_y2 - line_y1):  # lebih horizontal
        direction_move = "down" if dy > 0 else "up"
    elif abs(line_y2 - line_y1) > abs(line_x2 - line_x1):  # lebih vertikal
        direction_move = "right" if dx > 0 else "left"
    else:
        direction_move = "diagonal"

    # Sisi berdasarkan hasil side_of_line
    side_from = "side A" if prev_side < 0 else "side B"
    side_to = "side B" if curr_side > 0 else "side A"

    return {
        "crossed": True,
        "from": side_from,
        "to": side_to,
        "direction": direction_move
    }

def process_frame(frame, result_dict, crossed_ids, prev_bboxes, lines):

    results = model.track(source=frame, device=0, persist=True, tracker="botsort.yaml", verbose=False)

    if not results or not results[0].boxes:
        return

    boxes = results[0].boxes

    if boxes.id is None or len(boxes.id) == 0:
        return

    active_ids = set()

    for box, track_id in zip(boxes.data, boxes.id):
        x1, y1, x2, y2, _, conf, cls = box[:7].cpu().numpy()
        class_id = int(cls)
        confidence = float(conf)

        if class_id not in VEHICLE_CLASS_IDS:
            continue
        
        if class_id == 2 and confidence < 0.65:
            continue
        if class_id == 4 and confidence < 0.8:
            continue
        if class_id == 3 and confidence < 0.65:
            continue

        track_id = int(track_id) if track_id is not None else -1
        class_name = model.names[class_id]
        active_ids.add(track_id)

        center = ((x1 + x2) / 2, (y1 + y2) / 2)
        prev_center = prev_bboxes.get(track_id, center)
        prev_bboxes[track_id] = center

        if track_id not in crossed_ids:
            for line in lines:
                iscrossing = is_crossing_line(prev_center, center, line)

                if iscrossing["crossed"]:
                    line_id = line[4]

                    crossed_ids.add(track_id)

                    # Hitung jumlah berdasarkan line_id dan class_id
                    if line_id not in result_dict:
                        result_dict[line_id] = {
                            "car": 0,
                            "bus": 0,
                            "truck": 0,
                            "motorcycle": 0,
                        }

                    if class_id == 2:
                        result_dict[line_id]["car"] += 1
                    elif class_id == 4:
                        result_dict[line_id]["bus"] += 1
                    elif class_id == 3:
                        result_dict[line_id]["truck"] += 1
                    elif class_id == 1:
                        result_dict[line_id]["motorcycle"] += 1

                    break  # Setelah satu line dilintasi, break

    # Bersihkan bbox yang tidak aktif (in-place modification)
    active_ids = set(int(box_id) for box_id in boxes.id.cpu().numpy())
    inactive_ids = set(prev_bboxes.keys()) - active_ids
    for track_id in inactive_ids:
        del prev_bboxes[track_id]

def process_video():
    try:
        video_path = UPLOAD_FOLDER + "/video.mp4"
        json_path = UPLOAD_FOLDER + "/form_data.json"

        data = {}
        if os.path.exists(json_path):
            with open(json_path, 'r') as file:
                data = json.load(file)

        if len(data) > 0 and 'job_id' in data:
            job_id = data['job_id']
            status_path = BASE_PATH + f"job_status_{job_id}.json"

            loc = load_location_by_id(data["location_id"])
            cap = cv2.VideoCapture(video_path)

            if not cap.isOpened():
                with open(status_path, "w") as f:
                    json.dump({"status": "error", "message": "gagal membuka video."}, f)
                return

            # State lokal per-job (bukan global)
            local_crossed_ids = set()
            local_prev_bboxes = {}
            local_lines = []

            # Load garis ke state lokal
            if loc:
                load_lines_to_list(loc, local_lines)

            result_dict = {}

            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                frame = cv2.resize(frame, (640, 480))
                process_frame(frame, result_dict, local_crossed_ids, local_prev_bboxes, local_lines)

            cap.release()

            # Tulis hasil ke status file
            with open(status_path, "w") as f:
                json.dump({
                    "status": "selesai",
                    "message": "Proses selesai.",
                    "result": result_dict,
                    "job_id": job_id
                }, f)

            print(f"Job {job_id} selesai. Hasil: {result_dict}")

        else:
            with open(BASE_PATH + "job_status.json", "w") as f:
                json.dump({"status": "error", "message": "file json kosong atau tidak ada job_id."}, f)

    except Exception as e:
        # Tulis error ke file status per-job jika ada job_id
        if 'job_id' in data:
            status_path = BASE_PATH + f"job_status_{data['job_id']}.json"
        else:
            status_path = BASE_PATH + "job_status.json"

        with open(status_path, "w") as f:
            json.dump({"status": "error", "message": str(e)}, f)
        
    

@app.route('/api/getLocation', methods=['GET'])
def load_location():
    try:
        mydb = open_connection()
        mycursor = mydb.cursor(dictionary=True)
        sql = """SELECT * FROM location WHERE active = 1"""
        # print(sql)
        mycursor.execute(sql)
        res = mycursor.fetchall()
        mycursor.close()
        mydb.close()
        return jsonify(res)
    except Exception as e:
        logging.error(f"[{datetime.now()}] load_location : " + str(e))
        return jsonify([]), 500
    
@app.route('/api/submit', methods=['POST'])
def submit_form():
    try:
        form_data = request.form
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        job_id = f"{timestamp}"

        location_id = form_data.get('location')
        start_time = form_data.get('start_time')
        count_start = form_data.get('count_start')
        count_end = form_data.get('count_end')

        # Buat JSON
        data = {
            'job_id': job_id,
            'location_id': location_id,
            'start_time': start_time,
            'count_start': count_start,
            'count_end': count_end,
            'video_filename': UPLOAD_FOLDER + "/video.mp4",
            'submitted_at': datetime.now().isoformat()
        }

        with open(UPLOAD_FOLDER + "/form_data.json" , 'w') as f:
            json.dump(data, f, indent=4)

        # Jalankan proses di background
        threading.Thread(target=process_video).start()

        return jsonify({'message': 'Success', 'job_id': job_id}), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500
    
@app.route('/api/upload_video', methods=['POST'])
def upload_video():
    try:
        video = request.files['video']
        saved_name = "video.mp4"
        save_path = UPLOAD_FOLDER + "/" +  saved_name
        video.save(save_path)
        return jsonify({"status": "success", "filename": saved_name})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500
    
@app.route("/api/status/<job_id>", methods=["GET"])
def get_status(job_id):
    status_path = BASE_PATH + f"job_status_{job_id}.json"
    if not os.path.exists(status_path):
        return jsonify({"error": "Job ID not found", "job_id": job_id}), 404

    with open(status_path) as f:
        data = json.load(f)
    return jsonify(data)
    
if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5093, debug=False, threaded=True)