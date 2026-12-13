import os
import time
from gtts import gTTS
from plyer import tts
from jnius import autoclass, PythonJavaClass, java_method
import requests
import re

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
current_volume = 50

# --- Список радиостанций (ссылки на потоки) ---
RADIO_STATIONS = {
    "европа плюс": "http://ep128.hostingradio.ru:8030/ep128",
    "ретро фм": "https://retro.hostingradio.ru:8043/retro256.mp3",
    "наше радио": "http://nashe1.hostingradio.ru/nashe-128.mp3",
    "русское радио": "http://rusradio.hostingradio.ru/rusradio128.mp3",
    "радио шансон": "https://chanson.hostingradio.ru:8041/chanson256.mp3",
    "юлдаш": "http://radio.mediacdn.ru/uldash_new.mp3",
    "роксана": "https://stream.roksanaradio.ru/roksana.aac",
    "z100": "https://stream.revma.ihrhls.com/zc1469.mp3",
    "q104.3": "https://stream.revma.ihrhls.com/zc1465",
    "wqxr": "http://stream.wqxr.org/wqxr.aac",
}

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

def set_volume(level):
    global current_volume
    current_volume = max(0, min(100, level))
    try:
        activity = PythonActivity.mActivity
        audio_manager = activity.getSystemService(Context.AUDIO_SERVICE)
        max_vol = audio_manager.getStreamMaxVolume(AudioManager.STREAM_MUSIC)
        new_vol = int(max_vol * (current_volume / 100.0))
        audio_manager.setStreamVolume(AudioManager.STREAM_MUSIC, new_vol, 0)
        log(f"Громкость: {current_volume}%")
    except Exception as e:
        log(f"Ошибка громкости: {e}")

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

def process_command(text):
    global current_volume
    text_lower = text.lower()
    
    # --- Управление громкостью ---
    vol_match = re.search(r'(громкость|звук).*?(\d+)', text_lower)
    if vol_match:
        val = int(vol_match.group(2))
        set_volume(val)
        return f"Громкость {val}%"
    
    if any(word in text_lower for word in ["громче", "прибавь", "увеличь", "погромче"]):
        set_volume(current_volume + 20)
        return "Сделал громче."
    
    if any(word in text_lower for word in ["тише", "убавь", "уменьши", "потише"]):
        set_volume(current_volume - 20)
        return "Сделал тише."
    
    if any(word in text_lower for word in ["выключи звук", "без звука", "мьют", "mute"]):
        set_volume(0)
        return "Звук выключен."
    
    if any(word in text_lower for word in ["включи звук", "верни звук", "unmute"]):
        set_volume(50)
        return "Звук включен."
    
    # --- Радио ---
    if "радио" in text_lower or "включи" in text_lower:
        for station_name, stream_url in RADIO_STATIONS.items():
            if station_name in text_lower:
                # Пока просто говорим, что включаем (без реального плеера)
                return f"Включаю {station_name}."
        return "Не понял, какое радио включить."
    
    # --- Если команда не распознана, отправляем в LLM ---
    return ask_llm(text)

def listen_once(status_cb):
    global status_callback
    status_callback = status_cb
    
    # 1. Запись
    audio_file = record_audio(5)
    if not audio_file:
        set_status("Ошибка записи")
        return
    
    # 2. Заглушка распознавания (пока)
    text = "Сделай громче"
    log(f"[ЗАГЛУШКА] Распознано: {text}")
    
    # 3. Обработка команды
    response = process_command(text)
    
    # 4. Ответ
    say(response)
    set_status(f"Ответ: {response}")
