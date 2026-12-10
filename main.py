import speech_recognition as sr
import webbrowser
import pyttsx3
import requests
import threading
import time
import queue
import os
import re
import difflib
import urllib.parse
import tkinter as tk
from collections import deque
from dotenv import load_dotenv
import musicLibrary  # my song links


load_dotenv()

VOICE_ON = True  # set False if you only want popups
WAKE_WORDS = ["dodo", "do do", "dodu"]  # how google usually hears "Dodo"
MAX_TRIES = 2  # chances to repeat a command before Dodo goes back to sleep


# ---------------- Popup (Dodo's own small window) ---------------- #
class Popup:
    def __init__(self):
        self.root = tk.Tk()
        self.root.withdraw()  # hide the main tk window, we only need the popup
        self.messages = queue.Queue()
        self.window = None
        self.hide_job = None
        self.root.after(50, self._check)

    def show(self, text):
        # safe to call from any thread
        self.messages.put(text)

    def _check(self):
        while not self.messages.empty():
            self._display(self.messages.get())
        self.root.after(50, self._check)

    def _display(self, text):
        self._hide()  # remove the old popup so they don't pile up

        w = tk.Toplevel(self.root)
        w.overrideredirect(True)  # no title bar
        w.attributes("-topmost", True)
        w.configure(bg="#1e1e2e")
        tk.Label(w, text="Dodo", fg="#89b4fa", bg="#1e1e2e",
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=14, pady=(10, 0))
        tk.Label(w, text=text, fg="white", bg="#1e1e2e", font=("Segoe UI", 12),
                 wraplength=320, justify="left").pack(anchor="w", padx=14, pady=(2, 12))

        # bottom right corner of the screen
        w.update_idletasks()
        x = w.winfo_screenwidth() - w.winfo_width() - 30
        y = w.winfo_screenheight() - w.winfo_height() - 80
        w.geometry(f"+{x}+{y}")

        self.window = w
        # longer text stays a bit longer
        self.hide_job = self.root.after(max(2500, len(text) * 60), self._hide)

    def _hide(self):
        if self.hide_job:
            self.root.after_cancel(self.hide_job)
            self.hide_job = None
        if self.window:
            self.window.destroy()
            self.window = None

    def run(self):
        try:
            self.root.mainloop()
        except KeyboardInterrupt:
            pass


# ---------------- Speech Engine ---------------- #
class SpeechEngine:
    def __init__(self, popup, voice_on=True):
        self.popup = popup
        self.voice_on = voice_on
        self.speech_queue = queue.Queue()
        # what Dodo said recently and when it finished saying it,
        # so we can tell when the mic is just hearing Dodo itself
        self.recent = deque(maxlen=8)
        threading.Thread(target=self._speak_worker, daemon=True).start()

    def _speak_worker(self):
        # on windows I talk to the SAPI voice directly, it's quick and
        # doesn't go silent like reusing pyttsx3 did
        try:
            import pythoncom
            import win32com.client
            pythoncom.CoInitialize()
            voice = win32com.client.Dispatch("SAPI.SpVoice")
            voice.Rate = 1
        except Exception:
            voice = None  # fall back to pyttsx3 below

        while True:
            text = self.speech_queue.get()
            try:
                if voice:
                    voice.Speak(text)
                else:
                    engine = pyttsx3.init()
                    engine.setProperty("rate", 180)
                    engine.say(text)
                    engine.runAndWait()
                    engine.stop()
            except Exception as e:
                print("Speech error:", e)
            finally:
                self.recent.append((text.lower().strip(" .,!?"), time.time()))
                # always mark it done, otherwise wait() gets stuck
                self.speech_queue.task_done()

    def show(self, text):
        # popup only
        if text:
            print("Dodo:", text)
            self.popup.show(str(text))

    def speak(self, text):
        # voice only
        if text and self.voice_on:
            self.speech_queue.put(str(text))

    def say(self, text, voice_text=None):
        # popup + voice. voice_text lets the voice say something shorter,
        # mainly so it never says "Dodo" out loud and wakes itself up
        self.show(text)
        self.speak(voice_text or text)

    def wait(self):
        # block until Dodo is done talking, plus a small gap so the
        # speaker's last bit of sound doesn't get picked up by the mic
        if self.speech_queue.unfinished_tasks:
            self.speech_queue.join()
            time.sleep(0.8)

    def is_echo(self, heard):
        # True if what the mic heard is just Dodo's own voice coming back.
        # only lines Dodo finished in the last 4 seconds count, older ones
        # can't be an echo (this used to block me saying "youtube" later)
        h = heard.lower().strip(" .,!?")
        h_words = h.split()
        if not h_words:
            return False
        for s, done_at in self.recent:
            if time.time() - done_at > 4:
                continue
            if h in s or difflib.SequenceMatcher(None, h, s).ratio() > 0.7:
                return True
            # google often mangles Dodo's voice ("he can help"), so if most
            # words are Dodo's own words it's an echo too. needs 2+ words,
            # otherwise a real one-word command like "youtube" gets ignored
            same = sum(1 for w in h_words if w in s.split())
            if len(h_words) >= 2 and same / len(h_words) >= 0.6:
                return True
        return False


# ---------------- Listener ---------------- #
class Listener:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        # 0.6 was cutting me off between "open" and "youtube", so a bit longer
        self.recognizer.pause_threshold = 0.8
        self.recognizer.non_speaking_duration = 0.5

    def calibrate(self):
        with sr.Microphone() as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=1)
        # keep it dynamic, a fixed number broke when the room got noisy
        self.recognizer.dynamic_energy_threshold = True

    def listen(self, timeout=None, phrase_time_limit=6):
        # timeout=None means just wait until someone actually speaks
        with sr.Microphone() as source:
            audio = self.recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
        # en-IN understands Indian accent much better
        return self.recognizer.recognize_google(audio, language="en-IN")


# ---------------- News Service ---------------- #
class NewsService:
    def __init__(self, api_key):
        self.url = f"https://newsapi.org/v2/top-headlines?country=in&apiKey={api_key}"

    def fetch_headlines(self, limit=5):
        try:
            r = requests.get(self.url, timeout=3)
            if r.status_code == 200:
                articles = r.json().get("articles", [])
                # some articles come back with no title or "[Removed]"
                titles = [a["title"] for a in articles
                          if a.get("title") and a["title"] != "[Removed]"]
                return titles[:limit]
        except Exception:
            pass
        return None


# ---------------- Music Player ---------------- #
class MusicPlayer:
    def __init__(self, library):
        # lowercase and no spaces, so "Skyfall", "skyfall" and "sky fall" all match
        self.songs = {self._clean(name): link for name, link in library.music.items()}

    def _clean(self, name):
        return name.lower().replace(" ", "")

    def find(self, song_name):
        key = self._clean(song_name)
        if key in self.songs:
            return self.songs[key]
        # close enough match, in case google hears the name a bit wrong
        match = difflib.get_close_matches(key, self.songs.keys(), n=1, cutoff=0.6)
        return self.songs[match[0]] if match else None


# ---------------- Command Processor ---------------- #
# (names google might hear, link, what Dodo says)
SITES = [
    (["youtube", "utube", "youtub", "youtu", "यूट्यूब", "यूटयूब"], "https://youtube.com", "YouTube"),
    (["google", "gogle", "गूगल"], "https://google.com", "Google"),
    (["facebook", "facebok", "फेसबुक"], "https://facebook.com", "Facebook"),
    (["linkedin", "linkdin", "linkedn", "लिंक्डइन"], "https://linkedin.com", "LinkedIn"),
]
SITE_NAMES = {n: (link, label) for names, link, label in SITES for n in names}
PLAY_WORDS = ["play", "plays", "प्ले"]
NEWS_WORDS = ["news", "न्यूज़", "न्यूज", "samachar", "समाचार"]


class CommandProcessor:
    def __init__(self, speech_engine, news_service, music_player):
        self.speech_engine = speech_engine
        self.news_service = news_service
        self.music_player = music_player

    def find_site(self, words, flat):
        # google sometimes hears "you tube" or "u tube", so check without spaces
        for name, site in SITE_NAMES.items():
            if name in flat:
                return site
        # still nothing? try a close match on each word and on neighbouring
        # pairs joined together ("you to" -> "youto" ~ "youtu")
        chunks = words + ["".join(p) for p in zip(words, words[1:])]
        for ch in chunks:
            if len(ch) >= 4:
                m = difflib.get_close_matches(ch, SITE_NAMES.keys(), n=1, cutoff=0.78)
                if m:
                    return SITE_NAMES[m[0]]
        return None

    def process(self, command):
        # returns True if it understood and did something, False otherwise.
        # the caller decides what to say when it didn't understand
        c = command.lower().strip()
        words = c.split()
        print("Processing:", c)

        # play first, so "play xyz on youtube" doesn't just open youtube
        play_idx = next((i for i, w in enumerate(words) if w in PLAY_WORDS), None)
        if play_idx is not None:
            song = " ".join(words[play_idx + 1:])
            song = re.sub(r"\s*on\s+you\s?tube$", "", song).strip()
            if not song:
                self.speech_engine.say("Please tell me which song to play.")
                return True
            link = self.music_player.find(song)
            if link:
                self.speech_engine.say(f"Playing {song}")
            else:
                # not in my list, so just search it on youtube
                self.speech_engine.say(f"Searching {song} on YouTube")
                link = "https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(song)
            webbrowser.open(link)
            return True

        # a site name is enough, "open" isn't even needed
        site = self.find_site(words, c.replace(" ", ""))
        if site:
            link, label = site
            self.speech_engine.say(f"Opening {label}.")
            webbrowser.open(link)
            return True

        if any(n in c for n in NEWS_WORDS):
            self.speech_engine.say("Fetching the latest headlines.")
            headlines = self.news_service.fetch_headlines()
            if headlines:
                # all headlines in one popup, voice reads them one by one
                self.speech_engine.show("\n\n".join(f"- {h}" for h in headlines))
                for h in headlines:
                    self.speech_engine.speak(h)
            else:
                self.speech_engine.say("Sorry, I could not fetch the news at the moment.")
            return True

        return False


# ---------------- Assistant ---------------- #
class Assistant:
    def __init__(self, news_api_key, popup):
        self.speech_engine = SpeechEngine(popup, voice_on=VOICE_ON)
        self.listener = Listener()
        self.command_processor = CommandProcessor(
            self.speech_engine, NewsService(news_api_key), MusicPlayer(musicLibrary)
        )

    def _not_understood(self, heard):
        # popup shows what Dodo actually heard, so I can see what went wrong
        print("Not understood:", heard)
        self.speech_engine.say(f'I heard: "{heard}"\nI did not understand, please say it again.',
                               voice_text="I did not understand that, please say it again.")

    def run(self):
        self.speech_engine.say("Initializing Dodo...")
        # let it finish talking first, or calibration picks up its own voice
        self.speech_engine.wait()
        self.listener.calibrate()
        self.speech_engine.show("Ready. Say Dodo when you need me.")

        print("Listening for wake word...")
        while True:
            # don't listen while Dodo is still talking
            self.speech_engine.wait()
            try:
                text = self.listener.listen(timeout=None, phrase_time_limit=5).lower()

                # Dodo's own voice must never wake Dodo up, that was the repeat loop
                if self.speech_engine.is_echo(text):
                    continue
                wake = next((w for w in WAKE_WORDS if w in text), None)
                if not wake:
                    continue  # not for Dodo, ignore quietly

                print("You said:", text)
                # if I said "dodo open google" in one go, just do it
                rest = text.split(wake, 1)[1].strip(" ,.")
                if not rest:
                    self._active_session()
                elif not self.command_processor.process(rest):
                    self._not_understood(rest)
                print("Listening for wake word...")

            except sr.UnknownValueError:
                continue  # noise or music, nothing to do
            except Exception as e:
                print(f"Error: {e}")
                time.sleep(1)

    def _active_session(self):
        self.speech_engine.say("How can I help you?")
        misses = 0

        while misses < MAX_TRIES:
            # wait till Dodo stops speaking so the mic doesn't hear it
            self.speech_engine.wait()
            try:
                print("Listening for command...")
                cmd = self.listener.listen(timeout=6, phrase_time_limit=6)
                print("Command received:", cmd)

                # just Dodo's own voice coming back, not my command
                if self.speech_engine.is_echo(cmd):
                    print("(that was Dodo's own voice, ignoring)")
                    continue

                if any(w in cmd.lower().split() for w in ["stop", "exit", "quit"]):
                    self.speech_engine.say("Okay, going to sleep. Say Dodo when you need me.",
                                           voice_text="Okay, going to sleep.")
                    return

                # one command per wake word, like Alexa
                # otherwise it kept hearing the song playing in the background
                if self.command_processor.process(cmd):
                    return
                misses += 1
                if misses < MAX_TRIES:
                    self._not_understood(cmd)

            except sr.WaitTimeoutError:
                break
            except sr.UnknownValueError:
                misses += 1
                if misses < MAX_TRIES:
                    self.speech_engine.say("I did not catch that, please say it again.")
            except sr.RequestError:
                self.speech_engine.say("Speech recognition API error.")
                return

        # voice doesn't say "Dodo" here, popup does
        self.speech_engine.say("Going back to sleep. Say Dodo when you need me.",
                               voice_text="Going back to sleep.")


# ---------------- Entry Point ---------------- #
if __name__ == "__main__":
    popup = Popup()
    dodo = Assistant(os.getenv("NEWS_API_KEY"), popup)

    # listening runs in the background, the popup window needs the main thread
    threading.Thread(target=dodo.run, daemon=True).start()
    popup.run()