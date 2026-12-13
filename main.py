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
        layout = BoxLayout(orientation='vertical', padding=10, spacing=10)
        
        self.status_label = Label(text="Домовой готов", font_size='22sp', size_hint=(1, 0.2))
        layout.add_widget(self.status_label)
        
        self.log_label = Label(text="", font_size='12sp', halign='left', valign='top', size_hint=(1, 0.6))
        self.log_label.bind(size=self.log_label.setter('text_size'))
        
        scroll = ScrollView(size_hint=(1, 0.6))
        scroll.add_widget(self.log_label)
        layout.add_widget(scroll)
        
        self.btn = Button(text="Слушать", size_hint=(1, 0.2), font_size='20sp')
        self.btn.bind(on_press=self.start_voice)
        layout.add_widget(self.btn)
        
        voice_app.set_logger(self.add_log)
        return layout

    def add_log(self, text):
        Clock.schedule_once(lambda dt: self._update_log(text))

    def _update_log(self, text):
        self.log_label.text = f"{self.log_label.text}\n{text}"

    def start_voice(self, instance):
        self.status_label.text = "Слушаю..."
        self.btn.disabled = True
        self.log_label.text = ""
        threading.Thread(target=self._listen_and_process, daemon=True).start()

    def _listen_and_process(self):
        voice_app.listen_once(self.update_status)

    def update_status(self, text):
        Clock.schedule_once(lambda dt: self._set_status(text))
        
    def _set_status(self, text):
        self.status_label.text = text
        if "Ответ:" in text or "Ошибка" in text or "Остановлено" in text:
            self.btn.disabled = False

if __name__ == '__main__':
    DomovoyApp().run()
