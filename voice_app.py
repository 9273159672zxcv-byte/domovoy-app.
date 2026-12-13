import os
import time
import threading
import requests
from plyer import tts
from jnius import autoclass, PythonJavaClass, java_method

# Android классы для нативного распознавания
PythonActivity = autoclass('org.kivy.android.PythonActivity')
SpeechRecognizer = autoclass('android.speech.SpeechRecognizer')
RecognizerIntent = autoclass('android.speech.RecognizerIntent')
Intent = autoclass('android.content.Intent')

API_KEY = "pza_wVLge78Cu4eFAvFN5zai0Krh0xIP1G4W"
API_URL = "https://api.polza.ai/api/v1/chat/completions"

logger_callback = None
status_callback = None
_activity = None
_recognizer = None
_listener = None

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
        log(f"Ошибка API: статус {response.status_code}")
        return "Ошибка API."
    except Exception as e:
        log(f"Ошибка сети: {e}")
        return "Проблема с интернетом."

# --- Класс для нативного слушания ---
class RecognitionListener(PythonJavaClass):
    __javainterfaces__ = ['android/speech/RecognitionListener']
    __javacontext__ = 'app'

    def __init__(self, on_result, on_error):
        super().__init__()
        self.on_result = on_result
        self.on_error = on_error

    @java_method('(Landroid/os/Bundle;)V')
    def onReadyForSpeech(self, params):
        log("Готов слушать...")

    @java_method('()V')
    def onBeginningOfSpeech(self):
        log("Речь пошла...")

    @java_method('(F)V')
    def onRmsChanged(self, rmsdB):
        pass

    @java_method('([B)V')
    def onBufferReceived(self, buffer):
        pass

    @java_method('()V')
    def onEndOfSpeech(self):
        log("Конец речи, распознаю...")

    @java_method('(I)V')
    def onError(self, error):
        log(f"Ошибка распознавания: {error}")
        self.on_error(error)

    @java_method('(Landroid/os/Bundle;)V')
    def onResults(self, results):
        try:
            matches = results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
            if matches and matches.size() > 0:
                self.on_result(matches.get(0))
            else:
                self.on_error(-1)
        except Exception as e:
            log(f"Ошибка извлечения результатов: {e}")
            self.on_error(-1)

    @java_method('(Landroid/os/Bundle;)V')
    def onPartialResults(self, partialResults):
        pass

    @java_method('(Landroid/os/Bundle;)V')
    def onEvent(self, eventType, params):
        pass

def listen_once(status_cb):
    global status_callback, _activity, _recognizer, _listener
    status_callback = status_cb

    try:
        log("Инициализация распознавания...")
        set_status("Слушаю...")

        _activity = PythonActivity.mActivity

        if _recognizer is None:
            _recognizer = SpeechRecognizer.createSpeechRecognizer(_activity)

        def on_result(text):
            log(f"Распознано: {text}")
            set_status(f"Распознано: {text}")
            answer = ask_llm(text)
            say(answer)
            set_status(f"Ответ: {answer}")

        def on_error(code):
            if code == 6:  # SPEECH_TIMEOUT
                set_status("Не услышал.")
            elif code == 7:  # NO_MATCH
                set_status("Не понял.")
            else:
                set_status(f"Ошибка распознавания ({code}).")

        _listener = RecognitionListener(on_result, on_error)
        _recognizer.setRecognitionListener(_listener)

        intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "ru-RU")
        intent.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1)
        intent.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, False)

        _recognizer.startListening(intent)
        log("Слушаю...")

    except Exception as e:
        log(f"Ошибка: {e}")
        set_status(f"Ошибка: {e}")
