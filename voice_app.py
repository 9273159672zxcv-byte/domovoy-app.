import os
import time
import webbrowser
from gtts import gTTS
from plyer import tts
from jnius import autoclass
import requests
import speech_recognition as sr

PythonActivity = autoclass('org.kivy.android.PythonActivity')
Context = autoclass('android.content.Context')
AudioManager = autoclass('android.media.AudioManager')

API_KEY = "pza_wVLge78Cu4eFAvFN5zai0Krh0xIP1G4W"
API_URL = "https://api.polza.ai/api/v1/chat/completions"

logger_callback = None
status_callback = None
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

def set_volume(percent):
    try:
        activity = PythonActivity.mActivity
        audio = activity.getSystemService(Context.AUDIO_SERVICE)
        max_vol = audio.getStreamMaxVolume(AudioManager.STREAM_MUSIC)
        target = int(max_vol * percent / 100)
        audio.setStreamVolume(AudioManager.STREAM_MUSIC, target, 0)
        log(f"Громкость установлена на {percent}%")
        return True
    except Exception as e:
        log(f"Ошибка громкости: {e}")
        return False

def open_youtube(query):
    try:
        url = f"https://www.youtube.com/results?search_query={query}"
        webbrowser.open(url)
        log(f"Открываю YouTube: {query}")
        return True
    except Exception as e:
        log(f"Ошибка YouTube: {e}")
        return False

def handle_local_command(text):
    if "громкость" in text or "громче" in text or "тише" in text or "прибавь" in text or "убавь" in text:
        import re
        m = re.search(r'(\d+)\s*%', text)
        if m:
            set_volume(int(m.group(1)))
            set_status(f"Громкость {m.group(1)}%")
            return True
        if "громче" in text or "прибавь" in text:
            set_volume(min(100, 70))
            set_status("Сделал громче")
            return True
        if "тише" in text or "убавь" in text:
            set_volume(30)
            set_status("Сделал тише")
            return True
    if "ютуб" in text or "youtube" in text:
        query = text.replace("ютуб", "").replace("youtube", "").replace("включи", "").replace("поищи", "").strip()
        if query:
            open_youtube(query)
            set_status(f"Открыл YouTube: {query}")
            return True
    return False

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
        log("Начинаю запись...")
        set_status("Слушаю...")
        with sr.Microphone() as source:
            r.adjust_for_ambient_noise(source, duration=0.5)
            audio = r.listen(source, timeout=5, phrase_time_limit=5)
        log("Запись завершена. Распознаю...")
        text = r.recognize_google(audio, language="ru-RU").lower()
        log(f"Распознано: {text}")
        if handle_local_command(text):
            say("Готово.")
            return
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
