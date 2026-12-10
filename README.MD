# DoDo - AI Voice Assistant

DoDo is a Python voice assistant. Say "Dodo", give a command, and it opens websites, plays songs or reads the news. It replies by voice and shows a small popup on screen.

## Features

- Wakes up only when you say "Dodo"
- Opens Google, YouTube, Facebook and LinkedIn
- Plays songs from a music library, or searches them on YouTube
- Reads the latest news using NewsAPI
- Shows every reply in a popup on screen
- Understands one-line commands like "Dodo, play Skyfall"
- Ignores its own voice, so commands don't repeat

## Tech Stack

Python, SpeechRecognition, pyttsx3 / Windows voice, Tkinter, Requests, Threading

## How it's built

Each class does one job:

| Class | Job |
|---|---|
| `Popup` | Shows replies on screen |
| `SpeechEngine` | Speaks in the background |
| `Listener` | Listens and converts voice to text |
| `NewsService` | Gets news headlines |
| `MusicPlayer` | Finds and plays songs |
| `CommandProcessor` | Decides what to do |
| `Assistant` | Runs everything together |

## A problem I fixed

DoDo sometimes opened a website twice, or kept saying "I didn't understand" while music was playing. It was hearing its own voice and the song, and treating them as new commands.

I fixed it by making DoDo finish speaking before it listens, ignore its own voice, and go back to sleep after one command. Then I tested it with music, background noise and back-to-back commands.

## Setup

```
git clone https://github.com/Azhar-ux-06/DoDo-AI-Voice-Assistant.git
cd DoDo-AI-Voice-Assistant
pip install -r requirements.txt
```

Add your free [NewsAPI](https://newsapi.org/) key to a `.env` file:
```
NEWS_API_KEY=your_api_key_here
```

Run it:
```
python main.py
```

## Try saying

- "Dodo, open YouTube"
- "Dodo, play Skyfall"
- "Dodo, news"
- "stop"

## Future Plans

- Weather updates
- Time and date
- Add songs by voice

## Author

Azhar Sheikh · [LinkedIn](https://linkedin.com/in/azhar-sheikh-a5a0bb2b5) · [GitHub](https://github.com/Azhar-ux-06)
