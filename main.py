import datetime
import subprocess
import sys
import threading
import time
import urllib.parse
import webbrowser

import speech_recognition as sr
import tkinter as tk
from tkinter import ttk

try:
    import wikipedia
except ImportError:
    wikipedia = None


APP_NAME = "Your Voice Assistant"


class VoiceAssistantApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.recognizer = sr.Recognizer()
        self.keep_listening = True
        self.is_listening = False

        self.user_text = tk.StringVar(value="No command yet.")
        self.assistant_text = tk.StringVar(value="Hello! I am starting continuous listening.")
        self.status_text = tk.StringVar(value="Starting...")

        self.configure_window()
        self.create_styles()
        self.build_ui()

        self.root.protocol("WM_DELETE_WINDOW", self.quit_app)
        self.root.after(300, self.start_continuous_listening)

    def configure_window(self):
        self.root.title(APP_NAME)
        self.root.geometry("500x560")
        self.root.minsize(500, 500)
        self.root.configure(bg="#172554")

    def create_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure("App.TFrame", background="#f8fafc")
        style.configure("Card.TFrame", background="#ffffff", relief="flat")
        style.configure("Title.TLabel", background="#ffffff", foreground="#0f172a", font=("Helvetica", 20, "bold"))
        style.configure("Small.TLabel", background="#ffffff", foreground="#64748b", font=("Helvetica", 10))
        style.configure("Label.TLabel", background="#ffffff", foreground="#2563eb", font=("Helvetica", 11, "bold"))
        style.configure("Text.TLabel", background="#ffffff", foreground="#111827", font=("Helvetica", 12))
        style.configure("Status.TLabel", background="#f8fafc", foreground="#475569", font=("Helvetica", 10, "bold"))


    def build_ui(self):
        self.root.title(APP_NAME)
        self.root.geometry("420x360")
        self.root.resizable(False, False)

        container = ttk.Frame(self.root, style="App.TFrame", padding=20)
        container.pack(fill="both", expand=True)

        card = ttk.Frame(container, style="Card.TFrame", padding=22)
        card.pack(fill="both", expand=True)

        ttk.Label(
        card,
        text="Your Voice Assistant",
        style="Title.TLabel"
        ).pack(anchor="w")

        ttk.Label(
        card,
        text="welcome",
        style="Small.TLabel"
        ).pack(anchor="w", pady=(4, 18))

        mic = tk.Canvas(card, width=74, height=74, bg="#ffffff", highlightthickness=0)
        mic.pack(pady=(0, 18))
        mic.create_oval(8, 8, 66, 66, fill="#2563eb", outline="")
        mic.create_text(37, 37, text="MIC", fill="#ffffff", font=("Helvetica", 13, "bold"))

        ttk.Label(card, text="You said", style="Label.TLabel").pack(anchor="w")
        ttk.Label(
        card,
        textvariable=self.user_text,
        style="Text.TLabel",
        wraplength=360
        ).pack(anchor="w", fill="x", pady=(4, 14))

        ttk.Label(card, text="Assistant", style="Label.TLabel").pack(anchor="w")
        ttk.Label(
        card,
        textvariable=self.assistant_text,
        style="Text.TLabel",
        wraplength=360
        ).pack(anchor="w", fill="x", pady=(4, 14))

        ttk.Label(
        card,
        text="Try: open google · search AI · time · date · stop",
        style="Small.TLabel",
        wraplength=360
        ).pack(anchor="w", pady=(6, 0))

        ttk.Label(
        container,
        textvariable=self.status_text,
        style="Status.TLabel"
        ).pack(anchor="w", pady=(10, 0))

    def start_continuous_listening(self):
        thread = threading.Thread(target=self.listen_loop, daemon=True)
        thread.start()

    def listen_loop(self):
        while self.keep_listening:
            self.set_listening_state(True)
            command = self.listen_once()
            self.set_listening_state(False)

            if command:
                self.process_command(command)

            time.sleep(0.4)

    def listen_once(self) -> str:
        try:
            with sr.Microphone() as source:
                self.set_status("hey, howw can i help you?")
                self.set_text(self.assistant_text, "I am listening...")
                self.recognizer.adjust_for_ambient_noise(source, duration=0.8)
                audio = self.recognizer.listen(source, timeout=6, phrase_time_limit=8)

            command = self.recognizer.recognize_google(audio, language="en-US")
            self.set_text(self.user_text, command)
            return command.lower().strip()

        except sr.WaitTimeoutError:
            self.set_status("No voice detected ")
        except sr.UnknownValueError:
            self.speak("Sorry, I did not understand.")
        except sr.RequestError:
            self.speak("The speech recognition service is unavailable.")
            time.sleep(2)
        except OSError:
            self.speak("No microphone is available.")
            self.keep_listening = False

        return ""

    def process_command(self, command: str):
        command = command.strip()
        if not command:
            return

        sites = {
            ("open google", "ouvre google"): ("Google", "https://www.google.com"),
            ("open youtube", "ouvre youtube"): ("YouTube", "https://www.youtube.com"),
            ("open github", "ouvre github"): ("GitHub", "https://github.com"),
            ("open Facebook", "ouvre Facebook"): ("Facebook", "https://Facebook.com"),
            ("open Instagram", "ouvre Instagram"): ("Instagram", "https://Instagram.com"),
        }

        for phrases, (name, url) in sites.items():
            if any(phrase in command for phrase in phrases):
                self.open_url(url, f"Opening {name}.")
                return

        if command.startswith("search for") or command.startswith("search") or command.startswith("chercher"):
            query = (
                command.replace("search for", "", 1)
                .replace("search", "", 1)
                .replace("chercher", "", 1)
                .strip()
            )
            self.search_google(query)
            return

        if "what time is it" in command or "c'est quelle heure" in command:
            current_time = datetime.datetime.now().strftime("%H:%M")
            self.speak(f"The time is {current_time}.")
            return

        if "date" in command or "today" in command or "jour" in command:
            current_date = datetime.datetime.now().strftime("%A %d %B %Y")
            self.speak(f"Today is {current_date}.")
            return

        if (
            command.startswith("who is")
            or command.startswith("what is")
            or command.startswith("qui est")
            or command.startswith("c'est quoi")
        ):
            topic = self.extract_topic(command)
            self.search_wikipedia(topic)
            return

        if "stop" in command or "exit" in command or "quit" in command or "arrête" in command:
            self.quit_app()
            return

        self.speak("Sorry, I do not know this command yet.")

    def extract_topic(self, command: str) -> str:
        prefixes = ("who is", "what is", "qui est", "c'est quoi", "what are")
        topic = command

        for prefix in prefixes:
            if topic.startswith(prefix):
                topic = topic.removeprefix(prefix).strip()

        return topic

    def search_google(self, query: str):
        if not query:
            self.speak("Tell me what to search for.")
            return

        encoded_query = urllib.parse.quote_plus(query)
        self.open_url(f"https://www.google.com/search?q={encoded_query}", f"Searching Google for {query}.")

    def search_wikipedia(self, topic: str):
        if not topic:
            self.speak("Tell me what topic to search for.")
            return

        if wikipedia is None:
            self.speak("The Wikipedia module is not installed.")
            return

        try:
            result = wikipedia.summary(topic, sentences=2, auto_suggest=True)
            self.speak(result)
        except wikipedia.exceptions.DisambiguationError as error:
            suggestion = error.options[0] if error.options else topic
            self.speak(f"This topic is ambiguous. Try for example: {suggestion}.")
        except wikipedia.exceptions.PageError:
            self.speak("I could not find information about this topic.")
        except Exception:
            self.speak("Sorry, Wikipedia is not responding right now.")

    def open_url(self, url: str, message: str):
        self.speak(message)
        webbrowser.open(url)

    def speak(self, text: str):
        self.set_text(self.assistant_text, text)
        self.set_status("Response ready")

        if sys.platform == "darwin":
            threading.Thread(target=lambda: subprocess.run(["say", text], check=False), daemon=True).start()

    def set_text(self, variable: tk.StringVar, text: str):
        self.root.after(0, variable.set, text)

    def set_status(self, text: str):
        self.set_text(self.status_text, text)

    def set_listening_state(self, is_listening: bool):
        self.is_listening = is_listening
        if is_listening:
            self.set_status("speak now")
        else:
            self.set_status("Processing...")

    def quit_app(self):
        self.keep_listening = False
        self.speak("Goodbye ")
        self.root.after(700, self.root.destroy)


if __name__ == "__main__":
    window = tk.Tk()
    app = VoiceAssistantApp(window)
    window.mainloop()
