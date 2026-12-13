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
MUSIC_DIR = os.path.join(os.path.dirname(__file__), "my_music")

if not os.path.exists(MUSIC_DIR):
    os.makedirs(MUSIC_DIR)

r = sr.Recognizer()
chat_history = []
music_process = None
current_volume = 50

# --- Списки радиостанций ---
RADIO_STATIONS = {
    # Башкортостан (Уфа)
    "юлдаш": {"city": "Уфа", "genre": "Фолк", "url": "http://radio.mediacdn.ru/uldash_new.mp3"},
    "спутник": {"city": "Уфа", "genre": "Поп", "url": "http://icecast-vgtrk.cdnvideo.ru/sputnik_mp3_128"},
    "роксана": {"city": "Уфа", "genre": "Фолк", "url": "http://radio.mediacdn.ru/roksana.mp3"},
    "ашкадар": {"city": "Уфа", "genre": "Разговорное", "url": "http://radio.mediacdn.ru/ashkadar.mp3"},
    
    # Москва
    "европа плюс": {"city": "Москва", "genre": "Поп", "url": "http://ep128.hostingradio.ru:8030/ep128"},
    "русское радио": {"city": "Москва", "genre": "Поп", "url": "http://rusradio.hostingradio.ru/rusradio128.mp3"},
    "ретро fm": {"city": "Москва", "genre": "Поп", "url": "https://retro.hostingradio.ru:8043/retro256.mp3"},
    "наше радио": {"city": "Москва", "genre": "Рок", "url": "http://nashe1.hostingradio.ru/nashe-128.mp3"},
    "dfm": {"city": "Москва", "genre": "Электроника", "url": "http://dfm.hostingradio.ru/dfm96.aacp"},
    
    # Питер
    "радио рекорд": {"city": "Питер", "genre": "Электроника", "url": "http://radiorecord.hostingradio.ru/rr_main96.aacp"},
    "радио дача": {"city": "Питер", "genre": "Поп", "url": "http://stream.dacha.fm:8000/;stream.mp3"},
    
    # США
    "npr": {"city": "США", "genre": "Разговорное", "url": "https://npr-ice.streamguys1.com/live.mp3"},
    "classic fm": {"city": "США", "genre": "Классика", "url": "https://media-ssl.musicradio.com/ClassicFMMP3"}
}

# --- Логирование ---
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

# --- Озвучка ---
def say(text):
    try:
        tts.speak(text)
    except Exception as e:
        log(f"Ошибка TTS: {e}")

# --- Управление аудио ---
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

# --- Будильники ---
def load_alarms():
    if os.path.exists(ALARMS_FILE):
        try:
            with open(ALARMS_FILE, 'r') as f:
                return json.load(f)
        except: pass
    return []

def save_alarms(alarms):
    with open(ALARMS_FILE, 'w') as f:
        json.dump(alarms, f)

def add_alarm(hours, minutes, days=None):
    alarms = load_alarms()
    alarms.append({'time': f"{hours:02d}:{minutes:02d}", 'days': days or [], 'triggered': False})
    save_alarms(alarms)
    log(f"Будильник на {hours}:{minutes:02d} установлен.")

# --- Заметки ---
def load_notes():
    if os.path.exists(NOTES_FILE):
        try:
            with open(NOTES_FILE, 'r') as f:
                return json.load(f)
        except: pass
    return []

def save_note(text):
    notes = load_notes()
    notes.append({'text': text, 'date': datetime.now().strftime("%Y-%m-%d %H:%M")})
    with open(NOTES_FILE, 'w') as f:
        json.dump(notes, f)
    log("Заметка сохранена.")

# --- Нейросеть ---
def ask_llm(user_message):
    log(f"Отправка в LLM: {user_message[:50]}...")
    set_status("Думаю...")
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    payload = {"model": "deepseek-chat", "messages": [{"role": "user", "content": user_message}]}
    try:
        response = requests.post(API_URL, headers=headers, json=payload, timeout=20)
        if response.status_code == 200:
            answer = response.json()["choices"][0]["message"]["content"]
            return answer
        return "Ошибка API."
    except Exception as e:
        log(f"Ошибка сети: {e}")
        return "Проблема с интернетом."

# --- Главная функция слушания ---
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
        set_status(f"Вы: {text}")
        
        # 1. Остановка
        if any(w in text for w in ["стоп", "останови", "хватит", "выключи"]):
            stop_audio()
            say("Остановил.")
            set_status("Остановлено.")
            return

        # 2. Громкость
        if "громче" in text:
            set_volume(current_volume + 20)
            say("Громче.")
            return
        if "тише" in text:
            set_volume(current_volume - 20)
            say("Тише.")
            return

        # 3. Радио
        if "радио" in text or "включи" in text:
            for station_name, info in RADIO_STATIONS.items():
                if station_name in text:
                    say(f"Включаю {station_name}")
                    play_audio_url(info['url'])
                    return
            # Если не нашли конкретную станцию, ищем по жанру
            for station_name, info in RADIO_STATIONS.items():
                if info['genre'].lower() in text:
                    say(f"Включаю {station_name}")
                    play_audio_url(info['url'])
                    return
            say("Не знаю такую станцию.")

        # 4. Будильник
        if "будильник" in text:
            match = re.search(r'(\d{1,2})[:.]?\s*(\d{2})', text)
            if match:
                add_alarm(int(match.group(1)), int(match.group(2)))
                say(f"Будильник на {match.group(1)}:{match.group(2)} установлен.")
            else:
                say("Не расслышал время.")
            return

        # 5. Заметки
        if "запиши" in text:
            note_text = text.replace("запиши", "").strip()
            save_note(note_text)
            say("Записал.")
            return

        # 6. Всё остальное — в нейросеть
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
