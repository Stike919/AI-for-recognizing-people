const video = document.getElementById('webcam');
const processedImg = document.getElementById('processed-stream');
const canvas = document.getElementById('capture-canvas');
const ctx = canvas.getContext('2d');

const fpsVal = document.getElementById('fps-val');
const countVal = document.getElementById('count-val');
const uptimeVal = document.getElementById('uptime-val');

let lastFrameTime = performance.now();
let isProcessing = false;

// Ініціалізація задньої камери смартфона
async function initCamera() {
    try {
        const stream = await navigator.mediaDevices.getUserMedia({
            video: {
                facingMode: { ideal: "environment" }, // Задня камера
                width: { ideal: 640 },
                height: { ideal: 480 }
            },
            audio: false
        });
        video.srcObject = stream;
        
        video.onloadedmetadata = () => {
            canvas.width = video.videoWidth;
            canvas.height = video.videoHeight;
            requestAnimationFrame(sendFrameLoop);
        };
    } catch (err) {
        alert("Помилка доступу до камери: " + err.message);
    }
}

// Форматування часу Uptime (секунди в HH:MM:SS)
function formatUptime(seconds) {
    const hrs = Math.floor(seconds / 3600).toString().padStart(2, '0');
    const mins = Math.floor((seconds % 3600) / 60).toString().padStart(2, '0');
    const secs = (seconds % 60).toString().padStart(2, '0');
    return `${hrs}:${mins}:${secs}`;
}

// Захоплення кадру та відправка на Python-сервер
async function sendFrameLoop() {
    if (!isProcessing && video.readyState === video.HAVE_ENOUGH_DATA) {
        isProcessing = true;

        // Малюємо кадр з відео на прихований canvas
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
        
        // Отримуємо JPEG зображення у форматі Base64
        const dataUrl = canvas.toDataURL('image/jpeg', 0.6);

        try {
            const response = await fetch('/process_frame', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ image: dataUrl })
            });

            if (response.ok) {
                const result = await response.json();
                
                // Відображаємо оброблений кадр з рамками
                processedImg.src = result.image;
                
                // Оновлюємо статистику
                countVal.textContent = result.people_count;
                uptimeVal.textContent = formatUptime(result.uptime);

                // Розрахунок FPS
                const now = performance.now();
                const fps = Math.round(1000 / (now - lastFrameTime));
                lastFrameTime = now;
                fpsVal.textContent = fps;
            }
        } catch (e) {
            console.error("Помилка відправки кадру:", e);
        } finally {
            isProcessing = false;
        }
    }
    
    requestAnimationFrame(sendFrameLoop);
}

window.addEventListener('DOMContentLoaded', initCamera);