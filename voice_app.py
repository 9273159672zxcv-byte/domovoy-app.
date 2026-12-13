import os
import time
from gtts import gTTS
from plyer import tts
from jnius import autoclass, PythonJavaClass, java_method
import requests

# --- Настройки Android ---
PythonActivity = autoclass('org.kivy.android.PythonActivity')
Context = autoclass('android.content.Context')
AudioManager = autoclass('android.media.AudioManager')

# --- Нативная запись ---
MediaRecorder = autoclass('android.media.MediaRecorder')
AudioSource = autoclass('android.media.MediaRecorder$AudioSource')
OutputFormat = autoclass('android.media.MediaRecorder$OutputFormat')
AudioEncoder = autoclass('android.media.MediaRecorder$AudioEncoder')

# --- API ---
API_KEY = "pza_wVLge78Cu4eFAvFN5zai0Krh0xIP1G4W"
API_URL = "https://api.polza.ai/api/v1/chat/completions"

logger_callback = None
status_callback = None

def set_logger(callback):
    global logger_callback
    logger_callback = callback

def log(msg):
    print(msg)
    if logger_callback:
        logger_callback(msg)

def set_status(text):
    if status_callback:
        status_callback(text)

def say(text):
    try:
        tts.speak(text)
    except Exception as e:
        log(f"Ошибка TTS: {e}")

def record_audio(duration=5):
    try:
        log("Начинаю запись...")
        set_status("Слушаю...")
        context = PythonActivity.mActivity
        cache_dir = context.getCacheDir().getAbsolutePath()
        audio_file = os.path.join(cache_dir, "record.3gp")
        
        recorder = MediaRecorder()
        recorder.setAudioSource(AudioSource.MIC)
        recorder.setOutputFormat(OutputFormat.THREE_GPP)
        recorder.setAudioEncoder(AudioEncoder.AMR_NB)
        recorder.setOutputFile(audio_file)
        recorder.prepare()
        recorder.start()
        time.sleep(duration)
        recorder.stop()
        recorder.release()
        log("Запись завершена.")
        return audio_file
    except Exception as e:
        log(f"Ошибка записи: {e}")
        return None

def ask_llm(user_message):
    log(f"Отправка в LLM: {user_message[:50]}...")
    set_status("Думаю...")
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    payload = {"model": "deepseek-chat", "messages": [{"role": "user", "content": user_message}]}
    try:
        response = requests.post(API_URL, headers=headers, json=payload, timeout=20)
        if response.status_code == 200:
            answer = response.json()["choices"][0]["message"]["content"]
            log(f"Получен ответ: {answer[:50]}...")
            return answer
        return "Ошибка API."
    except Exception as e:
        log(f"Ошибка сети: {e}")
        return "Проблема с интернетом."

def listen_once(status_cb):
    global status_callback
    status_callback = status_cb
    
    # 1. Запись
    audio_file = record_audio(5)
    if not audio_file:
        set_status("Ошибка записи")
        return
    
    # 2. Заглушка распознавания (пока)
    # В реальности здесь будет SpeechRecognizer
    text = "Привет, как дела?"
    log(f"[ЗАГЛУШКА] Распознано: {text}")
    
    # 3. Обработка команды
    if "громче" in text.lower():
        answer = "Сделал громче."
    elif "тише" in text.lower():
        answer = "Сделал тише."
    else:
        answer = ask_llm(text)
    
    # 4. Ответ
    say(answer)
    set_status(f"Ответ: {answer}")
