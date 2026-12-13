import os
import time
import json
from gtts import gTTS
from plyer import tts
from jnius import autoclass
import requests
from datetime import datetime
import speech_recognition as sr

# --- Настройки Android ---
PythonActivity = autoclass('org.kivy.android.PythonActivity')
Context = autoclass('android.content.Context')
AudioManager = autoclass('android.media.AudioManager')

# --- API ---
API_KEY = "pza_wVLge78Cu4eFAvFN5zai0Krh0xIP1G4W"
API_URL = "https://api.polza.ai/api/v1/chat/completions"

# --- Глобальные переменные ---
logger_callback = None
status_callback = None
current_volume = 50
r = sr.Recognizer()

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
    log(f"LLM: {user_message[:50]}...")
    set_status("Думаю...")
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    payload = {"model": "deepseek-chat", "messages": [{"role": "user", "content": user_message}]}
    try:
        response = requests.post(API_URL, headers=headers, json=payload, timeout=20)
        if response.status_code == 200:
            answer = response.json()["choices"][0]["message"]["content"]
            log(f"Ответ LLM: {answer[:50]}...")
            return answer
        return "Ошибка API."
    except Exception:
        return "Проблема с интернетом."

def listen_once(status_cb):
    global status_callback
    status_callback = status_cb
    
    try:
        log("Начинаю запись...")
        set_status("Слушаю...")
        
        # Используем SpeechRecognition для записи и распознавания
        with sr.Microphone() as source:
            r.adjust_for_ambient_noise(source, duration=0.5)
            audio = r.listen(source, timeout=5, phrase_time_limit=5)
        
        log("Запись завершена. Распознаю...")
        text = r.recognize_google(audio, language="ru-RU").lower()
        log(f"Распознано: {text}")
        
        # Обработка команд
        if "громче" in text or "прибавь" in text:
            set_volume(current_volume + 20)
            answer = "Сделал громче."
        elif "тише" in text or "убавь" in text:
            set_volume(current_volume - 20)
            answer = "Сделал тише."
        elif "радио" in text:
            # Заглушка для радио (пока)
            answer = "Радио пока не подключено."
        else:
            answer = ask_llm(text)
        
        say(answer)
        set_status(f"Ответ: {answer}")
        
    except sr.WaitTimeoutError:
        log("Таймаут записи.")
        set_status("Не услышал.")
    except sr.UnknownValueError:
        log("Не удалось распознать.")
        set_status("Не понял.")
    except Exception as e:
        log(f"Ошибка: {e}")
        set_status("Ошибка.")
