let deviceTrafficChart = null;
let uploadDownloadChart = null;
let ws = null;

function formatBytes(bytes) {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function updateConnectionStatus(connected) {
    const statusDot = document.getElementById('ws-status');
    const statusText = document.getElementById('ws-text');

    if (connected) {
        statusDot.classList.remove('disconnected');
        statusDot.classList.add('connected');
        statusText.textContent = 'Connected';
    } else {
        statusDot.classList.remove('connected');
        statusDot.classList.add('disconnected');
        statusText.textContent = 'Disconnected';
    }
}

function renderDeviceCards(devices) {
    const container = document.getElementById('devices-container');

    if (!devices || devices.length === 0) {
        container.innerHTML = '<p class="loading">No active devices</p>';
        return;
    }

    container.innerHTML = devices.map(device => `
        <div class="device-card">
            <div class="device-header">
                <div class="device-ip">${device.ip}</div>
                <div class="device-mac">${device.mac}</div>
            </div>
            <div class="device-stats">
                <div class="stat-item">
                    <div class="stat-label">Upload</div>
                    <div class="stat-value upload">${formatBytes(device.bytes_sent)}</div>
                </div>
                <div class="stat-item">
                    <div class="stat-label">Download</div>
                    <div class="stat-value download">${formatBytes(device.bytes_received)}</div>
                </div>
            </div>
        </div>
    `).join('');
}

function updateCharts(devices) {
    if (!devices || devices.length === 0) return;

    const deviceLabels = devices.map(d => d.ip);
    const uploadData = devices.map(d => d.bytes_sent);
    const downloadData = devices.map(d => d.bytes_received);
    const totalData = devices.map(d => d.bytes_sent + d.bytes_received);

    if (deviceTrafficChart) {
        deviceTrafficChart.data.labels = deviceLabels;
        deviceTrafficChart.data.datasets[0].data = totalData;
        deviceTrafficChart.update();
    } else {
        const ctx1 = document.getElementById('deviceTrafficChart');
        deviceTrafficChart = new Chart(ctx1, {
            type: 'bar',
            data: {
                labels: deviceLabels,
                datasets: [{
                    label: 'Total Traffic (bytes)',
                    data: totalData,
                    backgroundColor: '#3498db',
                    borderColor: '#2980b9',
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });
    }

    if (uploadDownloadChart) {
        uploadDownloadChart.data.labels = deviceLabels;
        uploadDownloadChart.data.datasets[0].data = uploadData;
        uploadDownloadChart.data.datasets[1].data = downloadData;
        uploadDownloadChart.update();
    } else {
        const ctx2 = document.getElementById('uploadDownloadChart');
        uploadDownloadChart = new Chart(ctx2, {
            type: 'bar',
            data: {
                labels: deviceLabels,
                datasets: [
                    {
                        label: 'Upload (bytes)',
                        data: uploadData,
                        backgroundColor: '#e67e22',
                        borderColor: '#d35400',
                        borderWidth: 1
                    },
                    {
                        label: 'Download (bytes)',
                        data: downloadData,
                        backgroundColor: '#3498db',
                        borderColor: '#2980b9',
                        borderWidth: 1
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });
    }
}

function connectWebSocket() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws/traffic/`;

    ws = new WebSocket(wsUrl);

    ws.onopen = function() {
        console.log('WebSocket connected');
        updateConnectionStatus(true);
    };

    ws.onmessage = function(event) {
        const data = JSON.parse(event.data);
        if (data.devices) {
            renderDeviceCards(data.devices);
            updateCharts(data.devices);
        }
    };

    ws.onerror = function(error) {
        console.error('WebSocket error:', error);
        updateConnectionStatus(false);
    };

    ws.onclose = function() {
        console.log('WebSocket disconnected');
        updateConnectionStatus(false);
        setTimeout(connectWebSocket, 3000);
    };
}

async function loadInitialData() {
    try {
        const response = await fetch('/api/traffic-snapshots/latest/');
        const data = await response.json();

        const devices = data.map(snapshot => ({
            ip: snapshot.device_ip,
            mac: snapshot.device_mac,
            bytes_sent: snapshot.total_bytes_sent,
            bytes_received: snapshot.total_bytes_received,
            packets_sent: 0,
            packets_received: 0
        }));

        renderDeviceCards(devices);
        updateCharts(devices);
    } catch (error) {
        console.error('Error loading initial data:', error);
    }
}

document.addEventListener('DOMContentLoaded', function() {
    loadInitialData();
    connectWebSocket();
});
