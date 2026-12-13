import os
import time
import json
import re
import threading
from datetime import datetime, timedelta
from gtts import gTTS
from plyer import tts
from jnius import autoclass, cast
import requests
import speech_recognition as sr
import yt_dlp

# --- Android Classes ---
PythonActivity = autoclass('org.kivy.android.PythonActivity')
Context = autoclass('android.content.Context')
AudioManager = autoclass('android.media.AudioManager')
MediaPlayer = autoclass('android.media.MediaPlayer')
Uri = autoclass('android.net.Uri')

# --- Настройки ---
API_KEY = "pza_wVLge78Cu4eFAvFN5zai0Krh0xIP1G4W"
API_URL = "https://api.polza.ai/api/v1/chat/completions"
ALARMS_FILE = 'alarms.json'
NOTES_FILE = 'notes.json'

r = sr.Recognizer()
music_process = None
current_volume = 50

# Списки радиостанций
RADIO_STATIONS = {
    "юлдаш": {"city": "Уфа", "genre": "Фолк", "url": "http://radio.mediacdn.ru/uldash_new.mp3"},
    "европа плюс": {"city": "Москва", "genre": "Поп", "url": "http://ep128.hostingradio.ru:8030/ep128"},
    "ретро fm": {"city": "Москва", "genre": "Поп", "url": "https://retro.hostingradio.ru:8043/retro256.mp3"},
    "наше радио": {"city": "Москва", "genre": "Рок", "url": "http://nashe1.hostingradio.ru/nashe-128.mp3"},
}

logger_callback = None
def set_logger(callback):
    global logger_callback
    logger_callback = callback

def log(msg):
    print(msg)
    if logger_callback:
        logger_callback(msg)

status_callback = None
def set_status(text):
    global status_callback
    if status_callback:
        status_callback(text)

def say(text):
    try:
        tts.speak(text)
    except Exception as e:
        log(f"Ошибка TTS: {e}")

def stop_audio():
    global music_process
    try:
        if music_process:
            music_process.stop()
            music_process.release()
            music_process = None
        log("Аудио остановлено.")
    except Exception as e:
        log(f"Ошибка остановки: {e}")

def set_volume(level):
    global current_volume
    current_volume = max(0, min(100, level))
    try:
        audio_manager = PythonActivity.mActivity.getSystemService(Context.AUDIO_SERVICE)
        max_vol = audio_manager.getStreamMaxVolume(AudioManager.STREAM_MUSIC)
        new_vol = int((current_volume / 100) * max_vol)
        audio_manager.setStreamVolume(AudioManager.STREAM_MUSIC, new_vol, 0)
        log(f"Громкость: {current_volume}%")
    except Exception as e:
        log(f"Ошибка громкости: {e}")

def play_audio_url(url):
    global music_process
    try:
        stop_audio()
        music_process = MediaPlayer()
        music_process.setDataSource(url)
        music_process.prepare()
        music_process.start()
        log("Воспроизведение начато.")
    except Exception as e:
        log(f"Ошибка воспроизведения: {e}")

def ask_llm(user_message):
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    payload = {"model": "deepseek-chat", "messages": [{"role": "user", "content": user_message}]}
    try:
        response = requests.post(API_URL, headers=headers, json=payload, timeout=20)
        if response.status_code == 200:
            return response.json()["choices"][0]["message"]["content"]
        return "Ошибка API."
    except Exception as e:
        log(f"Ошибка сети: {e}")
        return "Проблема с интернетом."

def listen_once(status_cb):
    global status_callback
    status_callback = status_cb
    
    try:
        set_status("Слушаю...")
        with sr.Microphone() as source:
            r.adjust_for_ambient_noise(source, duration=0.5)
            audio = r.listen(source, timeout=5, phrase_time_limit=5)
        
        text = r.recognize_google(audio, language="ru-RU").lower()
        log(f"Распознано: {text}")
        set_status(f"Вы: {text}")
        
        if any(w in text for w in ["стоп", "останови", "хватит"]):
            stop_audio()
            say("Остановил.")
            return

        if "громче" in text:
            set_volume(current_volume + 20)
            say("Громче.")
            return
        if "тише" in text:
            set_volume(current_volume - 20)
            say("Тише.")
            return

        if "радио" in text:
            for station_name, info in RADIO_STATIONS.items():
                if station_name in text:
                    say(f"Включаю {station_name}")
                    play_audio_url(info['url'])
                    return
            say("Не знаю такую станцию.")
            return

        answer = ask_llm(text)
        say(answer)
        set_status(f"Ответ: {answer}")

    except sr.WaitTimeoutError:
        set_status("Не услышал.")
    except sr.UnknownValueError:
        set_status("Не понял.")
    except Exception as e:
        log(f"Ошибка: {e}")
        set_status("Ошибка.")
