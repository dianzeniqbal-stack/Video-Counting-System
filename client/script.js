// Konfigurasi
const CONFIG_KEY = 'vc_api_config';
let API_BASE = loadApiConfig();

// State management
let currentJobId = null;
let pollingInterval = null;
let isPolling = false;

// DOM Elements
const els = {
    apiUrl: document.getElementById('apiUrl'),
    saveConfigBtn: document.getElementById('saveConfigBtn'),
    configStatus: document.getElementById('configStatus'),
    location: document.getElementById('location'),
    videoFile: document.getElementById('videoFile'),
    startTime: document.getElementById('startTime'),
    countStart: document.getElementById('countStart'),
    countEnd: document.getElementById('countEnd'),
    submitBtn: document.getElementById('submitBtn'),
    resetBtn: document.getElementById('resetBtn'),
    statusCard: document.getElementById('statusCard'),
    jobId: document.getElementById('jobId'),
    statusText: document.getElementById('statusText'),
    progressBar: document.getElementById('progressBar'),
    progressText: document.getElementById('progressText'),
    refreshBtn: document.getElementById('refreshBtn'),
    stopBtn: document.getElementById('stopBtn'),
    resultCard: document.getElementById('resultCard'),
    resultContent: document.getElementById('resultContent'),
    downloadCsvBtn: document.getElementById('downloadCsvBtn'),
    logBox: document.getElementById('logBox'),
    clearLogBtn: document.getElementById('clearLogBtn')
};

// Load config dari localStorage
function loadApiConfig() {
    const saved = localStorage.getItem(CONFIG_KEY);
    if (saved) {
        try {
            return JSON.parse(saved).apiUrl || 'http://localhost:5093';
        } catch (e) {
            return 'http://localhost:5093';
        }
    }
    return 'http://localhost:5093';
}

// Save config ke localStorage
function saveApiConfig(url) {
    localStorage.setItem(CONFIG_KEY, JSON.stringify({ apiUrl: url }));
}

// Inisialisasi saat DOM siap
document.addEventListener('DOMContentLoaded', () => {
    init();
});

async function init() {
    // Set API URL dari config
    els.apiUrl.value = API_BASE;
    
    // Setup event listeners
    setupEventListeners();
    
    // Set default waktu (sekarang, format datetime-local)
    setDefaultTimes();
    
    // Load lokasi
    await loadLocations();
    
    addLog('Aplikasi siap. Silakan pilih lokasi dan upload video.');
}

// Set waktu default (sekarang, format datetime-local: Y-m-dTH:i)
function setDefaultTimes() {
    const now = new Date();
    // Format: YYYY-MM-DDTHH:MM (untuk input datetime-local)
    const pad = (n) => String(n).padStart(2, '0');
    const dateStr = `${now.getFullYear()}-${pad(now.getMonth()+1)}-${pad(now.getDate())}`;
    const timeStr = `${pad(now.getHours())}:${pad(now.getMinutes())}`;
    const datetimeStr = `${dateStr}T${timeStr}`;
    
    els.startTime.value = datetimeStr;
    els.countStart.value = datetimeStr;
    els.countEnd.value = datetimeStr;
}

// Setup event listeners
function setupEventListeners() {
    // Validasi form
    [els.location, els.videoFile, els.startTime, els.countStart, els.countEnd]
        .forEach(el => el.addEventListener('change', validateForm));

    // Tombol aksi
    els.submitBtn.addEventListener('click', submitForm);
    els.resetBtn.addEventListener('click', resetForm);
    els.refreshBtn.addEventListener('click', checkStatus);
    els.stopBtn.addEventListener('click', stopPolling);
    els.clearLogBtn.addEventListener('click', () => els.logBox.innerHTML = '');
    els.downloadCsvBtn.addEventListener('click', downloadCSV);
    
    // Config save
    els.saveConfigBtn.addEventListener('click', saveConfig);
}

// Validasi semua field
function validateForm() {
    const valid = els.location.value &&
                  els.videoFile.files.length > 0 &&
                  els.startTime.value &&
                  els.countStart.value &&
                  els.countEnd.value;
    els.submitBtn.disabled = !valid;
}

// Save konfigurasi API URL
function saveConfig() {
    const newUrl = els.apiUrl.value.trim().replace(/\/$/, ''); // remove trailing slash
    if (!newUrl) {
        showConfigStatus('URL tidak boleh kosong!', 'error');
        return;
    }
    
    try {
        new URL(newUrl);
    } catch (e) {
        showConfigStatus('Format URL tidak valid!', 'error');
        return;
    }
    
    const oldUrl = API_BASE;
    API_BASE = newUrl;
    saveApiConfig(newUrl);
    showConfigStatus('Konfigurasi tersimpan!', 'success');
    addLog(`API URL disimpan: ${newUrl}`);
    
    // Reload lokasi dengan API baru
    loadLocations();
    
    try {
        new URL(url);
    } catch (e) {
        showConfigStatus('Format URL tidak valid!', 'error');
        return;
    }
    
    API_BASE = url;
    saveApiConfig(url);
    showConfigStatus('Konfigurasi tersimpan!', 'success');
    addLog(`API URL disimpan: ${url}`);
}

function showConfigStatus(msg, type) {
    els.configStatus.textContent = msg;
    els.configStatus.className = type;
    setTimeout(() => {
        els.configStatus.textContent = '';
        els.configStatus.className = '';
    }, 3000);
}

// Load daftar lokasi dari API
async function loadLocations() {
    try {
        addLog('Mengambil data lokasi dari server...');
        const res = await fetch(`${API_BASE}/api/getLocation`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);

        const locations = await res.json();
        els.location.innerHTML = '<option value="">-- Pilih Lokasi --</option>';

        locations.forEach(loc => {
            const opt = document.createElement('option');
            opt.value = loc.location_id;
            opt.textContent = loc.nama || `Lokasi ${loc.location_id}`;
            els.location.appendChild(opt);
        });

        els.location.disabled = false;
        addLog(`✓ ${locations.length} lokasi berhasil dimuat.`, 'success');
    } catch (error) {
        addLog(`✗ Gagal load lokasi: ${error.message}`, 'error');
        els.location.innerHTML = '<option value="">-- Error --</option>';
    }
}

// Reset form
function resetForm() {
    if (confirm('Reset semua input?')) {
        els.location.value = '';
        els.videoFile.value = '';
        setDefaultTimes();
        els.statusCard.style.display = 'none';
        els.resultCard.style.display = 'none';
        stopPolling();
        currentJobId = null;
        addLog('Form di-reset.');
    }
}

// Submit: upload video + kirim form data
async function submitForm() {
    if (!validateFormFields()) return;

    els.submitBtn.disabled = true;
    addLog('Memulai proses upload...');

    try {
        // Step 1: Upload video
        const videoForm = new FormData();
        videoForm.append('video', els.videoFile.files[0]);

        addLog('Mengupload video...');
        const uploadRes = await fetch(`${API_BASE}/api/upload_video`, {
            method: 'POST',
            body: videoForm
        });

        const uploadData = await uploadRes.json();
        if (!uploadRes.ok) throw new Error(uploadData.message || 'Upload gagal');

        addLog(`✓ Video berhasil diupload: ${uploadData.filename}`, 'success');

        // Step 2: Submit form data
        const formData = new FormData();
        formData.append('location', els.location.value);
        formData.append('start_time', els.startTime.value);
        formData.append('count_start', els.countStart.value);
        formData.append('count_end', els.countEnd.value);

        addLog('Mengirim data konfigurasi...');
        const submitRes = await fetch(`${API_BASE}/api/submit`, {
            method: 'POST',
            body: formData
        });

        const submitData = await submitRes.json();
        if (!submitRes.ok) throw new Error(submitData.error || 'Submit gagal');

        // Gunakan job_id dari response server
        currentJobId = submitData.job_id;

        // Tampilkan status card
        els.statusCard.style.display = 'block';
        els.jobId.textContent = currentJobId;
        els.statusText.textContent = 'Processing';
        els.statusText.style.background = '#f39c12';
        updateProgress(20);
        els.stopBtn.style.display = 'inline-block';

        addLog(`✓ Job dikirim. Job ID: ${currentJobId}`, 'success');

        // Mulai polling status
        startPolling();

    } catch (error) {
        addLog(`✗ Error: ${error.message}`, 'error');
        alert(`Error: ${error.message}`);
        els.submitBtn.disabled = false;
    }
}

// Validasi field sebelum submit
function validateFormFields() {
    if (!els.location.value) {
        alert('Pilih lokasi terlebih dahulu!');
        return false;
    }
    if (!els.videoFile.files[0]) {
        alert('Upload video terlebih dahulu!');
        return false;
    }
    return true;
}

// Mulai polling status setiap 3 detik
function startPolling() {
    if (isPolling) return;

    isPolling = true;
    addLog('Memulai monitoring status (cek setiap 3 detik)...');
    checkStatus();  // Cek langsung pertama kali
    pollingInterval = setInterval(checkStatus, 3000);
}

// Hentikan polling
function stopPolling() {
    if (pollingInterval) {
        clearInterval(pollingInterval);
        pollingInterval = null;
    }
    isPolling = false;
    els.stopBtn.style.display = 'none';
    addLog('Monitoring dihentikan.');
}

// Cek status job dari API
async function checkStatus() {
    try {
        const res = await fetch(`${API_BASE}/api/status/${currentJobId}`);

        if (!res.ok) {
            if (res.status === 404) {
                // Job belum ada (masih starting)
                els.statusText.textContent = 'Menunggu...';
                updateProgress(30);
                return;
            }
            throw new Error(`HTTP ${res.status}`);
        }

        const data = await res.json();
        const status = data.status || 'unknown';

        // Update UI berdasarkan status
        switch(status) {
            case 'processing':
            case 'menunggu':
                els.statusText.textContent = 'Processing';
                els.statusText.style.background = '#f39c12';
                updateProgress(50);
                break;

            case 'selesai':
            case 'completed':
            case 'done':
                els.statusText.textContent = 'Selesai';
                els.statusText.style.background = '#27ae60';
                updateProgress(100);
                stopPolling();
                showResult(data.result || {});
                addLog('✓ Proses selesai. Hasil tersedia.', 'success');
                break;

            case 'error':
                els.statusText.textContent = 'Error';
                els.statusText.style.background = '#e74c3c';
                updateProgress(100);
                stopPolling();
                addLog(`✗ Error: ${data.message || 'Unknown error'}`, 'error');
                alert(`Error: ${data.message}`);
                break;

            default:
                els.statusText.textContent = status;
        }

    } catch (error) {
        addLog(`✗ Gagal cek status: ${error.message}`, 'error');
    }
}

// Update progress bar
function updateProgress(percent) {
    els.progressBar.style.width = `${percent}%`;
    els.progressText.textContent = `${percent}%`;
}

// Tampilkan hasil penghitungan
function showResult(result) {
    els.resultCard.style.display = 'block';

    let html = `<table class="result-table">
        <thead>
            <tr>
                <th>Line ID</th>
                <th>Car</th>
                <th>Bus</th>
                <th>Truck</th>
                <th>Motorcycle</th>
                <th>Total</th>
            </tr>
        </thead>
        <tbody>`;

    let grandTotal = 0;

    for (const [lineId, counts] of Object.entries(result)) {
        const total = (counts.car || 0) + (counts.bus || 0) + (counts.truck || 0) + (counts.motorcycle || 0);
        grandTotal += total;

        html += `<tr>
            <td><strong>${lineId}</strong></td>
            <td>${counts.car || 0}</td>
            <td>${counts.bus || 0}</td>
            <td>${counts.truck || 0}</td>
            <td>${counts.motorcycle || 0}</td>
            <td><strong>${total}</strong></td>
        </tr>`;
    }

    html += `<tr class="total-row">
        <td><strong>TOTAL</strong></td>
        <td colspan="4"></td>
        <td><strong>${grandTotal}</strong></td>
    </tr>
    </tbody></table>`;

    els.resultContent.innerHTML = html;
    addLog(`✓ Hasil ditampilkan. Total kendaraan: ${grandTotal}`, 'success');
}

// Download hasil sebagai CSV
function downloadCSV() {
    const table = els.resultContent.querySelector('table');
    if (!table) {
        alert('Tidak ada data untuk diunduh.');
        return;
    }

    let csv = 'Line ID,Car,Bus,Truck,Motorcycle,Total\n';
    const rows = table.querySelectorAll('tbody tr');

    rows.forEach(row => {
        const cells = row.querySelectorAll('td');
        if (cells.length === 6) {
            const lineId = cells[0].textContent.trim();
            const car = cells[1].textContent.trim();
            const bus = cells[2].textContent.trim();
            const truck = cells[3].textContent.trim();
            const motorcycle = cells[4].textContent.trim();
            const total = cells[5].textContent.trim();
            csv += `${lineId},${car},${bus},${truck},${motorcycle},${total}\n`;
        }
    });

    const blob = new Blob([csv], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `hasil_counting_${currentJobId || 'unknown'}.csv`;
    a.click();
    window.URL.revokeObjectURL(url);
    addLog('✓ File CSV berhasil diunduh.', 'success');
}

// Tambah log ke UI
function addLog(message, type = 'info') {
    const time = new Date().toLocaleTimeString('id-ID');
    const entry = document.createElement('p');
    entry.className = `log-entry ${type}`;
    entry.textContent = `[${time}] ${message}`;
    els.logBox.insertBefore(entry, els.logBox.firstChild);

    // Batasi maksimal 100 entry
    while (els.logBox.children.length > 100) {
        els.logBox.removeChild(els.logBox.lastChild);
    }
}
