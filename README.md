# Voice Assistant

A complete voice-controlled assistant built with Python that demonstrates speech recognition, machine learning, and natural language processing concepts.

## What This Program Does

This voice assistant can understand spoken commands and respond with speech. It's designed to be educational and demonstrates several key programming concepts:

### Main Features
- **Speech Recognition** - Converts your voice to text using Google's API
- **Intent Classification** - Uses machine learning to understand what you want
- **Todo List Management** - Add, show, remove, and clear todo items
- **Text-to-Speech** - Responds with natural-sounding speech
- **Note Taking** - Create and save text files

### How It Works

1. **LISTEN** - Captures your voice using the microphone
2. **CONVERT** - Turns speech into text using Google Speech Recognition  
3. **UNDERSTAND** - Uses a trained machine learning model to classify your intent
4. **ACT** - Performs the requested action (add todo, show list, etc.)
5. **RESPOND** - Speaks back to you using Text-to-Speech

## Technical Concepts Demonstrated

- **Machine Learning** with scikit-learn (TF-IDF + Naive Bayes classifier)
- **Natural Language Processing** with NLTK (tokenization, lemmatization, stopword removal)
- **API Integration** (Google Speech Recognition & Text-to-Speech)
- **Error Handling** and fallback systems
- **File I/O** operations (saving notes and model persistence)
- **Audio Processing** with pygame

## Installation

### Required Packages
```bash
pip install scikit-learn SpeechRecognition pyttsx3 nltk gtts pygame
```

### Additional Setup
- **Microphone** - Required for voice input
- **Speakers/Headphones** - Required for voice output
- **Internet Connection** - Needed for Google Speech Recognition and TTS

## Usage

### Starting the Assistant
```bash
python main.py
```

### Voice Commands

#### Todo Management
- "Add buy milk to my todo list"
- "Show my todos" / "What are my todos?"
- "Delete record video"
- "Remove item number 2"
- "Clear my todo list"

#### Note Taking
- "Create a note"
- (Assistant will ask for content and filename)

#### General
- "Hello" / "Hi"
- "Goodbye" / "Bye"

## How the Code Works

### Machine Learning Pipeline
1. **Text Preprocessing** - Cleans and normalizes user input
2. **Feature Extraction** - Converts text to numerical vectors using TF-IDF
3. **Classification** - Uses Naive Bayes to predict user intent
4. **Smart Detection** - Rule-based overrides for better accuracy

### Speech Processing
- **Input** - Uses SpeechRecognition library with Google's API
- **Output** - Primary: Google TTS, Fallbacks: Windows SAPI, PowerShell
- **Audio Playback** - pygame for MP3 files, pyttsx3 for local TTS

### Intent Classification
The system recognizes these intents:
- `greeting` - Hello, hi, good morning
- `show_todos` - Show/list/read my todos
- `add_todo` - Add new todo items
- `remove_todo` - Remove specific todo items
- `remove_by_number` - Remove by position (1st, 2nd, etc.)
- `clear_todos` - Clear all todos
- `create_note` - Create text files
- `exit` - Goodbye, quit, exit

## File Structure

```
voice_assistant/
├── main.py              # Main application code
├── intents.json         # Training data for intent classification
├── voice_assistant_model.pkl  # Trained ML model (auto-generated)
└── README.md           # This file
```

## Configuration

### Speech Recognition Settings
- **Timeout** - 6 seconds (how long to wait for speech)
- **Phrase Time Limit** - 8 seconds (max length of single command)
- **Energy Threshold** - 300 (sensitivity to background noise)

### Text-to-Speech Options
1. **Google TTS** (Primary) - High quality, requires internet
2. **Windows SAPI** (Fallback) - Local, works offline
3. **PowerShell TTS** (Final fallback) - Basic speech synthesis

## Troubleshooting

### Common Issues

**"Could not find PyAudio"**
```bash
pip install pipwin
pipwin install pyaudio
```

**Speech recognition not working**
- Check microphone permissions
- Ensure internet connection for Google API
- Try speaking more clearly and loudly

**TTS not working**
- Check speaker/headphone connections
- The system will fall back to text-only mode
- Try restarting the application

**Model training fails**
- Delete `voice_assistant_model.pkl` and restart
- Check that `intents.json` exists and is valid

## Educational Value

### For Beginners
This project demonstrates:
- How voice assistants work conceptually
- Basic machine learning classification
- API integration and error handling
- File operations and data persistence

### For Intermediate Programmers
Advanced concepts include:
- Natural language preprocessing
- TF-IDF vectorization
- Pipeline-based ML workflows
- Multi-layered fallback systems

## Extending the Assistant

### Adding New Intents
1. Add patterns to `intents.json`
2. Create a new function to handle the intent
3. Add the function to `intent_methods` dictionary
4. Delete the model file to retrain

### Improving Accuracy
- Add more training examples to `intents.json`
- Experiment with different ML classifiers
- Implement fuzzy string matching for todo items

## License

This is educational code - feel free to modify and use for learning purposes.

## Credits

Built using:
- [SpeechRecognition](https://pypi.org/project/SpeechRecognition/) - Speech-to-text
- [scikit-learn](https://scikit-learn.org/) - Machine learning
- [NLTK](https://www.nltk.org/) - Natural language processing  
- [gTTS](https://pypi.org/project/gTTS/) - Google Text-to-Speech
- [pygame](https://www.pygame.org/) - Audio playback