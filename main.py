from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.clock import Clock
import threading

# Импортируем наш основной код
import voice_app

class DomovoyApp(App):
    def build(self):
        self.layout = BoxLayout(orientation='vertical', padding=20, spacing=20)
        self.status_label = Label(text="Домовой готов", font_size='18sp', halign='center')
        self.layout.add_widget(self.status_label)
        
        self.btn = Button(text="Слушать", size_hint=(1, 0.3), font_size='20sp')
        self.btn.bind(on_press=self.start_voice)
        self.layout.add_widget(self.btn)
        return self.layout

    def start_voice(self, instance):
        self.status_label.text = "Слушаю..."
        self.btn.disabled = True # Блокируем кнопку, пока идет запись
        
        # Запускаем в отдельном потоке, чтобы не вешать интерфейс
        threading.Thread(target=self._listen_and_process, daemon=True).start()

    def _listen_and_process(self):
        # Вызываем функцию из voice_app
        result_text = voice_app.listen_once()
        
        # Обновляем интерфейс в главном потоке
        Clock.schedule_once(lambda dt: self.update_ui(result_text))

    def update_ui(self, text):
        self.status_label.text = f"Вы сказали: {text}"
        self.btn.disabled = False

if __name__ == '__main__':
    DomovoyApp().run()
