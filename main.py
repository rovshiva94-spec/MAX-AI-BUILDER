# -*- coding: utf-8 -*-
"""
MAX AI - Android assistant starter app
Built with Kivy. Android actions are user-triggered and use normal intents.
"""
import os, json, threading, urllib.request, urllib.error, webbrowser
from urllib.parse import quote
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.animation import Animation
from kivy.graphics import Color, Ellipse, Line
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.utils import platform

APP_NAME = "MAX AI"
DEFAULT_MODEL = "gemini-2.5-flash"

def android_open_url(url):
    if platform == "android":
        try:
            from jnius import autoclass
            PythonActivity = autoclass('org.kivy.android.PythonActivity')
            Intent = autoclass('android.content.Intent')
            Uri = autoclass('android.net.Uri')
            intent = Intent(Intent.ACTION_VIEW, Uri.parse(url))
            PythonActivity.mActivity.startActivity(intent)
            return True
        except Exception as e:
            print("Android intent error:", e)
    try:
        webbrowser.open(url)
        return True
    except Exception:
        return False

def android_open_app(package_name):
    if platform == "android":
        try:
            from jnius import autoclass
            PythonActivity = autoclass('org.kivy.android.PythonActivity')
            pm = PythonActivity.mActivity.getPackageManager()
            intent = pm.getLaunchIntentForPackage(package_name)
            if intent is None:
                return False, "यह ऐप फोन में इंस्टॉल नहीं है।"
            PythonActivity.mActivity.startActivity(intent)
            return True, "ऐप खोलने का अनुरोध भेज दिया गया।"
        except Exception as e:
            return False, str(e)
    return False, "यह सुविधा Android फोन पर उपलब्ध है।"

class HoloOrb(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", size_hint_y=None, height=dp(190), **kwargs)
        with self.canvas.before:
            Color(0.02, 0.08, 0.16, 1)
            self.bg = Ellipse(pos=(0,0), size=(1,1))
        with self.canvas:
            Color(0.05, 0.75, 1, .18)
            self.outer = Ellipse(size=(dp(128), dp(128)))
            Color(0.12, 0.65, 1, .55)
            self.inner = Ellipse(size=(dp(86), dp(86)))
            Color(0.55, 0.9, 1, .9)
            self.core = Ellipse(size=(dp(34), dp(34)))
            Color(0.2, 0.85, 1, .8)
            self.ring = Line(circle=(0,0,dp(67)), width=1.4)
        self.bind(pos=self.redraw, size=self.redraw)
        self.phase = 0
        Clock.schedule_interval(self.animate, 1/30)

    def redraw(self, *args):
        cx, cy = self.center
        self.outer.pos = (cx-dp(64), cy-dp(64))
        self.inner.pos = (cx-dp(43), cy-dp(43))
        self.core.pos = (cx-dp(17), cy-dp(17))
        self.ring.circle = (cx, cy, dp(67))
        self.bg.pos = self.pos
        self.bg.size = self.size

    def animate(self, dt):
        self.phase += dt
        pulse = 1 + 0.045 * (1 + __import__('math').sin(self.phase*2.2))
        cx, cy = self.center
        r = dp(64)*pulse
        self.outer.size = (r*2, r*2)
        self.outer.pos = (cx-r, cy-r)
        self.redraw()

class MaxApp(App):
    def build(self):
        self.title = APP_NAME
        Window.clearcolor = (0.025, 0.04, 0.075, 1)
        self.config_path = os.path.join(self.user_data_dir, "max_settings.json")
        self.settings = self.load_settings()
        self.history = []
        self.root_box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
        self.header = Label(text="[b]MAX AI[/b]  [color=45d9ff]PERSONAL ASSISTANT[/color]",
                            markup=True, size_hint_y=None, height=dp(42), font_size="20sp")
        self.root_box.add_widget(self.header)
        self.orb = HoloOrb()
        self.root_box.add_widget(self.orb)
        self.status = Label(text="नमस्ते! मैं MAX हूँ। आज क्या मदद करूँ?",
                            size_hint_y=None, height=dp(35), color=(.72,.88,1,1))
        self.root_box.add_widget(self.status)

        self.chat_scroll = ScrollView(size_hint=(1,1), bar_width=dp(4))
        self.chat_area = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(7), padding=dp(5))
        self.chat_area.bind(minimum_height=self.chat_area.setter("height"))
        self.chat_scroll.add_widget(self.chat_area)
        self.root_box.add_widget(self.chat_scroll)

        self.entry = TextInput(hint_text="MAX से कुछ पूछें...", multiline=True,
                               size_hint_y=None, height=dp(54), padding=dp(10),
                               background_color=(.07,.11,.18,1), foreground_color=(1,1,1,1),
                               cursor_color=(.2,.8,1,1))
        self.root_box.add_widget(self.entry)
        sendrow = GridLayout(cols=2, size_hint_y=None, height=dp(48), spacing=dp(8))
        sendrow.add_widget(self.make_button("भेजें  ➤", self.send_message))
        sendrow.add_widget(self.make_button("🎙 Voice", self.voice_input))
        self.root_box.add_widget(sendrow)

        actions = GridLayout(cols=3, size_hint_y=None, height=dp(88), spacing=dp(7))
        actions.add_widget(self.make_button("YouTube", self.youtube))
        actions.add_widget(self.make_button("Chrome", lambda *_: self.open_package("com.android.chrome")))
        actions.add_widget(self.make_button("Camera", self.camera_info))
        actions.add_widget(self.make_button("Coding Mode", self.coding_mode))
        actions.add_widget(self.make_button("Website Builder", self.website_mode))
        actions.add_widget(self.make_button("Settings", self.settings_popup))
        self.root_box.add_widget(actions)
        self.add_message("MAX", "मैं तैयार हूँ। मैं ऐप खोलने, YouTube खोजने, सवालों के जवाब देने और कोड/वेबसाइट ड्राफ्ट बनाने में मदद कर सकता हूँ।")
        return self.root_box

    def make_button(self, text, callback):
        b = Button(text=text, background_normal="", background_color=(.05,.25,.42,1),
                   color=(.9,.97,1,1), font_size="14sp")
        b.bind(on_release=callback)
        return b

    def add_message(self, who, msg):
        label = Label(text=f"[b]{who}:[/b] {msg}", markup=True, size_hint_y=None,
                      halign="left", valign="top", color=(.88,.94,1,1), font_size="14sp")
        label.bind(width=lambda inst, w: setattr(inst, "text_size", (w-dp(12), None)))
        label.bind(texture_size=lambda inst, size: setattr(inst, "height", size[1]+dp(12)))
        self.chat_area.add_widget(label)
        Clock.schedule_once(lambda dt: setattr(self.chat_scroll, "scroll_y", 0), .1)

    def load_settings(self):
        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {"gemini_api_key":"", "model":DEFAULT_MODEL, "voice":True}

    def save_settings(self):
        os.makedirs(self.user_data_dir, exist_ok=True)
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(self.settings, f, ensure_ascii=False)
        self.status.text = "सेटिंग्स इस ऐप के निजी स्टोरेज में सेव हुईं।"

    def send_message(self, *_):
        prompt = self.entry.text.strip()
        if not prompt:
            return
        self.entry.text = ""
        self.add_message("आप", prompt)
        self.status.text = "MAX सोच रहा है..."
        threading.Thread(target=self.ask_gemini, args=(prompt,), daemon=True).start()

    def ask_gemini(self, prompt):
        key = self.settings.get("gemini_api_key", "").strip()
        if not key:
            reply = "पहले Settings में अपनी Gemini API key जोड़ें। API key किसी के साथ साझा न करें।"
        else:
            model = self.settings.get("model", DEFAULT_MODEL)
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={quote(key)}"
            body = {
                "system_instruction":{"parts":[{"text":"You are MAX, a helpful, warm, respectful Android personal assistant. Speak in the user's language, usually Hindi or Hinglish. Be friendly but not romantic. Ask before consequential actions. Never claim you performed an action unless the app confirms it."}]},
                "contents":[{"role":"user","parts":[{"text":prompt}]}],
                "generationConfig":{"temperature":0.7}
            }
            try:
                req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"),
                    headers={"Content-Type":"application/json"}, method="POST")
                with urllib.request.urlopen(req, timeout=35) as response:
                    data = json.loads(response.read().decode("utf-8"))
                reply = data["candidates"][0]["content"]["parts"][0].get("text","जवाब नहीं मिला।")
            except urllib.error.HTTPError as e:
                reply = f"Gemini API error ({e.code}): API key, model या quota जाँचें।"
            except Exception as e:
                reply = f"कनेक्शन/जवाब में समस्या: {e}"
        Clock.schedule_once(lambda dt: self.finish_reply(reply), 0)

    def finish_reply(self, reply):
        self.add_message("MAX", reply)
        self.status.text = "MAX तैयार है।"
        if self.settings.get("voice", True):
            self.speak(reply)

    def speak(self, text):
        # Android system TTS fallback; Gemini Live voice streaming is a separate integration.
        if platform == "android":
            try:
                from jnius import autoclass
                PythonActivity = autoclass('org.kivy.android.PythonActivity')
                TextToSpeech = autoclass('android.speech.tts.TextToSpeech')
                Locale = autoclass('java.util.Locale')
                class Listener:
                    def onInit(self, status):
                        pass
                if not hasattr(self, "_tts"):
                    self._tts = TextToSpeech(PythonActivity.mActivity, None)
                    self._tts.setLanguage(Locale("hi", "IN"))
                self._tts.speak(text, TextToSpeech.QUEUE_FLUSH, None)
            except Exception as e:
                print("TTS:", e)

    def voice_input(self, *_):
        if platform != "android":
            self.status.text = "Voice input Android APK में उपलब्ध होगा।"
            return
        self.show_popup("Voice Input", "इस starter build में voice output उपलब्ध है। Speech-to-text अगली integration में जोड़ा जाएगा।")

    def youtube(self, *_):
        self.show_popup("YouTube", "क्या खोजना है? नीचे वीडियो/चैनल का नाम लिखें।", input_mode="youtube")

    def open_package(self, package_name):
        ok, message = android_open_app(package_name)
        self.status.text = message

    def camera_info(self, *_):
        self.show_popup("Camera Vision", "Camera permission और live vision अगली सुरक्षित integration में जोड़ी जाएगी। अभी कैमरा फीचर सक्रिय नहीं है।")

    def coding_mode(self, *_):
        self.entry.text = "Coding Mode: मेरे लिए एक साफ, सुरक्षित और समझाया हुआ code solution बनाओ: "
        self.entry.focus = True

    def website_mode(self, *_):
        self.entry.text = "Website Builder: एक responsive website का HTML, CSS और JavaScript बनाओ। जरूरतें: "
        self.entry.focus = True

    def show_popup(self, title, message, input_mode=None):
        layout = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
        layout.add_widget(Label(text=message, color=(.9,.95,1,1)))
        field = None
        if input_mode:
            field = TextInput(hint_text="वीडियो या चैनल का नाम", size_hint_y=None, height=dp(45))
            layout.add_widget(field)
        row = BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(8))
        pop = Popup(title=title, content=layout, size_hint=(.88,.42))
        row.add_widget(self.make_button("बंद करें", lambda *_: pop.dismiss()))
        if input_mode == "youtube":
            def go(*_):
                q = field.text.strip()
                if q:
                    android_open_url("https://www.youtube.com/results?search_query="+quote(q))
                pop.dismiss()
            row.add_widget(self.make_button("खोजें", go))
        layout.add_widget(row)
        pop.open()

    def settings_popup(self, *_):
        layout = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
        layout.add_widget(Label(text="Gemini API Key (इसे निजी रखें)", size_hint_y=None, height=dp(28)))
        keyfield = TextInput(text=self.settings.get("gemini_api_key",""), password=True,
                             multiline=False, size_hint_y=None, height=dp(45))
        layout.add_widget(keyfield)
        layout.add_widget(Label(text="Model ID", size_hint_y=None, height=dp(24)))
        modelfield = TextInput(text=self.settings.get("model",DEFAULT_MODEL), multiline=False,
                               size_hint_y=None, height=dp(42))
        layout.add_widget(modelfield)
        row = BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(8))
        pop = Popup(title="MAX Settings", content=layout, size_hint=(.92,.55))
        def save(*_):
            self.settings["gemini_api_key"] = keyfield.text.strip()
            self.settings["model"] = modelfield.text.strip() or DEFAULT_MODEL
            self.save_settings()
            pop.dismiss()
        row.add_widget(self.make_button("Save", save))
        row.add_widget(self.make_button("Get API Key", lambda *_: android_open_url("https://aistudio.google.com/app/apikey")))
        row.add_widget(self.make_button("Close", lambda *_: pop.dismiss()))
        layout.add_widget(row)
        pop.open()

if __name__ == "__main__":
    MaxApp().run()
