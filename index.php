<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>Upload Video Counting</title>
  <style>
    body {
      font-family: Arial, sans-serif;
      max-width: 600px;
      margin: 20px auto;
    }
    label {
      display: block;
      margin-top: 10px;
      font-weight: bold;
    }
    input, select, button {
      width: 100%;
      padding: 8px;
      margin-top: 4px;
    }
    table {
      width: 100%;
      margin-top: 30px;
      border-collapse: collapse;
    }
    th, td {
      border: 1px solid #ddd;
      padding: 10px;
      text-align: center;
    }
    th {
      background-color: #f2f2f2;
    }
  </style>
</head>
<body>

    <h2>Form Upload Rekaman CCTV</h2>

    <form id="uploadForm" enctype="multipart/form-data">
        <label for="video">File Video (MP4):</label>
        <input type="file" name="video" id="video" accept="video/mp4" required />
        <input type="hidden" name="uploaded_video_name" id="uploaded_video_name" />

        <label for="start_time">Waktu Awal Video:</label>
        <input type="datetime-local" name="start_time" id="start_time" step="1" required />

        <label for="count_start">Waktu Mulai Counting:</label>
        <input type="datetime-local" name="count_start" id="count_start" step="1" required />

        <label for="count_end">Waktu Akhir Counting:</label>
        <input type="datetime-local" name="count_end" id="count_end" step="1" required />

        <label for="location">Pilih Lokasi:</label>
        <select name="location" id="location">
            <option disabled selected>Loading...</option>
        </select>

        <button type="submit" id="submitBtn">Proses</button>
        <pre id="status"></pre>
    </form>


    <script>
        document.addEventListener("DOMContentLoaded", function() {
            fetch('http://172.16.255.12:5093/api/getLocation')
            .then(response => response.json())
            .then(data => {
                const locationDropdown = document.getElementById('location');
                locationDropdown.innerHTML = ''; // Bersihkan opsi awal

                if (data.length === 0) {
                locationDropdown.innerHTML = '<option value="">Tidak ada lokasi</option>';
                } else {
                locationDropdown.innerHTML = '<option value="">Pilih lokasi</option>';
                data.forEach(loc => {
                    const option = document.createElement('option');
                    option.value = loc.location_id; // sesuaikan dengan nama kolom ID di tabel location
                    option.textContent = loc.nama; // sesuaikan dengan nama kolom nama lokasi
                    locationDropdown.appendChild(option);
                });
                }
            })
            .catch(error => {
                console.error('Gagal mengambil lokasi:', error);
                document.getElementById('location').innerHTML = '<option value="">Gagal memuat lokasi</option>';
            });
        });
    </script>

    <script>
        document.getElementById('video').addEventListener('change', function () {
            const videoFile = this.files[0];
            const submitBtn = document.getElementById('submitBtn');
            const status = document.getElementById('status');

            if (!videoFile) return;

            // Periksa apakah file berekstensi .mp4
            if (!videoFile.name.toLowerCase().endsWith(".mp4")) {
                alert("File harus berekstensi .mp4");
                return;
            }

            // Ubah UI saat upload dimulai
            submitBtn.disabled = true;
            submitBtn.textContent = "Sedang upload video...";
            status.textContent = "⏳ Mengunggah video...";

            const videoFormData = new FormData();
            videoFormData.append('video', videoFile);

            fetch('http://172.16.255.12:5093/api/upload_video', {
                method: 'POST',
                body: videoFormData
            })
            .then(res => res.json())
            .then(data => {
                if (data.status === 'success') {
                    document.getElementById('uploaded_video_name').value = data.filename; // simpan nama file
                    status.textContent = "✅ Video berhasil diupload.";
                } else {
                    throw new Error(data.message || "Gagal upload");
                }
            })
            .catch(err => {
                status.textContent = "❌ Gagal upload video.";
                console.error(err);
            })
            .finally(() => {
                submitBtn.disabled = false;
                submitBtn.textContent = "Proses";
            });
        });
    </script>

    <script>
        document.getElementById('uploadForm').addEventListener('submit', function (e) {
            e.preventDefault();

            const formData = new FormData(this);
            const status = document.getElementById('status');
            const videoName = document.getElementById('uploaded_video_name').value;

            if (!videoName) {
                status.textContent = "⚠️ Silakan pilih video terlebih dahulu.";
                return;
            }

            // Hapus elemen file sebelum kirim, karena sudah diupload sebelumnya
            formData.delete('video');

            fetch('http://172.16.255.12:5093/api/submit', {
                method: 'POST',
                body: formData
            })
            .then(res => res.json())
            .then(data => {
                if (data.message === 'Success') {
                    status.textContent = `✅ Job diproses. Job ID: ${data.job_id}`;
                    
                } else {
                    status.textContent = "❌ Gagal memproses job.";
                }
            })
            .catch(err => {
                status.textContent = "❌ Error saat submit form.";
                console.error(err);
            });
        });
    </script>

   
</body>
</html>

