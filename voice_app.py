import os
import time
from gtts import gTTS
from plyer import tts
from jnius import autoclass, PythonJavaClass, java_method
import requests
import re
from datetime import datetime
from kivy.clock import Clock  # <-- ДОБАВЛЕНО

# --- Настройки Android ---
PythonActivity = autoclass('org.kivy.android.PythonActivity')
Context = autoclass('android.content.Context')
AudioManager = autoclass('android.media.AudioManager')

# --- Нативная запись ---
MediaRecorder = autoclass('android.media.MediaRecorder')
AudioSource = autoclass('android.media.MediaRecorder$AudioSource')
OutputFormat = autoclass('android.media.MediaRecorder$OutputFormat')
AudioEncoder = autoclass('android.media.MediaRecorder$AudioEncoder')

# --- Медиаплеер для радио ---
MediaPlayer = autoclass('android.media.MediaPlayer')

# --- Нативное распознавание ---
Intent = autoclass('android.content.Intent')
RecognizerIntent = autoclass('android.speech.RecognizerIntent')
SpeechRecognizer = autoclass('android.speech.SpeechRecognizer')
Locale = autoclass('java.util.Locale')

# --- API ---
API_KEY = "pza_wVLge78Cu4eFAvFN5zai0Krh0xIP1G4W"
API_URL = "https://api.polza.ai/api/v1/chat/completions"

logger_callback = None
status_callback = None
current_volume = 50
radio_player = None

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

def play_radio(station_name):
    global radio_player
    if radio_player:
        try:
            radio_player.stop()
            radio_player.release()
        except: pass
        radio_player = None
    
    url = RADIO_STATIONS.get(station_name.lower())
    if not url:
        return f"Не знаю радио {station_name}."
    
    try:
        radio_player = MediaPlayer()
        radio_player.setDataSource(url)
        radio_player.prepare()
        radio_player.start()
        log(f"Играет: {station_name}")
        return f"Включаю {station_name}."
    except Exception as e:
        log(f"Ошибка радио: {e}")
        return "Не удалось включить радио."

def stop_radio():
    global radio_player
    if radio_player:
        try:
            radio_player.stop()
            radio_player.release()
        except: pass
        radio_player = None
        log("Радио остановлено.")
        return "Радио выключено."
    return "Радио не играет."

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
        for station_name in RADIO_STATIONS.keys():
            if station_name in text_lower:
                return play_radio(station_name)
        return "Не понял, какое радио включить."
    
    if "выключи радио" in text_lower or "стоп радио" in text_lower:
        return stop_radio()
    
    # --- Если команда не распознана, отправляем в LLM ---
    return ask_llm(text)

# --- Callback для распознавания ---
class SpeechListener(PythonJavaClass):
    __javainterfaces__ = ['android/speech/RecognitionListener']
    __javacontext__ = 'app'

    def __init__(self, callback):
        super().__init__()
        self.callback = callback

    @java_method('(Landroid/os/Bundle;)V')
    def onReadyForSpeech(self, params):
        log("Готов слушать...")

    @java_method('()V')
    def onBeginningOfSpeech(self):
        log("Слышу голос...")

    @java_method('(F)V')
    def onRmsChanged(self, rmsdB):
        pass

    @java_method('([B)V')
    def onBufferReceived(self, buffer):
        pass

    @java_method('()V')
    def onEndOfSpeech(self):
        log("Речь закончилась.")

    @java_method('(I)V')
    def onError(self, error):
        log(f"Ошибка распознавания: {error}")
        self.callback("")

    @java_method('(Landroid/os/Bundle;)V')
    def onResults(self, results):
        try:
            matches = results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
            if matches and matches.size() > 0:
                text = matches.get(0)
                log(f"Распознано: {text}")
                self.callback(text)
            else:
                self.callback("")
        except Exception as e:
            log(f"Ошибка получения результатов: {e}")
            self.callback("")

    @java_method('(Landroid/os/Bundle;)V')
    def onPartialResults(self, partialResults):
        pass

    @java_method('(Landroid/os/Bundle;)V')
    def onEvent(self, eventType, params):
        pass

def listen_once(status_cb):
    global status_callback
    status_callback = status_cb
    
    try:
        log("Запускаю распознавание...")
        set_status("Слушаю...")
        
        # --- ВАЖНО: Запускаем SpeechRecognizer в ГЛАВНОМ потоке через Clock ---
        def start_recognizer(dt):
            try:
                activity = PythonActivity.mActivity
                recognizer = SpeechRecognizer.createSpeechRecognizer(activity)
                
                listener = SpeechListener(lambda text: _handle_result(text))
                recognizer.setRecognitionListener(listener)
                
                intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
                intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, Locale("ru", "RU"))
                intent.putExtra(RecognizerIntent.EXTRA_PROMPT, "Говорите...")
                
                recognizer.startListening(intent)
                log("Слушаю... (ожидание речи)")
            except Exception as e:
                log(f"Ошибка запуска распознавания: {e}")
                set_status("Ошибка распознавания")
        
        # Перебрасываем запуск в главный поток
        Clock.schedule_once(start_recognizer, 0)
        
        # Ждем результата (максимум 10 секунд)
        time.sleep(10)
        
    except Exception as e:
        log(f"Ошибка распознавания: {e}")
        set_status("Ошибка распознавания")

def _handle_result(text):
    if not text:
        set_status("Не понял.")
        return
    
    response = process_command(text)
    say(response)
    set_status(f"Ответ: {response}")
