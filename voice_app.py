import os
import time
import json
from gtts import gTTS
from plyer import tts
from jnius import autoclass
import requests
import re
from datetime import datetime
import speech_recognition as sr

# --- Настройки Android ---
PythonActivity = autoclass('org.kivy.android.PythonActivity')
Context = autoclass('android.content.Context')
AudioManager = autoclass('android.media.AudioManager')

# --- API ---
API_KEY = "pza_wVLge78Cu4eFAvFN5zai0Krh0xIP1G4W"
API_URL = "https://api.polza.ai/api/v1/chat/completions"

logger_callback = None
status_callback = None
current_volume = 50
r = sr.Recognizer()

# --- Радио ---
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

# --- Будильники (заготовка) ---
ALARMS_FILE = 'alarms.json'
alarms = []
if os.path.exists(ALARMS_FILE):
    try:
        with open(ALARMS_FILE, 'r', encoding='utf-8') as f: alarms = json.load(f)
    except: pass

def save_alarms():
    with open(ALARMS_FILE, 'w', encoding='utf-8') as f: json.dump(alarms, f, ensure_ascii=False)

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
    
    # Громкость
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
    
    # Радио (пока только говорит, что включает)
    if "радио" in text_lower:
        for station_name in RADIO_STATIONS.keys():
            if station_name in text_lower:
                return f"Включаю {station_name} (плеер пока не подключен)."
        return "Не понял, какое радио включить."
    
    # Будильник
    if "будильник" in text_lower or "разбуди" in text_lower:
        time_match = re.search(r'(\d{1,2})[:.]?\s*(\d{2})', text_lower)
        if time_match:
            hours = int(time_match.group(1))
            minutes = int(time_match.group(2))
            time_str = f"{hours:02d}:{minutes:02d}"
            alarms.append({'time': time_str, 'triggered_today': False})
            save_alarms()
            return f"Будильник на {time_str} установлен."
        return "Не расслышал время."
    
    # Если не команда — в LLM
    return ask_llm(text)

def listen_once(status_cb):
    global status_callback
    status_callback = status_cb
    
    try:
        log("Начинаю запись...")
        set_status("Слушаю...")
        
        with sr.Microphone() as source:
            r.adjust_for_ambient_noise(source, duration=0.5)
            audio = r.listen(source, timeout=5, phrase_time_limit=5)
        
        log("Запись завершена. Распознаю...")
        text = r.recognize_google(audio, language="ru-RU").lower()
        log(f"Распознано: {text}")
        
        response = process_command(text)
        say(response)
        set_status(f"Ответ: {response}")
        
    except sr.WaitTimeoutError:
        log("Таймаут записи.")
        set_status("Не услышал.")
    except sr.UnknownValueError:
        log("Не удалось распознать.")
        set_status("Не понял.")
    except Exception as e:
        log(f"Ошибка: {e}")
        set_status("Ошибка.")
