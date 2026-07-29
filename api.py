import mysql.connector
import sys, datetime, ast, os, signal
import json
from flask import Flask, Response, request, jsonify, send_from_directory, make_response
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from datetime import timedelta
import bcrypt, hashlib
import socket
import requests
import subprocess
import threading
import time
import ssl
from flask_cors import CORS
#import cv2

app = Flask(__name__, static_url_path='/home/miy-ai/counting_app/Events')
CORS(app)
model_type = 1

# Secret key untuk JWT
app.config["JWT_SECRET_KEY"] = "m0dule01"
# app.config["JWT_ALGORITHM"] = "HS512"  # Atau "HS512" HS384
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=1)  # Expire dalam 1 jam

jwt = JWTManager(app)

BASE_PATH = "/home/module/counting_app/"
VENV_PYTHON = "venv/bin/python"  # Sesuaikan path virtual environment Anda

running_scripts = {}

running_blackbox = {}

def open_connection():
    try:
        mydb = mysql.connector.connect(host="172.16.255.15",user="pcs",password="123456",database="counting_app")
        return mydb
    except Exception as e:
        print(e)

def load_location(location_id):
    try:
        mydb = open_connection()
        mycursor = mydb.cursor(dictionary=True)
        sql = """SELECT * FROM location WHERE location_id = """ + str(location_id)
        # print(sql)
        mycursor.execute(sql)
        res = mycursor.fetchone()
        mycursor.close()
        mydb.close()
        # print(ast.literal_eval(res['line1']))
        return res
    except Exception as e:
        print("load_location " + str(e))

def get_server_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.connect(("8.8.8.8", 80))  # Koneksi ke Google DNS (tidak mengirim data)
    ip_address = s.getsockname()[0]
    s.close()
    return ip_address

def validate_hash(text, hash):
    # String yang ingin di-hash
    text = str(text).replace(" ", "").replace("\n", "").lower()
    text = text.replace("'", '"')
    hashed_text = hashlib.sha256(text.encode()).hexdigest()
    if hashed_text == hash:
        return True
    
    return False

def generateLocId():
    try:
        mydb = open_connection()
        mycursor = mydb.cursor(dictionary=True)
        sql = "SELECT IFNULL((SELECT MAX(location_id) FROM location), 0) AS latest_id"
        # print(sql)
        mycursor.execute(sql)
        res = mycursor.fetchone()
        mycursor.close()
        mydb.close()
       
        newid = int(res['latest_id']) + 1
        return newid
    except Exception as e:
        print('generateLocId ' + str(e))

def sendResetStatus(locid, lineid):
    try:
        today = datetime.datetime.now().strftime("%Y-%m-%d %H:%I:%S")
        mydb = open_connection()
        mycursor = mydb.cursor(dictionary=True)
        sql = """INSERT INTO live_count (location_id, line_id, car, bus, truck, motorcycle, `timestamp`, reset) 
                VALUES (
                    """+ str(locid) +""", 
                    """+ str(lineid) +""", 
                    0, 
                    0, 
                    0,
                    0,
                    '"""+ str(today) +"""',
                    1
                    ) ON DUPLICATE KEY UPDATE 
                    car = 0, bus = 0, truck = 0, motorcycle = 0, 
                    `timestamp` = '"""+ str(today) +"""', reset = 1
                    """
        mycursor.execute(sql)
        mydb.commit()
        mycursor.close()
        mydb.close()
    except Exception as e:
        print('generateLocId ' + str(e))

def command_restart(loc):
    try:
        output_dir = BASE_PATH + "Events/" + str(loc)
        # Baca waktu awal dari file JSON
        with open(os.path.join(output_dir, "start_info.json"), "r") as f:
            metadata = json.load(f)
            pid = metadata["python-pid"]
            os.kill(int(pid), signal.SIGKILL)
    except Exception as e:
        print('command_restart ' + str(e))

    # url = "http://172.16.255.12:5001/restart_app"

def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()  # Generate salt otomatis
    hashed = bcrypt.hashpw(password.encode(), salt)  # Hash password
    return hashed.decode()  # Simpan dalam format string

def monitor_scripts():
    global model_type

    while True:
        time.sleep(5)  # Cek setiap 5 detik
        
        for param, process in list(running_scripts.items()):
            match param:
            #  case "1":
            #     module_apps = "main_yolo11x.py"
             case "6":
                module_apps = "main_yolo11x.py"    
             case _:
                module_apps = "main.py"
            if process.poll() is not None:  # Jika proses mati
                print(f"{module_apps} {param} is stop, rerun program...")
                run_script(param)

def run_script(param):
    global model_type
    if param is not None:
        if param not in running_scripts or running_scripts[param].poll() is not None:
           match param:
            # case "1":
            #     module_apps = "main_yolo11x.py"
            case "6":
                module_apps = "main_yolo11x.py"  
            case _:
                module_apps = "main.py"
        
           process = subprocess.Popen([BASE_PATH + VENV_PYTHON, BASE_PATH + str(module_apps), str(param), str(model_type)])

           running_scripts[param] = process
           print(f"{module_apps} {param} is running.")
        return True
    else:
        return False
    
def stop_script(param):
    try:
        if param in running_scripts:
                        
           match param:
            # case "1":
            #     module_apps = "main_yolo11x.py"
            case "6":
                module_apps = "main_yolo11x.py"         
            case _:
                module_apps = "main.py"
        
           running_scripts[param].terminate()
           del running_scripts[param]
           print(f"{module_apps}  {param} is stop.")
           return True
        else:
            return False
    except Exception as e:
        print("stop_script " + str(e))
    
# ------------------------------------------------------------------- API -------------------------------------------------------------------------------- #

@app.route('/test_sign', methods=["POST"])
def test_sign():
    data = request.json
    text = str(data).replace(" ", "").replace("\n", "").lower()
    text = text.replace("'", '"')
    # Hash string menggunakan salt
    result = hashlib.sha256(text.encode()).hexdigest()
    return jsonify({"text": str(text), "sign" : str(result)}), 200

@app.route('/export_blackbox', methods=["POST"])
def export_blackbox():
    try:
        data = request.json
        timestmp = datetime.datetime.now().strftime("%Y%m%d%H%I%S")
        camera_name = data.get("camera_name")
        camera_name = str(camera_name).replace(" ", "_")
        output_file = data.get("output_file")
        output_file = str(output_file).replace(" ", "_")
        output_file = output_file + "_" + timestmp + '.mp4'
        
        # cmd = 'ffmpeg -f concat -safe 0 -i <(ls -1v '+BASE_PATH+'Video/'+camera_name+'_blackbox_*.mp4 | awk ' + "'" + '{print "file " $0}' + "'" + ') -c copy '+BASE_PATH+'Events/'+output_file+'.mp4'
        # os.system(cmd)
       
         # Buat daftar file yang akan digabung
        cmd = "ls -1v "+BASE_PATH+'Video/'+camera_name+"_blackbox_*.mp4 | awk '{print \"file \" $0}' > "+BASE_PATH+"Video/file_list.txt"
        subprocess.run(cmd, shell=True, check=True)

        # Jalankan FFmpeg untuk menggabungkan file
        ffmpeg_cmd = [
            "ffmpeg", "-f", "concat", "-safe", "0", "-i", BASE_PATH+"Video/file_list.txt",
            "-c", "copy", BASE_PATH+'Events/'+output_file
        ]
        subprocess.run(ffmpeg_cmd, check=True)

        return jsonify({"msg": "success", "output_file" : BASE_PATH+'Events/'+output_file+'.mp4'}), 200
    
    except subprocess.CalledProcessError as e:
        return jsonify({"msg": "Subproccess Error : "+str(e)}), 400
    except Exception as e:
        return jsonify({"msg": str(e)}), 400

# Route untuk login dan mendapatkan token JWT
@app.route("/login", methods=["POST"])
def login():
    try:
        print(get_server_ip())
        data = request.json
        username = data.get("username")
        password = data.get("password")

        mydb = open_connection()
        mycursor = mydb.cursor(dictionary=True)
        sql = "SELECT * FROM users WHERE email = '"+ str(username) +"'"
        # print(sql)
        mycursor.execute(sql)
        res = mycursor.fetchone()
        mycursor.close()
        mydb.close()
        
        if res is not None:
            # Cek apakah username dan password benar
            hashed_password = str(res["password"]).encode()
            
            # Konversi $2y$ menjadi $2b$ agar bisa dikenali oleh bcrypt Python
            # hashed_password = hashed_password.replace(b"$2y$", b"$2b$")

            # Verifikasi password
            if bcrypt.checkpw(password.encode(), hashed_password):
                now = datetime.datetime.now()
                exp_time = now + timedelta(hours=12)
                access_token = create_access_token(identity=username, additional_claims={})
                return jsonify(access_token=access_token, expire_time=str(exp_time.strftime("%Y-%m-%d %H:%I:%S")), msg="success"), 200

        return jsonify({"msg": "Login failed."}), 401
    except Exception as e:
        return jsonify({"msg": str(e)}), 500

# Route yang membutuhkan autentikasi JWT
@app.route("/list_location", methods=["POST"])
@jwt_required()
def list_location():
    current_user = get_jwt_identity()

    mydb = open_connection()
    mycursor = mydb.cursor(dictionary=True)
    sql = "SELECT * FROM location"
    # print(sql)
    mycursor.execute(sql)
    res = mycursor.fetchall()
    mycursor.close()
    mydb.close()
    
    return jsonify(data=res, msg="success"), 200

@app.route("/location_by_id", methods=["POST"])
@jwt_required()
def location_by_id():
    current_user = get_jwt_identity()
    sign = request.headers.get("Signature")
    # print(auth_header)
    if sign is None:
        return jsonify(signature=sign), 401

    data = request.json
    if validate_hash(data, sign):
        loc_id = data.get("location_id")
        mydb = open_connection()
        mycursor = mydb.cursor(dictionary=True)
        sql = "SELECT * FROM location WHERE location_id = " + str(loc_id)
        # print(sql)
        mycursor.execute(sql)
        res = mycursor.fetchone()
        mycursor.close()
        mydb.close()
        
        return jsonify(data=res, msg="success"), 200
    return jsonify(msg="signature not match."), 401

@app.route("/set_location", methods=["POST"])
@jwt_required()
def set_location():
    current_user = get_jwt_identity()
    sign = request.headers.get("Signature")
    # print(auth_header)
    if sign is None:
        return jsonify(signature=sign), 401

    data = request.json
    # print(data)
    if validate_hash(data, sign):
        loc_id = generateLocId()
        nama = data.get("name")
        ip_addr = data.get("ip_address")
        rtsp_addr = data.get("rtsp_address")
        lat = data.get("latitude")
        long = data.get("longitude")
        port = 5000 + loc_id
        # http_addr = "http://" + str(get_server_ip()) + ":" + str(port) + "/video_feed"124.158.171.226
        http_addr = "http://124.158.171.226:" + str(port) + "/video_feed"
        https_addr = "https://waskita-tollroad.app-intracs.co.id/" + str(port)

        # insert into 
        mydb = open_connection()
        mycursor = mydb.cursor(dictionary=True)
        sql = """INSERT INTO location (location_id, nama, ip_address, rtsp_address, http_address, https_address, latitude, longitude, active) 
                VALUES (
                    """+ str(loc_id) +""",
                    '"""+ str(nama) +"""', 
                    '"""+ str(ip_addr) +"""', 
                    '"""+ str(rtsp_addr) +"""', 
                    '"""+ str(http_addr) +"""',
                    '"""+ str(https_addr) +"""',
                    '"""+ str(lat) +"""',
                    '"""+ str(long) +"""', 
                    1
                    ) ON DUPLICATE KEY UPDATE 
                    nama = '"""+ str(nama) +"""',
                    ip_address = '"""+ str(ip_addr) +"""',
                    rtsp_address = '"""+ str(rtsp_addr) +"""',
                    latitude = '"""+ str(lat) +"""',
                    longitude = '"""+ str(long) +"""',
                    active = 1
                    """
        # print(sql)
        mycursor.execute(sql)
        mydb.commit()
        mycursor.close()
        mydb.close()

        if run_script(str(loc_id)) :
            return jsonify(msg="success"), 200
        else:
            return jsonify(msg="AI failed to run."), 500
    
    return jsonify(msg="signature not match."), 401

@app.route("/del_location", methods=["POST"])
@jwt_required()
def del_location():
    current_user = get_jwt_identity()
    sign = request.headers.get("Signature")
    # print(auth_header)
    if sign is None:
        return jsonify(signature=sign), 401

    data = request.json
    # print(data)
    if validate_hash(data, sign):
        loc_id = data.get("location_id")

        # insert into 
        mydb = open_connection()
        mycursor = mydb.cursor(dictionary=True)
        sql = "UPDATE location SET active = 0 WHERE location_id = " + str(loc_id)
        mycursor.execute(sql)
        mydb.commit()
        mycursor.close()
        mydb.close()

        if stop_script(str(loc_id)):
            return jsonify(msg="success"), 200
        else:
            return jsonify(msg="AI failed to stop"), 500
    
    return jsonify(msg="signature not match."), 401

@app.route("/set_line", methods=["POST"])
@jwt_required()
def set_line():
    try:
        print("set line.")
        current_user = get_jwt_identity()
        sign = request.headers.get("Signature")
        # print(auth_header)
        if sign is None:
            return jsonify(signature=sign), 401

        data = request.json
        # print(data)
        if validate_hash(data, sign):
            loc_id = data.get("location_id")
            line_id = int(data.get("line_id"))
            label = data.get("label")
            x1 = data.get("x1")
            y1 = data.get("y1")
            x2 = data.get("x2")
            y2 = data.get("y2")
            val = ""
            if int(x1) > 0 and int(y1) > 0 and int(x2) > 0 and int(y2) > 0 :
                val = """("""+ str(x1) +""","""+ str(y1) +""","""+ str(x2) +""","""+ str(y2) +""","""+ str(line_id) +""")"""

            if line_id > 0 and line_id < 5:
                # insert into 
                mydb = open_connection()
                mycursor = mydb.cursor(dictionary=True)
                sql = """UPDATE location SET
                            line"""+ str(line_id) +""" = '""" + val + """',
                            line"""+ str(line_id) +"""_label = '"""+ str(label) +"""'
                            WHERE location_id = """+ str(loc_id) + """
                """
                # print(sql)
                mycursor.execute(sql)
                mydb.commit()
                mycursor.close()
                mydb.close()
                
                sendResetStatus(loc_id, line_id)
                command_restart(loc_id)
            
                return jsonify(msg="success"), 200
            else:
                return jsonify(msg="range value for line id : 1 - 4."), 500
        print("end set line.")
        return jsonify(msg="signature not match."), 401
    except Exception as e:
        return jsonify(msg=str(e)), 500
    

@app.route("/get_data", methods=["POST"])
@jwt_required()
def get_data():
    try:
        current_user = get_jwt_identity()
        sign = request.headers.get("Signature")
        # print(auth_header)
        if sign is None:
            return jsonify(signature=sign), 401

        data = request.json
        # print(data)
        if validate_hash(data, sign):
            loc_id = data.get("location_id")        # 0 - Unlimited (0 = ALL)
            line_id = int(data.get("line_id"))      # 0 - 4 (0 = ALL)
            
            interval = data.get("interval")         # minute; hour; day; live
            sdate = data.get("start_date")
            edate = data.get("end_date")
            
            cond_locid = " AND location_id = " + str(loc_id)
            cond_lineid = " AND line_id = " + str(line_id)
            cond_date = " AND timestamp >= '" + str(sdate) + "' AND timestamp < '" + str(edate) + "'"
            if int(loc_id) == 0:
                cond_locid = ""
            if int(line_id) == 0:
                cond_lineid = ""

            if interval == "minute":
                t = "hist_count_minute"
            elif interval == "hour":
                t = "hist_count_hour"
            elif interval == "day":
                t = "hist_count_day"
            elif interval == "live":
                t = "live_count"
                cond_date = ""
            else:
                return jsonify(msg="option for interval: (minute/hour/day) ."), 500
            
            mydb = open_connection()
            mycursor = mydb.cursor(dictionary=True)
            sql = "SELECT location_id, line_id, car, bus, truck, motorcycle, DATE_FORMAT(timestamp, '%Y-%m-%d %H:%i:%s') as time FROM " + str(t)+" WHERE 1 = 1 " + str(cond_locid) + str(cond_lineid) + str(cond_date)
            # print(sql)
            mycursor.execute(sql)
            res = mycursor.fetchall()
            mycursor.close()
            mydb.close()
            
            return jsonify(msg="success", data=res), 200
        
        return jsonify(msg="signature not match."), 401
    except Exception as e:
        return jsonify(msg=str(e)), 500


@app.route("/register", methods=["POST"])
def register():
    try:
        sign = request.headers.get("Signature")
        # print(auth_header)
        if sign is None:
            return jsonify(signature=sign), 401

        data = request.json
        # print(data)
        if validate_hash(data, sign):
            name = data.get("name")
            email = data.get("email")
            password = data.get("password")
            xpass = hash_password(password)
            today = datetime.datetime.now().strftime("%Y-%m-%d %H:%I:%S")
            mydb = open_connection()
            mycursor = mydb.cursor(dictionary=True)
            sql = """INSERT INTO users (name, email, password, created_at)
                    VALUES
                    ('"""+ str(name) +"""', '"""+ str(email) +"""', '"""+ str(xpass) +"""', '"""+ str(today) +"""')
            """
            # print(sql)
            mycursor.execute(sql)
            mydb.commit()
            mycursor.close()
            mydb.close()
            
            return jsonify(msg="success"), 200
           
        
        return jsonify(msg="signature not match."), 401
    except Exception as e:
        return jsonify(msg=str(e)), 500
    
@app.route("/status", methods=["GET"])
@jwt_required()
def status():
    status_info = {
        param: "Running" if process.poll() is None else "Stopped"
        for param, process in running_scripts.items()
    }
    # return {"running_scripts": status_info}, 200
    return jsonify(status=status_info), 200


# Fungsi untuk View Stream m3u8

@app.route('/hls/<location>/<path:filename>')
def serve_hls(location, filename):
    response = make_response(send_from_directory(BASE_PATH + '/Events/'+str(location)+'/', filename))
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Methods'] = 'GET, OPTIONS'
    response.headers['Access-Control-Allow-Headers'] = 'Origin, Content-Type, Accept'
    response.headers['Cross-Origin-Resource-Policy'] = 'cross-origin'
    return response

@app.after_request
def after_request(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type,Authorization'
    response.headers['Access-Control-Allow-Methods'] = 'GET,PUT,POST,DELETE,OPTIONS'
    return response


@app.route("/send_wa", methods=["POST"])
def send_wa():
    try:
        data = request.json
        message = data.get("message")
        if not message:
            return jsonify({"msg": "message is required"}), 400

        payload = {
            "destination": "120363425391808287@g.us",
            "message": message,
            "isgroup": 1
        }
        headers = {
            'Content-Type': 'application/json'
        }
        url = "http://172.29.100.7:10901/send_wa"

        print(payload)

        # Mengabaikan verifikasi SSL karena endpoint menggunakan IP internal dan port non-standar
        response = requests.request("POST", url, headers=headers, json=payload)

        if response.status_code == 200:
            return jsonify({"msg": "success", "response": response.json()}), 200
        else:
            return jsonify({"msg": "failed", "status_code": response.status_code, "response": response.text}), response.status_code

    except requests.exceptions.RequestException as e:
        print(e)
        return jsonify({"msg": "Request error: " + str(e)}), 500
    except Exception as e:
        print(e)
        return jsonify({"msg": str(e)}), 500

# ------------------------------------------------------------------- END of API -------------------------------------------------------------------------------- #

if __name__ == "__main__":
    # print("testsssssssssssssssssss")
#    mydb = open_connection()
#    mycursor = mydb.cursor(dictionary=True)
#    sql = "SELECT * FROM location WHERE active = 1"
#    mycursor.execute(sql)
#    res = mycursor.fetchall()
#    mycursor.close()
#    mydb.close()
#    for id in res:            
#        run_script(str(id["location_id"]))
#        camName = str(id["nama"]).replace(" ", "_")
#        time.sleep(1)

#    monitor_thread = threading.Thread(target=monitor_scripts, daemon=True)
#    monitor_thread.start()

    # app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True, ssl_context=('/etc/letsencrypt/live/waskita-tollroad.app-intracs.co.id/fullchain.pem', '/etc/letsencrypt/live/waskita-tollroad.app-intracs.co.id/privkey.pem'))

