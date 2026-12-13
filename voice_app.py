import os
import time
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

def listen_once(status_cb):
    global status_callback
    status_callback = status_cb
    
    audio_file = record_audio(5)
    if not audio_file:
        set_status("Ошибка записи")
        return
    
    log("Запись прошла успешно. (Распознавание пока не подключено)")
    say("Я вас слушаю.")
    set_status("Запись прошла успешно")
