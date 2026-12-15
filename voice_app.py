import os
import json
import time
import re
import webbrowser
from datetime import datetime, timedelta
from gtts import gTTS
from plyer import tts
import requests

from kivy.utils import platform

if platform == "android":
    from jnius import autoclass
    PythonActivity = autoclass('org.kivy.android.PythonActivity')
    Context = autoclass('android.content.Context')
    AudioManager = autoclass('android.media.AudioManager')
    MediaPlayer = autoclass('android.media.MediaPlayer')
    MediaRecorder = autoclass('android.media.MediaRecorder')
    AudioSource = autoclass('android.media.MediaRecorder$AudioSource')
    Intent = autoclass('android.content.Intent')
    RecognizerIntent = autoclass('android.speech.RecognizerIntent')
    Activity = autoclass('android.app.Activity')
    Uri = autoclass('android.net.Uri')
else:
    PythonActivity = None
    Context = None
    AudioManager = None
    MediaPlayer = None
    MediaRecorder = None
    AudioSource = None
    Intent = None
    RecognizerIntent = None
    Activity = None
    Uri = None

API_KEY = "pza_wVLge78Cu4eFAvFN5zai0Krh0xIP1G4W"
API_URL = "https://api.polza.ai/api/v1/chat/completions"

logger_callback = None
status_callback = None
player = None

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
NOTES_FILE = os.path.join(BASE_DIR, "notes.json")
REMINDERS_FILE = os.path.join(BASE_DIR, "reminders.json")
ALARMS_FILE = os.path.join(BASE_DIR, "alarms.json")
MUSIC_FILE = os.path.join(BASE_DIR, "music.json")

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

def load_json(path, default):
    try:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception as e:
        log(f"Ошибка чтения {path}: {e}")
    return default

def save_json(path, data):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        log(f"Ошибка записи {path}: {e}")

def set_volume(percent):
    if platform != "android":
        return False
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

def stop_music():
    global player
    if platform != "android":
        return
    try:
        if player is not None:
            player.stop()
            player.release()
            player = None
            log("Музыка остановлена")
    except Exception as e:
        log(f"Ошибка остановки: {e}")

def play_local_file(path):
    global player
    if platform != "android":
        return False
    try:
        stop_music()
        player = MediaPlayer()
        player.setDataSource(path)
        player.prepare()
        player.start()
        log(f"Играет: {path}")
        return True
    except Exception as e:
        log(f"Ошибка воспроизведения: {e}")
        return False

def save_music_by_query(query):
    music_list = load_json(MUSIC_FILE, [])
    entry = {
        "query": query,
        "url": f"https://www.youtube.com/results?search_query={query}",
        "time": datetime.now().strftime("%Y-%m-%d %H:%M")
    }
    music_list.append(entry)
    save_json(MUSIC_FILE, music_list)
    log(f"Сохранено в музыку: {query}")
    return True

def play_saved_music():
    music_list = load_json(MUSIC_FILE, [])
    if not music_list:
        return "Сохранённой музыки нет."
    for entry in music_list:
        path = entry.get("path")
        if path and os.path.exists(path):
            play_local_file(path)
            return f"Играю: {entry.get('query')}"
    webbrowser.open(music_list[0]["url"])
    return f"Открываю: {music_list[0]['query']}"

def add_note(text):
    notes = load_json(NOTES_FILE, [])
    notes.append({"time": datetime.now().strftime("%Y-%m-%d %H:%M"), "text": text})
    save_json(NOTES_FILE, notes)
    log(f"Заметка сохранена: {text}")
    return True

def read_notes():
    notes = load_json(NOTES_FILE, [])
    if not notes:
        return "Блокнот пуст."
    return "\n".join(f"- {n['text']} ({n['time']})" for n in notes)

def find_note(query):
    notes = load_json(NOTES_FILE, [])
    found = [n for n in notes if query.lower() in n["text"].lower()]
    if not found:
        return "Ничего не найдено."
    return "\n".join(f"- {n['text']} ({n['time']})" for n in found)

def parse_time_phrase(text):
    m = re.search(r'(\d{1,2})[:\.](\d{2})', text)
    if m:
        return f"{int(m.group(1)):02d}:{int(m.group(2)):02d}"
    m = re.search(r'на (\d{1,2})', text)
    if m:
        return f"{int(m.group(1)):02d}:00"
    return None

def add_alarm(time_str):
    alarms = load_json(ALARMS_FILE, [])
    alarms.append({"time": time_str, "active": True})
    save_json(ALARMS_FILE, alarms)
    log(f"Будильник установлен на {time_str}")
    return True

def add_reminder(text, minutes):
    reminders = load_json(REMINDERS_FILE, [])
    trigger = (datetime.now() + timedelta(minutes=minutes)).strftime("%Y-%m-%d %H:%M")
    reminders.append({"text": text, "trigger": trigger, "done": False})
    save_json(REMINDERS_FILE, reminders)
    log(f"Напоминание на {trigger}: {text}")
    return True

def handle_local_command(text):
    if any(w in text for w in ["громкость", "громче", "тише", "прибавь", "убавь"]):
        m = re.search(r'(\d+)\s*%', text)
        if m:
            set_volume(int(m.group(1)))
            set_status(f"Громкость {m.group(1)}%")
            return True
        if "громче" in text or "прибавь" in text:
            set_volume(70)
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

    if "сохрани" in text and ("музыку" in text or "песню" in text or "трек" in text):
        query = text.replace("сохрани", "").replace("эту", "").replace("музыку", "").replace("песню", "").replace("трек", "").strip()
        if not query:
            query = "последний трек"
        save_music_by_query(query)
        set_status(f"Сохранил: {query}")
        return True

    if ("воспроизведи" in text or "включи" in text) and ("сохранённую" in text or "сохраненную" in text or "мою музыку" in text):
        result = play_saved_music()
        set_status(result)
        return True

    if "выключи музыку" in text or "стоп музыка" in text:
        stop_music()
        set_status("Музыка выключена")
        return True

    if "запиши" in text and "напомни" not in text:
        note = text.replace("запиши", "").replace("что", "").strip()
        if note:
            add_note(note)
            set_status(f"Записал: {note}")
            return True

    if "что в блокноте" in text or "прочитай блокнот" in text:
        set_status(read_notes())
        return True

    if "найди заметку" in text:
        q = text.replace("найди заметку", "").replace("про", "").strip()
        set_status(find_note(q))
        return True

    if "будильник" in text:
        t = parse_time_phrase(text)
        if t:
            add_alarm(t)
            set_status(f"Будильник на {t}")
            return True

    if "напомни" in text:
        m = re.search(r'через (\d+)\s*(минут|час)', text)
        if m:
            val = int(m.group(1))
            mins = val if "минут" in m.group(2) else val * 60
            task = text.replace(m.group(0), "").replace("напомни", "").replace("через", "").strip()
            add_reminder(task, mins)
            set_status(f"Напомню через {mins} мин: {task}")
            return True

    return False

def check_timers():
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    reminders = load_json(REMINDERS_FILE, [])
    changed = False
    for rem in reminders:
        if not rem.get("done") and rem.get("trigger") == now:
            say(f"Напоминание: {rem['text']}")
            rem["done"] = True
            changed = True
    if changed:
        save_json(REMINDERS_FILE, reminders)

    alarms = load_json(ALARMS_FILE, [])
    now_hm = datetime.now().strftime("%H:%M")
    for al in alarms:
        if al.get("active") and al.get("time") == now_hm:
            say("Доброе утро! Пора вставать.")
            al["active"] = False
    save_json(ALARMS_FILE, alarms)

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
    if platform != "android":
        set_status("Только для Android")
        return
    try:
        log("Запускаю распознавание...")
        set_status("Слушаю...")
        activity = PythonActivity.mActivity
        intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "ru-RU")
        intent.putExtra(RecognizerIntent.EXTRA_PROMPT, "Говорите...")
        activity.startActivityForResult(intent, 1001)
        log("Ожидаю результат распознавания...")
        set_status("Ожидаю результат...")
    except Exception as e:
        log(f"Ошибка запуска распознавания: {e}")
        set_status("Ошибка.")
