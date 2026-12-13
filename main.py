from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.clock import Clock
import threading
import voice_app

class DomovoyApp(App):
    def build(self):
        self.root_layout = BoxLayout(orientation='vertical', padding=10, spacing=10)
        
        self.status_label = Label(
            text="Домовой готов к работе", 
            font_size='22sp', 
            halign='center', 
            size_hint=(1, 0.3)
        )
        self.root_layout.add_widget(self.status_label)
        
        self.log_label = Label(
            text="", 
            font_size='12sp', 
            halign='left', 
            valign='top', 
            size_hint=(1, 0.4)
        )
        self.log_label.bind(size=self.log_label.setter('text_size'))
        
        scroll = ScrollView(size_hint=(1, 0.4))
        scroll.add_widget(self.log_label)
        self.root_layout.add_widget(scroll)
        
        self.btn = Button(text="Слушать", size_hint=(1, 0.2), font_size='20sp')
        self.btn.bind(on_press=self.start_voice)
        self.root_layout.add_widget(self.btn)
        
        voice_app.set_logger(self.add_log)
        return self.root_layout

    def add_log(self, text):
        Clock.schedule_once(lambda dt: self._update_log(text))

    def _update_log(self, text):
        self.log_label.text = f"{self.log_label.text}\n{text}"

    def start_voice(self, instance):
        self.status_label.text = "Слушаю..."
        self.btn.disabled = True
        self.log_label.text = ""
        
        # Разблокировка кнопки через 15 секунд на случай сбоя
        Clock.schedule_once(lambda dt: self._unlock(), 15)
        
        # Запуск в отдельном потоке, чтобы не вешать интерфейс
        threading.Thread(target=lambda: voice_app.listen_once(self.update_status), daemon=True).start()

    def _unlock(self):
        self.btn.disabled = False

    def update_status(self, text):
        Clock.schedule_once(lambda dt: self._set_status(text))
        
    def _set_status(self, text):
        self.status_label.text = text
        if text.startswith("Ответ:") or text.startswith("Ошибка") or text.startswith("Не "):
            self.btn.disabled = False

if __name__ == '__main__':
    DomovoyApp().run()
