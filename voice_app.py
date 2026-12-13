import os
import time
import json
import re
import threading
from datetime import datetime, timedelta
from gtts import gTTS
from plyer import tts
from jnius import autoclass, PythonJavaClass, java_method
import requests

# --- Настройки Android ---
PythonActivity = autoclass('org.kivy.android.PythonActivity')
Context = autoclass('android.content.Context')
AudioManager = autoclass('android.media.AudioManager')

# --- Для нативной записи звука ---
MediaRecorder = autoclass('android.media.MediaRecorder')
AudioSource = autoclass('android.media.MediaRecorder$AudioSource')
OutputFormat = autoclass('android.media.MediaRecorder$OutputFormat')
AudioEncoder = autoclass('android.media.MediaRecorder$AudioEncoder')

# --- API ---
API_KEY = "pza_wVLge78Cu4eFAvFN5zai0Krh0xIP1G4W"
API_URL = "https://api.polza.ai/api/v1/chat/completions"

# --- Файлы ---
ALARMS_FILE = 'alarms.json'
REMINDERS_FILE = 'reminders.json'
NOTES_DIR = 'notes'

reminders = []
alarms = []
current_volume = 50
last_llm_answer = ""

STOP_WORDS = ["стоп", "останови", "остановись", "хватит", "выключи", "замолчи", "тихо", "прекрати", "стой"]

# Загрузка данных
if os.path.exists(ALARMS_FILE):
    try:
        with open(ALARMS_FILE, 'r', encoding='utf-8') as f: alarms = json.load(f)
    except: pass
if os.path.exists(REMINDERS_FILE):
    try:
        with open(REMINDERS_FILE, 'r', encoding='utf-8') as f: reminders = json.load(f)
    except: pass

def save_data():
    with open(ALARMS_FILE, 'w', encoding='utf-8') as f: json.dump(alarms, f, ensure_ascii=False)
    with open(REMINDERS_FILE, 'w', encoding='utf-8') as f: json.dump(reminders, f, ensure_ascii=False)

def say(text):
    """Озвучка через нативный Android TTS"""
    try:
        tts.speak(text)
    except Exception as e:
        print(f"Ошибка TTS: {e}")

def set_volume(level):
    """Управление громкостью"""
    global current_volume
    current_volume = max(0, min(100, level))
    try:
        activity = PythonActivity.mActivity
        audio_manager = activity.getSystemService(Context.AUDIO_SERVICE)
        max_vol = audio_manager.getStreamMaxVolume(AudioManager.STREAM_MUSIC)
        new_vol = int(max_vol * (current_volume / 100.0))
        audio_manager.setStreamVolume(AudioManager.STREAM_MUSIC, new_vol, 0)
    except Exception as e:
        print(f"Ошибка громкости: {e}")

def ask_llm(user_message):
    global last_llm_answer
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    payload = {"model": "deepseek-chat", "messages": [{"role": "user", "content": user_message}]}
    try:
        response = requests.post(API_URL, headers=headers, json=payload, timeout=20)
        if response.status_code == 200:
            answer = response.json()["choices"][0]["message"]["content"]
            last_llm_answer = answer
            return answer
        return "Ошибка API."
    except Exception:
        return "Проблема с интернетом."

def save_note(text):
    if not os.path.exists(NOTES_DIR): os.makedirs(NOTES_DIR)
    filename = os.path.join(NOTES_DIR, f"note_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.txt")
    with open(filename, 'w', encoding='utf-8') as f: f.write(text)

def background_monitor():
    """Фоновый монитор будильников"""
    global alarms, reminders
    while True:
        now = datetime.now()
        current_time_str = now.strftime("%H:%M")
        
        for alarm in alarms[:]:
            if alarm.get('time') == current_time_str and not alarm.get('triggered_today'):
                say("Доброе утро! Пора вставать.")
                alarm['triggered_today'] = True
                
        if now.hour == 0 and now.minute == 0:
            for alarm in alarms: alarm['triggered_today'] = False
            save_data()
            
        for rem in reminders[:]:
            rem_time = datetime.fromisoformat(rem['time'])
            if now >= rem_time and not rem.get('done', False):
                say(f"Напоминаю: {rem['text']}")
                rem['done'] = True
                save_data()
        time.sleep(10)

def record_audio(duration=5):
    """Запись звука через нативный Android MediaRecorder"""
    try:
        # Получаем путь к файлу в кэше приложения
        context = PythonActivity.mActivity
        cache_dir = context.getCacheDir().getAbsolutePath()
        audio_file = os.path.join(cache_dir, "record.3gp")
        
        # Создаем MediaRecorder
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
        
        return audio_file
    except Exception as e:
        print(f"Ошибка записи: {e}")
        return None

def listen_once():
    """Записывает 5 секунд и возвращает текст (пока заглушка, потом подключим распознавание)"""
    # Пока просто записываем и возвращаем сообщение
    # В следующем шаге мы подключим распознавание через SpeechRecognizer или API
    audio_file = record_audio(5)
    if audio_file:
        return "Запись прошла успешно"
    else:
        return "Ошибка записи"

# Этот цикл запускается из main.py при нажатии кнопки
def main_loop():
    threading.Thread(target=background_monitor, daemon=True).start()
    
    while True:
        try:
            text = listen_once()
            if not text or "Ошибка" in text: 
                time.sleep(1)
                continue
            
            print(f"Вы: {text}")
            
            if any(w in text for w in STOP_WORDS):
                say("Остановил.")
                continue
            
            if "громче" in text:
                set_volume(current_volume + 20)
                say("Громче.")
                continue
            if "тише" in text:
                set_volume(current_volume - 20)
                say("Тише.")
                continue
                
            if "домовой" in text:
                say("Да, я слушаю.")
                continue
                
            if "запиши" in text or "запомни" in text:
                note_text = text.replace("запиши", "").replace("запомни", "").strip()
                save_note(note_text)
                say("Записал в блокнот.")
                continue
                
            say(ask_llm(text))
            
        except Exception as e:
            print(f"Ошибка в цикле: {e}")
            time.sleep(2)
