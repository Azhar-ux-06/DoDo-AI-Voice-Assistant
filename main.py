
import speech_recognition as sr
import webbrowser
import pyttsx3
import requests
import time
import threading
import queue
import musicLibrary  # <-- your local music links file

# ---------------- Speech Engine Setup ---------------- #
engine = pyttsx3.init()
engine.setProperty("rate", 180)

speech_queue = queue.Queue()

def speak_worker():
    while True:
        text = speech_queue.get()
        if text is None:
            break
        print("Dodo:", text)
        engine.say(text)
        engine.runAndWait()
        speech_queue.task_done()

threading.Thread(target=speak_worker, daemon=True).start()

def speak(text):
    speech_queue.put(text)

# ---------------- Recognizer ---------------- #
recognizer = sr.Recognizer()

# ---------------- News API ---------------- #
NEWS_API_KEY = "<YOUR_NEWS_API_KEY>"

def fetch_news():
    url = f"https://newsapi.org/v2/top-headlines?country=in&apiKey={NEWS_API_KEY}"
    try:
        r = requests.get(url, timeout=3)  # short timeout for speed
        if r.status_code == 200:
            data = r.json()
            articles = data.get('articles', [])
            return [a['title'] for a in articles[:5]]
    except:
        return None
    return None

# ---------------- Commands ---------------- #
def processCommand(c):
    c = c.lower()

    if "open google" in c:
        webbrowser.open("https://google.com")
        speak("Opening Google.")
    elif "open youtube" in c:
        webbrowser.open("https://youtube.com")
        speak("Opening YouTube.")
    elif "open facebook" in c:
        webbrowser.open("https://facebook.com")
        speak("Opening Facebook.")
    elif "open linkedin" in c:
        webbrowser.open("https://linkedin.com")
        speak("Opening LinkedIn.")
    elif c.startswith("play"):
        parts = c.split(" ", 1)
        if len(parts) > 1:
            song = parts[1]
            link = musicLibrary.music.get(song)
            if link:
                webbrowser.open(link)
                speak(f"Playing {song}")
            else:
                speak("Sorry, I couldn't find that song in the library.")
        else:
            speak("Please tell me which song to play.")
    elif "news" in c:
        speak("Fetching the latest headlines.")
        news = fetch_news()
        if news:
            for headline in news:
                speak(headline)
        else:
            speak("Sorry, I could not fetch the news at the moment.")
    else:
        speak("I did not understand that command. Please try again.")

# ---------------- Main Loop ---------------- #
if __name__ == "__main__":
    speak("Initializing Dodo...")
    time.sleep(1)

    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source, duration=0.5)  # Do once for speed

    while True:
        try:
            with sr.Microphone() as source:
                print("Listening for wake word...")
                audio = recognizer.listen(source, timeout=3, phrase_time_limit=4)

            try:
                command = recognizer.recognize_google(audio)
                print("You said:", command)

                if "dodo" in command.lower() or "dod" in command.lower():
                    speak("How can I help you?")
                    while True:
                        with sr.Microphone() as source:
                            print("Listening for command...")
                            audio = recognizer.listen(source, timeout=3, phrase_time_limit=5)
                        try:
                            cmd = recognizer.recognize_google(audio)
                            print("Command received:", cmd)
                            if cmd.lower() in ["stop", "exit", "quit"]:
                                speak("Deactivating Dodo. Say the wake word again when you need me.")
                                break
                            processCommand(cmd)
                        except sr.UnknownValueError:
                            speak("I did not hear you. Say 'stop' to exit.")
                        except sr.RequestError:
                            speak("Speech recognition API error.")
            except sr.UnknownValueError:
                print("Could not understand audio.")
            except sr.RequestError as e:
                print(f"Speech Recognition API error: {e}")

        except Exception as e:
            print(f"Error: {e}")
