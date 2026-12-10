import speech_recognition as sr
import webbrowser
import pyttsx3
import requests
import time
import threading
import queue
import os
from dotenv import load_dotenv
import musicLibrary  # my song links


load_dotenv()


# ---------------- Speech Engine ---------------- #
class SpeechEngine:
    def __init__(self, rate=180):
        self.rate = rate
        self.speech_queue = queue.Queue()
        self.thread = threading.Thread(target=self._speak_worker, daemon=True)
        self.thread.start()

    def _speak_worker(self):
        # pyttsx3 needs to be created in the same thread that uses it,
        # otherwise on Windows it sometimes goes quiet after the first line
        engine = pyttsx3.init()
        engine.setProperty("rate", self.rate)

        while True:
            text = self.speech_queue.get()
            if text is None:
                break
            print("Dodo:", text)
            engine.say(text)
            engine.runAndWait()
            self.speech_queue.task_done()

    def speak(self, text):
        # skip empty text, a None here would stop the speech thread
        if text:
            self.speech_queue.put(str(text))

    def wait(self):
        # block until Dodo is done talking
        self.speech_queue.join()


# ---------------- Listener ---------------- #
class Listener:
    def __init__(self):
        self.recognizer = sr.Recognizer()

    def calibrate(self):
        with sr.Microphone() as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=0.5)

    def listen(self, timeout=3, phrase_time_limit=4):
        with sr.Microphone() as source:
            audio = self.recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
        return self.recognizer.recognize_google(audio)


# ---------------- News Service ---------------- #
class NewsService:
    def __init__(self, api_key):
        self.api_key = api_key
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
            return None
        return None


# ---------------- Music Player ---------------- #
class MusicPlayer:
    def __init__(self, library):
        self.library = library

    def play(self, song_name):
        link = self.library.music.get(song_name)
        if link:
            webbrowser.open(link)
            return True
        return False


# ---------------- Command Processor ---------------- #
class CommandProcessor:
    def __init__(self, speech_engine, news_service, music_player):
        self.speech_engine = speech_engine
        self.news_service = news_service
        self.music_player = music_player

    def process(self, command):
        c = command.lower()

        if "open google" in c:
            webbrowser.open("https://google.com")
            self.speech_engine.speak("Opening Google.")
        elif "open youtube" in c:
            webbrowser.open("https://youtube.com")
            self.speech_engine.speak("Opening YouTube.")
        elif "open facebook" in c:
            webbrowser.open("https://facebook.com")
            self.speech_engine.speak("Opening Facebook.")
        elif "open linkedin" in c:
            webbrowser.open("https://linkedin.com")
            self.speech_engine.speak("Opening LinkedIn.")
        elif c.startswith("play"):
            parts = c.split(" ", 1)
            if len(parts) > 1:
                song = parts[1]
                if self.music_player.play(song):
                    self.speech_engine.speak(f"Playing {song}")
                else:
                    self.speech_engine.speak("Sorry, I couldn't find that song in the library.")
            else:
                self.speech_engine.speak("Please tell me which song to play.")
        elif "news" in c:
            self.speech_engine.speak("Fetching the latest headlines.")
            headlines = self.news_service.fetch_headlines()
            if headlines:
                for headline in headlines:
                    self.speech_engine.speak(headline)
            else:
                self.speech_engine.speak("Sorry, I could not fetch the news at the moment.")
        else:
            self.speech_engine.speak("I did not understand that command. Please try again.")


# ---------------- Assistant ---------------- #
class Assistant:
    def __init__(self, news_api_key):
        self.speech_engine = SpeechEngine()
        self.listener = Listener()
        self.news_service = NewsService(news_api_key)
        self.music_player = MusicPlayer(musicLibrary)
        self.command_processor = CommandProcessor(
            self.speech_engine, self.news_service, self.music_player
        )

    def run(self):
        self.speech_engine.speak("Initializing Dodo...")
        # let it finish talking first, or calibration picks up its own voice
        self.speech_engine.wait()
        time.sleep(0.5)
        self.listener.calibrate()

        while True:
            try:
                print("Listening for wake word...")
                command = self.listener.listen(timeout=3, phrase_time_limit=4)
                print("You said:", command)

                if "dodo" in command.lower() or "dod" in command.lower():
                    self._active_session()

            except sr.WaitTimeoutError:
                # nobody said anything, just keep waiting
                continue
            except sr.UnknownValueError:
                print("Could not understand audio.")
            except sr.RequestError as e:
                print(f"Speech Recognition API error: {e}")
            except Exception as e:
                print(f"Error: {e}")

    def _active_session(self):
        self.speech_engine.speak("How can I help you?")
        while True:
            # wait till Dodo stops speaking so the mic doesn't hear it
            self.speech_engine.wait()
            try:
                print("Listening for command...")
                cmd = self.listener.listen(timeout=5, phrase_time_limit=5)
                print("Command received:", cmd)

                if any(word in cmd.lower() for word in ["stop", "exit", "quit"]):
                    self.speech_engine.speak("Deactivating Dodo. Say the wake word again when you need me.")
                    self.speech_engine.wait()
                    break
                self.command_processor.process(cmd)

            except sr.WaitTimeoutError:
                self.speech_engine.speak("Going back to sleep. Say Dodo when you need me.")
                self.speech_engine.wait()
                break
            except sr.UnknownValueError:
                self.speech_engine.speak("I did not hear you. Say 'stop' to exit.")
            except sr.RequestError:
                self.speech_engine.speak("Speech recognition API error.")


# ---------------- Entry Point ---------------- #
if __name__ == "__main__":
    NEWS_API_KEY = os.getenv("NEWS_API_KEY")
    dodo = Assistant(NEWS_API_KEY)
    dodo.run()
