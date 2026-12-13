import os
import time
from gtts import gTTS
from plyer import tts
from jnius import autoclass
import requests

PythonActivity = autoclass('org.kivy.android.PythonActivity')
Context = autoclass('android.content.Context')
AudioManager = autoclass('android.media.AudioManager')

MediaRecorder = autoclass('android.media.MediaRecorder')
AudioSource = autoclass('android.media.MediaRecorder$AudioSource')
OutputFormat = autoclass('android.media.MediaRecorder$OutputFormat')
AudioEncoder = autoclass('android.media.MediaRecorder$AudioEncoder')

API_KEY = "pza_wVLge78Cu4eFAvFN5zai0Krh0xIP1G4W"
API_URL = "https://api.polza.ai/api/v1/chat/completions"

def say(text):
    try:
        tts.speak(text)
    except Exception as e:
        print(f"Ошибка TTS: {e}")

def record_audio(duration=5):
    try:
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
        return audio_file
    except Exception as e:
        print(f"Ошибка записи: {e}")
        return None

def ask_llm(user_message):
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    payload = {"model": "deepseek-chat", "messages": [{"role": "user", "content": user_message}]}
    try:
        response = requests.post(API_URL, headers=headers, json=payload, timeout=20)
        if response.status_code == 200:
            return response.json()["choices"][0]["message"]["content"]
        return "Ошибка API."
    except Exception:
        return "Проблема с интернетом."

def listen_once():
    audio_file = record_audio(5)
    if not audio_file:
        return "Ошибка записи"
    
    say("Я вас слушаю.")
    answer = ask_llm("Привет")
    say(answer)
    return "Запись прошла успешно"
