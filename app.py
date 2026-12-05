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
# Ключ от Polza.ai (получи его в личном кабинете polza.ai)
POLZA_API_KEY = "pza_6jf6PlBctASghefjPeOGNEeBRJF7y0NI" 
# Модель Qwen (можно выбрать qwen2.5-vl-72b-instruct или другую доступную)
MODEL_NAME = "qwen2.5-vl-72b-instruct"
 
# Проверка наличия ключа
if POLZA_API_KEY == "ВАШ_КЛЮЧ_POLZA_AI":
    print("ОШИБКА: Не забудьте заменить ВАШ_КЛЮЧ_POLZA_AI на реальный ключ из личного кабинета Polza.ai!")
 
def encode_image_to_base64(file_stream):
 def encode_image_to_base64(file_stream):
    """Конвертирует файл изображения в строку base64 с сжатием"""
    img = Image.open(file_stream)
    img.thumbnail((800, 800))  # Уменьшаем до 800x800
    buffer = BytesIO()
    img.save(buffer, format='JPEG', quality=70)  # Сжимаем JPEG с качеством 70%
    buffer.seek(0)
    return base64.b64encode(buffer.read()).decode('utf-8')
@app.route('/webhook', methods=['POST'])
def webhook():
    try:
        # 1. Получаем текстовое описание проблемы
        description = request.form.get('description')
        
        # 2. Получаем файл напрямую из формы
        if 'image_url' not in request.files:
            return jsonify({'success': False, 'message': 'Файл не найден. Поле должно называться image_url'}), 400
            
        file = request.files['image_url']
        
        if file.filename == '':
            return jsonify({'success': False, 'message': 'Файл не выбран'}), 400
 
        # Проверяем расширение файла (опционально, но полезно)
        allowed_extensions = {'png', 'jpg', 'jpeg', 'webp'}
        filename_parts = file.filename.rsplit('.', 1)
        if len(filename_parts) != 2 or filename_parts[1].lower() not in allowed_extensions:
            return jsonify({'success': False, 'message': 'Поддерживаются только форматы: png, jpg, jpeg, webp'}), 400
 
        # 3. Конвертируем файл в base64 для отправки в нейросеть
        image_base64 = encode_image_to_base64(file.stream)
 
        # 4. Формируем запрос к Polza.ai (Qwen)
        url = f"https://api.polza.ai/v1/chat/completions"
        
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
 
        # Отправляем запрос в Qwen
        response = requests.post(url, json=payload, headers=headers, timeout=60)
        response.raise_for_status()
        
        ai_answer = response.json()
        
        # Извлекаем текст ответа от ИИ
        reply_content = ai_answer.get('choices', [{}])[0].get('message', {}).get('content', 'Не удалось получить ответ от ИИ.')
 
        return jsonify({
            'success': True,
            'message': reply_content,
            'raw_response': ai_answer
        })
 
    except Exception as e:
        print(f"Ошибка сервера: {e}")
        return jsonify({'success': False, 'message': f'Внутренняя ошибка сервера: {str(e)}'}), 500
 
if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port, debug=False)

    
