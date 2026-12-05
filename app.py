import os
import base64
from io import BytesIO
from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
from PIL import Image

app = Flask(__name__)
CORS(app)

# --- НАСТРОЙКИ ---
POLZA_API_KEY = "pza_6jf6PIBctASghefjPeOGNEeBRJF7yONI"  # <-- вставь свой ключ
MODEL_NAME = "qwen2.5-vl-72b-instruct"

def encode_image_to_base64(file_stream):
    """Конвертирует файл изображения в строку base64 с сжатием"""
    img = Image.open(file_stream)
    img.thumbnail((800, 800))
    buffer = BytesIO()
    img.save(buffer, format='JPEG', quality=70)
    buffer.seek(0)
    return base64.b64encode(buffer.read()).decode('utf-8')

@app.route('/webhook', methods=['POST'])
def webhook():
    try:
        description = request.form.get('description')
        
        if 'image_url' not in request.files:
            return jsonify({'success': False, 'message': 'Файл не найден'}), 400
            
        file = request.files['image_url']
        
        if file.filename == '':
            return jsonify({'success': False, 'message': 'Файл не выбран'}), 400

        image_base64 = encode_image_to_base64(file.stream)

        url = "https://api.polza.ai/v1/chat/completions"
        
        headers = {
            "Authorization": f"Bearer {POLZA_API_KEY}",
            "Content-Type": "application/json"
        }

        messages = [
            {
                "role": "system",
                "content": "Ты — эксперт по ремонту вещей FixIt!. Проанализируй фото поломки и описание пользователя. Дай четкий ответ: что сломано, примерная стоимость ремонта, сложность починки и можно ли починить самостоятельно. Будь вежлив и полезен."
            },
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": description},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_base64}"}}
                ]
            }
        ]

        payload = {
            "model": MODEL_NAME,
            "messages": messages,
            "max_tokens": 1000,
            "temperature": 0.3
        }

        response = requests.post(url, json=payload, headers=headers, timeout=120)
        response.raise_for_status()
        
        ai_answer = response.json()
        reply_content = ai_answer.get('choices', [{}])[0].get('message', {}).get('content', 'Не удалось получить ответ от ИИ.')

        return jsonify({
            'success': True,
            'message': reply_content
        })

    except requests.exceptions.HTTPError as e:
        print(f"HTTP ошибка: {e}")
        print(f"Ответ сервера: {e.response.text}")
        return jsonify({'success': False, 'message': f'Ошибка API: {e.response.text}'}), 500
    except Exception as e:
        print(f"Ошибка сервера: {e}")
        return jsonify({'success': False, 'message': f'Внутренняя ошибка: {str(e)}'}), 500

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
