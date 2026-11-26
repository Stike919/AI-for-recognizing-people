import base64
import time
import cv2
import numpy as np
from flask import Flask, render_template, request, jsonify
from ultralytics import YOLO

app = Flask(__name__)

# Завантажуємо легку модель YOLOv8 (автоматично завантажиться при першому запуску)
model = YOLO('yolov8n.pt')

# Фіксація часу запуску для статистики
START_TIME = time.time()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/process_frame', methods=['POST'])
def process_frame():
    try:
        data = request.get_json()
        if not data or 'image' not in data:
            return jsonify({'error': 'No image provided'}), 400

        # Декодування Base64 зображення від клієнта
        img_bytes = base64.b64decode(data['image'].split(',')[1])
        np_arr = np.frombuffer(img_bytes, np.uint8)
        frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

        if frame is None:
            return jsonify({'error': 'Failed to decode image'}), 400

        # Детекція через YOLOv8 (клас 0 відповідає за людей у COCO dataset)
        results = model(frame, classes=[0], verbose=False)[0]
        
        people_count = 0
        detections = []

        # Обробка результатів
        for box in results.boxes:
            conf = float(box.conf[0])
            if conf >= 0.4:  # Поріг впевненості (40%)
                people_count += 1
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                
                detections.append({
                    'box': [x1, y1, x2, y2],
                    'conf': round(conf * 100, 1)
                })

                # Малюємо прямокутник та напис прямо на кадрі
                label = f"Person {conf * 100:.1f}%"
                
                # Зелений колір (BGR)
                color = (0, 255, 65)
                
                # Рамка
                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                
                # Фон під текст
                (w, h), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
                cv2.rectangle(frame, (x1, y1 - 25), (x1 + w, y1), color, -1)
                
                # Текст (чорний на зеленому)
                cv2.putText(frame, label, (x1, y1 - 7),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2, cv2.LINE_AA)

        # Кодування обробленого кадру назад у Base64 JPEG
        _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 70])
        processed_base64 = base64.b64encode(buffer).decode('utf-8')

        uptime = int(time.time() - START_TIME)

        return jsonify({
            'image': f"data:image/jpeg;base64,{processed_base64}",
            'people_count': people_count,
            'uptime': uptime
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    # adhoc підключає SSL (HTTPS) для розблокування камери на мобільних пристроях
    print("🚀 Запуск сервера AI Camera...")
    app.run(host='0.0.0.0', port=5000, ssl_context='adhoc', debug=False)