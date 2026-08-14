# DoDo - AI Voice Assistant

DoDo is a Python-based voice assistant that listens for a wake word and responds to voice commands like opening websites, playing music, and reading out the latest news headlines.

## Features

- **Wake word activation** - stays idle until it hears "Dodo"
- **Website launcher** - opens Google, YouTube, Facebook, LinkedIn on command
- **Music player** - plays songs from a local music library by voice
- **News reader** - fetches and speaks the latest headlines using NewsAPI
- **Threaded speech engine** - speaks without blocking the listener, so it stays responsive

## Tech Stack

- Python 3
- `speech_recognition` - converts voice to text
- `pyttsx3` - converts text to speech
- `requests` - fetches news headlines from an API
- `threading` / `queue` - runs speech output on a background thread

## Project Structure

```
DoDo-AI-Voice-Assistant/
├── main.py            # Core assistant logic (all classes)
├── musicLibrary.py     # Song name to URL mapping
├── requirements.txt   # Python dependencies
└── README.md
```

## Architecture

The assistant is built with a class-based design, each class handling one responsibility:

| Class | Responsibility |
|---|---|
| `SpeechEngine` | Converts text to speech on a background thread |
| `Listener` | Captures and recognizes voice input from the microphone |
| `NewsService` | Fetches top headlines from NewsAPI |
| `MusicPlayer` | Looks up and plays songs from the music library |
| `CommandProcessor` | Decides what action to take based on the recognized command |
| `Assistant` | Main orchestrator that ties everything together and runs the loop |

## Setup

1. Clone the repo
   ```
   git clone https://github.com/Azhar-ux-06/DoDo-AI-Voice-Assistant.git
   cd DoDo-AI-Voice-Assistant
   ```

2. Install dependencies
   ```
   pip install -r requirements.txt
   ```

3. Get a free API key from [NewsAPI](https://newsapi.org) and set it as an environment variable, or add it to a `.env` file:
   ```
   NEWS_API_KEY=your_api_key_here
   ```

4. Run the assistant
   ```
   python main.py
   ```

## Usage

Say **"Dodo"** to wake the assistant, then try commands like:

- "open google"
- "open youtube"
- "play <song name>"
- "news"
- "stop" (to end the session)

## Future Improvements

- Add weather updates
- Add time and date responses
- Move wake word and command list to a config file
- Add a simple GUI

## Author

Built by Azhar Sheikh
[LinkedIn](https://linkedin.com/in/azhar-sheikh-a5a0bb2b5) · [GitHub](https://github.com/Azhar-ux-06)