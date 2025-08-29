import os
import json
import string
import time
import cv2
import speech_recognition as sr
from PIL import Image as PILImage, ImageSequence

from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.image import Image
from kivy.clock import Clock
from kivy.graphics.texture import Texture

# ---------- Constants ----------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IMAGES_FOLDER = os.path.join(BASE_DIR, "sign_images")
LETTER_FOLDER = os.path.join(BASE_DIR, "letter_images")
USERS_FILE = os.path.join(BASE_DIR, "users.json")
HISTORY_FILE = os.path.join(BASE_DIR, "history.json")

def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, 'r') as f:
            return json.load(f)
    return []

def save_history(history):
    with open(HISTORY_FILE, 'w') as f:
        json.dump(history, f, indent=4)

def log_history_entry(text):
    history = load_history()
    history.append({"text": text, "timestamp": time.ctime()})
    save_history(history)


media_map = {
    os.path.splitext(fname)[0].lower(): os.path.join(IMAGES_FOLDER, fname)
    for fname in os.listdir(IMAGES_FOLDER)
    if fname.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.mp4'))
}

letter_map = {
    os.path.splitext(fname)[0].lower(): os.path.join(LETTER_FOLDER, fname)
    for fname in os.listdir(LETTER_FOLDER)
    if fname.split('.')[0].isalpha() and len(fname.split('.')[0]) == 1
} if os.path.isdir(LETTER_FOLDER) else {}

# ---------- User Auth ----------
def load_users():
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_users(users):
    with open(USERS_FILE, 'w') as f:
        json.dump(users, f, indent=4)

# ---------- Screens ----------
class LoginScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation='vertical')
        self.message = Label(text="🔐 Login", font_size=20)
        self.username = TextInput(hint_text="Username", multiline=False)
        self.password = TextInput(hint_text="Password", multiline=False, password=True)
        login_btn = Button(text="Login", on_press=self.login)  # This line requires login() function
        reg_btn = Button(text="Register", on_press=self.go_register)

        layout.add_widget(self.message)
        layout.add_widget(self.username)
        layout.add_widget(self.password)
        layout.add_widget(login_btn)
        layout.add_widget(reg_btn)
        self.add_widget(layout)

    def login(self, _):
        users = load_users()
        name = self.username.text.strip()
        pwd = self.password.text.strip()
        if name in users and users[name] == pwd:
            self.manager.current = 'translator'
        else:
            self.message.text = "❌ Invalid credentials"

    def go_register(self, instance):
        self.manager.current = 'register'


class RegisterScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation='vertical')
        self.message = Label(text="📝 Register", font_size=20)
        self.username = TextInput(hint_text="Username", multiline=False)
        self.password = TextInput(hint_text="Password", multiline=False, password=True)
        reg_btn = Button(text="Register", on_press=self.register)
        back_btn = Button(text="Back to Login", on_press=self.go_login)

        layout.add_widget(self.message)
        layout.add_widget(self.username)
        layout.add_widget(self.password)
        layout.add_widget(reg_btn)
        layout.add_widget(back_btn)
        self.add_widget(layout)

    def register(self, _):
        users = load_users()
        name = self.username.text.strip()
        pwd = self.password.text.strip()
        if name in users:
            self.message.text = "⚠️ User already exists"
        elif not name or not pwd:
            self.message.text = "❗ Fill all fields"
        else:
            users[name] = pwd
            save_users(users)
            self.message.text = "✅ Registered! Go to Login"
            self.manager.current = 'login'

    def go_login(self, instance):
        self.manager.current = 'login'


class TranslatorScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.layout = BoxLayout(orientation='vertical')
        self.text_label = Label(text="🎤 Speak something...", font_size=18, size_hint=(1, 0.1))
        self.image_display = Image(size_hint=(1, 0.7))
        self.listen_button = Button(text="🎙️ Start Listening", size_hint=(1, 0.2))
        self.listen_button.bind(on_press=self.listen_and_translate)

        self.layout.add_widget(self.text_label)
        self.layout.add_widget(self.image_display)
        self.layout.add_widget(self.listen_button)
        self.add_widget(self.layout)

        self.queue = []

    def update_text(self, msg):
        self.text_label.text = msg

    def listen_and_translate(self, _):
        Clock.schedule_once(lambda dt: self.recognize_and_prepare(), 0)

    def recognize_and_prepare(self):
        recognizer = sr.Recognizer()
        try:
            with sr.Microphone() as mic:
                self.update_text("🎧 Listening...")
                recognizer.adjust_for_ambient_noise(mic, duration=1)
                audio = recognizer.listen(mic, timeout=5)
                self.update_text("🧠 Recognizing...")
                text = recognizer.recognize_google(audio, language='en-IN').lower()
                self.update_text(f"🗣️ You said: {text}")
                self.queue = self.prepare_queue(text)
                Clock.schedule_once(lambda dt: self.display_next())
        except sr.WaitTimeoutError:
            self.update_text("⌛ No speech detected.")
        except sr.UnknownValueError:
            self.update_text("🤷 Couldn't understand.")
        except sr.RequestError:
            self.update_text("🌐 Internet error.")
        except Exception as e:
            self.update_text(f"❌ Error: {str(e)}")

    def prepare_queue(self, text):
        queue = []
        for word in text.split():
            clean = word.strip(string.punctuation).lower()
            media = media_map.get(clean)
            if media:
                queue.append(('media', media))
            else:
                for ch in clean:
                    if ch.isalpha():
                        img = letter_map.get(ch)
                        if img:
                            queue.append(('image', img))
        queue.reverse()                    
        return queue

    def display_next(self, *args):
        if not self.queue:
            self.update_text("✅ Done.")
            return

        typ, path = self.queue.pop(0)
        ext = os.path.splitext(path)[1].lower()

        if ext == '.mp4':
            self.play_video(path)
        elif ext == '.gif':
            self.play_gif(path, duration=3)
        else:
            self.show_image(path, duration=1.5)

    def show_image(self, path, duration=1.5):
        img = PILImage.open(path).resize((600, 600))
        tex = self.pil_to_texture(img)
        self.image_display.texture = tex
        Clock.schedule_once(self.display_next, duration)

    def play_gif(self, path, duration=3):
        gif = PILImage.open(path)
        frames = [self.pil_to_texture(frame.copy().resize((400, 400)))
                  for frame in ImageSequence.Iterator(gif)]
        start = time.time()

        def animate(i=0):
            if time.time() - start < duration:
                self.image_display.texture = frames[i]
                Clock.schedule_once(lambda dt: animate((i + 1) % len(frames)), 0.1)
            else:
                self.display_next()

        animate()

    def play_video(self, path):
        cap = cv2.VideoCapture(path)

        def update(dt):
            ret, frame = cap.read()
            if not ret:
                cap.release()
                self.display_next()
                return

            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            tex = Texture.create(size=(frame.shape[1], frame.shape[0]), colorfmt='rgb')
            frame = cv2.flip(frame, 0)  # Fix upside-down issue
            
            tex.blit_buffer(frame.tobytes(), colorfmt='rgb', bufferfmt='ubyte')
            self.image_display.texture = tex

        Clock.schedule_interval(update, 1/30)

    def pil_to_texture(self, pil_img):
        pil_img = pil_img.convert('RGB')
        tex = Texture.create(size=pil_img.size)
        tex.blit_buffer(pil_img.tobytes(), colorfmt='rgb', bufferfmt='ubyte')
        tex.flip_vertical()
        return tex

# ---------- Main App ----------
class SignApp(App):
    def build(self):
        sm = ScreenManager()
        sm.add_widget(LoginScreen(name='login'))
        sm.add_widget(RegisterScreen(name='register'))
        sm.add_widget(TranslatorScreen(name='translator'))
        return sm

if __name__ == '__main__':
    SignApp().run()
