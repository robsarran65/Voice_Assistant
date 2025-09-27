import speech_recognition
import pyttsx3 as tts
import sys
import json
import os
import pickle
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from nltk.stem import WordNetLemmatizer
import string
import random

# Google TTS imports
from gtts import gTTS
import pygame
import io
import tempfile

# Download required NLTK data
def setup_nltk():
    nltk_downloads = ['punkt', 'stopwords', 'wordnet', 'omw-1.4']
    for item in nltk_downloads:
        try:
            nltk.data.find(f'tokenizers/{item}' if item == 'punkt' else f'corpora/{item}')
        except LookupError:
            print(f"Downloading NLTK {item}...")
            nltk.download(item)

# Setup NLTK at startup
setup_nltk()

# Initialize pygame mixer for audio playback
try:
    pygame.mixer.pre_init(frequency=22050, size=-16, channels=2, buffer=512)
    pygame.mixer.init()
    pygame_available = True
    print("✅ Pygame mixer initialized successfully")
except Exception as e:
    pygame_available = False
    print(f"❌ Pygame mixer failed: {e}")

def speak_google(text, language='en'):
    """
    Use Google Text-to-Speech to convert text to speech
    This generally provides better quality than local TTS engines
    
    Args:
        text: The text to speak
        language: Language code (e.g., 'en' for English)
    
    Returns:
        True if successful, False if failed
    """
    if not pygame_available:
        return False
        
    try:
        # Create a Google TTS object with the text
        tts_obj = gTTS(text=text, lang=language, slow=False)
        
        # Create a temporary file with a unique name (to avoid conflicts)
        import tempfile
        temp_dir = tempfile.gettempdir()
        temp_filename = f"tts_{hash(text) % 100000}.mp3"  # Use hash for unique filename
        temp_path = os.path.join(temp_dir, temp_filename)
        
        # Save the spoken audio to the temporary file
        tts_obj.save(temp_path)
        
        # Load the audio file and play it
        pygame.mixer.music.load(temp_path)
        pygame.mixer.music.play()
        
        # Wait for the audio to finish playing
        while pygame.mixer.music.get_busy():
            pygame.time.wait(100)  # Check every 100ms if still playing
        
        # Clean up: delete the temporary file
        try:
            os.remove(temp_path)
        except:
            pass  # Ignore errors when deleting temp files
        
        return True
        
    except Exception as e:
        print(f"Google TTS Error: {e}")
        return False

def speak_google_simple(text, language='en'):
    """Alternative Google TTS using system audio players"""
    try:
        # Create gTTS object
        tts_obj = gTTS(text=text, lang=language, slow=False)
        
        # Save to temporary file
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.mp3')
        tts_obj.save(temp_file.name)
        temp_file.close()
        
        # Play using system command
        if sys.platform == "win32":
            # Windows - use built-in media player
            os.system(f'start /wait /min wmplayer "{temp_file.name}"')
        elif sys.platform == "darwin":
            # macOS
            os.system(f'afplay "{temp_file.name}"')
        else:
            # Linux
            os.system(f'mpg123 "{temp_file.name}" 2>/dev/null || ffplay -nodisp -autoexit "{temp_file.name}" 2>/dev/null')
        
        # Clean up
        try:
            os.unlink(temp_file.name)
        except:
            pass
            
        return True
        
    except Exception as e:
        print(f"Simple Google TTS Error: {e}")
        return False

def speak_fallback(text):
    """Fallback TTS using Windows SAPI or PowerShell"""
    try:
        # Try pyttsx3 first
        if speaker and tts_available:
            speaker.say(text)
            speaker.runAndWait()
            return True
    except Exception as e:
        print(f"pyttsx3 error: {e}")
    
    # Try PowerShell as final fallback
    try:
        import subprocess
        if sys.platform == "win32":
            ps_command = f'Add-Type -AssemblyName System.Speech; (New-Object System.Speech.Synthesis.SpeechSynthesizer).Speak("{text}")'
            subprocess.run(["powershell", "-Command", ps_command], 
                         capture_output=True, timeout=10)
            return True
    except Exception as e:
        print(f"PowerShell TTS error: {e}")
    
    return False

# -------------------- Speech Setup --------------------
recognizer = speech_recognition.Recognizer()

# Adjust recognizer settings for better phrase capture
recognizer.energy_threshold = 300  # Lower threshold for quieter speech
recognizer.dynamic_energy_threshold = True
recognizer.pause_threshold = 0.8  # Wait longer for pauses between words
recognizer.phrase_threshold = 0.3  # Less sensitive to quiet audio
recognizer.non_speaking_duration = 0.8  # Wait longer before stopping

speaker = None
tts_available = False  # Declare global variable here

def init_tts():
    """
    Try to initialize different TTS (Text-to-Speech) engines
    We try multiple engines because some might not work on all systems
    Returns: True if successful, False if all engines fail
    """
    global speaker, tts_available
    
    speaker = None
    tts_available = False
    
    # List of TTS engines to try (in order of preference)
    tts_engines = ['sapi5', 'espeak', 'nsss']  # sapi5=Windows, espeak=Linux, nsss=Mac
    
    for engine_name in tts_engines:
        try:
            print(f"Trying TTS engine: {engine_name}")
            # Try to initialize the engine
            test_speaker = tts.init(driverName=engine_name)
            
            # If successful, configure it
            speaker = test_speaker
            speaker.setProperty('rate', 150)  # Set speech speed (words per minute)
            
            # Try to set a voice (some engines support multiple voices)
            voices = speaker.getProperty('voices')
            if voices:
                speaker.setProperty('voice', voices[0].id)
                print(f"✅ TTS engine {engine_name} initialized successfully")
            else:
                print(f"✅ TTS engine {engine_name} initialized (no voice selection)")
            
            tts_available = True
            return True
            
        except Exception as e:
            print(f"❌ TTS engine {engine_name} failed: {e}")
            continue
    
    print("❌ All TTS engines failed. Using text-only mode.")
    return False

# Initialize TTS at startup
init_tts()

# ==============================================================================
# SPEECH OUTPUT FUNCTIONS
# ==============================================================================
# These functions handle converting text to speech using different methods

def speak(text):
    global tts_available, speaker
    
    print(f"🔊 Assistant: {text}")  # Always show in console first
    
    # Try Google TTS with pygame first
    if speak_google(text):
        return True
    
    print("📝 Pygame Google TTS failed, trying simple method...")
    
    # Try simple Google TTS with system audio
    if speak_google_simple(text):
        return True
    
    print("📝 Google TTS failed, trying fallback methods...")
    
    # Try fallback methods
    if speak_fallback(text):
        return True
    
    print("📝 All TTS methods failed - text-only mode")
    return False

def listen():
    try:
        with speech_recognition.Microphone() as mic:
            print("Listening...")
            recognizer.adjust_for_ambient_noise(mic, duration=0.3)  # Slightly longer adjustment
            # Increased timeout and phrase_time_limit for longer commands
            audio = recognizer.listen(mic, timeout=6, phrase_time_limit=8)
            text = recognizer.recognize_google(audio).lower()
            print(f"You said: {text}")
            return text
    except Exception as e:
        print(f"Voice recognition error: {e}")
        print("Falling back to text input...")
        return listen_text()

def listen_text():
    """Fallback text input when voice fails"""
    try:
        text = input("Type your command (or 'cancel' to skip): ").lower().strip()
        if text == 'cancel':
            return ""
        return text
    except KeyboardInterrupt:
        return "quit"

# -------------------- Task Functions --------------------
todo_list = ["Go shopping", "Clean room", "Record video"]

def create_note():
    speak("What do you want to write onto your note?")
    note = listen()
    
    if not note:
        speak("I didn't hear anything. Please try again.")
        return

    speak("Choose a filename!")
    filename = listen()
    
    if not filename:
        speak("I didn't hear a filename. Using default name 'note'.")
        filename = "note"

    try:
        # Clean filename
        filename = "".join(c for c in filename if c.isalnum() or c in (' ', '-', '_')).rstrip()
        filename = filename.replace(' ', '_')
        
        with open(f"{filename}.txt", "w") as f:
            f.write(note)
        speak(f"I successfully created the note {filename}")
    except Exception as e:
        speak(f"Sorry, I couldn't create the note. Error: {str(e)}")

def add_todo_from_command(command):
    """Extract todo item directly from add command"""
    command_lower = command.lower().strip()
    
    # List of phrases to remove from the beginning
    start_phrases = ["please add ", "add ", "can you add ", "i need to add ", "put ", "create "]
    # List of phrases to remove from anywhere
    remove_phrases = [" to my list", " to the list", " to my todo list", " to my to do list", 
                     " on my list", " in my list", " to my tasks", " to tasks"]
    
    item = command
    
    # Remove starting command phrases
    for phrase in start_phrases:
        if command_lower.startswith(phrase):
            item = command[len(phrase):].strip()
            break
    
    # Remove ending phrases
    item_lower = item.lower()
    for phrase in remove_phrases:
        if phrase in item_lower:
            # Find the position and remove it
            pos = item_lower.find(phrase)
            item = item[:pos] + item[pos + len(phrase):]
    
    # Clean up and format
    item = item.strip()
    if len(item) > 2:
        return item.title()
    return None

def add_todo():
    speak("What todo do you want to add?")
    item = listen()
    
    if not item:
        speak("I didn't hear anything. Skipping todo addition.")
        return
    
    # Check if the user is trying to do something else instead of adding a todo
    question_words = ['what', 'show', 'list', 'read', 'tell', 'display', 'how', 'when', 'where', 'why', 'who']
    cancel_words = ['cancel', 'skip', 'never mind', 'nevermind', 'nothing', 'no', 'stop']
    
    item_lower = item.lower()
    item_words = item_lower.split()
    
    # Check if user wants to cancel
    if any(word in item_lower for word in cancel_words):
        speak("Okay, I won't add anything to your todo list.")
        return
    
    # Check if the user is asking a question instead of adding a todo
    if any(word in item_words for word in question_words):
        speak("It looks like you're asking a question instead of adding a todo. Let me help with that.")
        # Process their input as a new command using the global assistant
        main_assistant = globals().get('main_assistant')
        if main_assistant:
            main_assistant.get_response(item)
        return
    
    # Remove common prefixes that might be included
    prefixes_to_remove = ["add", "todo", "task", "to", "my", "list", "new", "create"]
    words = item_words[:]  # Copy the list
    
    # Remove prefix words if they appear at the start
    while words and words[0] in prefixes_to_remove:
        words.pop(0)
    
    if words:
        clean_item = " ".join(words).strip().title()
        if len(clean_item) > 2:  # Make sure it's not just one letter
            todo_list.append(clean_item)
            speak(f"I added {clean_item} to your todo list.")
            print(f"✅ Added: {clean_item}")
        else:
            speak("That seems too short for a todo item. Please try again with a longer description.")
    else:
        speak("I couldn't understand what you want to add. Please try again.")
        
def add_todo_with_item(item_text):
    """Add todo item directly from the command"""
    # Clean up the item text
    words = item_text.lower().split()
    
    # Remove command words
    command_words = ["add", "todo", "task", "to", "my", "list", "new"]
    clean_words = [word for word in words if word not in command_words]
    
    if clean_words:
        clean_item = " ".join(clean_words).title()
        todo_list.append(clean_item)
        speak(f"I added {clean_item} to your todo list.")
        print(f"✅ Added: {clean_item}")
    else:
        add_todo()  # Fall back to asking for input

def show_todos():
    print("=== TODO LIST ===")  # Always show in console
    if not todo_list:
        message = "Your to do list is empty."
        print(message)
        speak(message)
    else:
        message = f"You have {len(todo_list)} items on your to do list:"
        print(message)
        speak(message)
        
        for i, item in enumerate(todo_list, 1):
            item_text = f"{i}. {item}"
            print(item_text)
            speak(item_text)
    print("=================")  # Visual separator

def hello():
    greetings = [
        "Hello, what can I do for you?",
        "Hi there! How can I help?",
        "Hey! What would you like me to do?",
        "Hello! I'm ready to assist you."
    ]
    speak(random.choice(greetings))

def remove_todo():
    if not todo_list:
        speak("Your todo list is empty. There's nothing to remove.")
        return
    
    speak("What would you like to remove from your todo list?")
    item_to_remove = listen()
    
    if not item_to_remove:
        speak("I didn't hear anything. Skipping removal.")
        return
    
    # Check if user wants to cancel
    cancel_words = ['cancel', 'skip', 'never mind', 'nevermind', 'nothing', 'no', 'stop']
    if any(word in item_to_remove.lower() for word in cancel_words):
        speak("Okay, I won't remove anything from your todo list.")
        return
    
    # Try to find matching items
    item_lower = item_to_remove.lower()
    matches = []
    
    for i, todo_item in enumerate(todo_list):
        if item_lower in todo_item.lower() or todo_item.lower() in item_lower:
            matches.append((i, todo_item))
    
    if not matches:
        speak(f"I couldn't find '{item_to_remove}' in your todo list. Let me show you what's on your list.")
        show_todos()
        return
    
    if len(matches) == 1:
        # Exact match found
        index, matched_item = matches[0]
        todo_list.pop(index)
        speak(f"I removed '{matched_item}' from your todo list.")
        print(f"✅ Removed: {matched_item}")
    else:
        # Multiple matches - ask for clarification
        speak("I found multiple items that match. Which one would you like to remove?")
        for i, (_, item) in enumerate(matches):
            speak(f"{i + 1}. {item}")
        
        speak("Say the number of the item you want to remove, or say cancel.")
        choice = listen()
        
        try:
            choice_num = int(choice) - 1
            if 0 <= choice_num < len(matches):
                index, matched_item = matches[choice_num]
                todo_list.pop(index)
                speak(f"I removed '{matched_item}' from your todo list.")
                print(f"✅ Removed: {matched_item}")
            else:
                speak("That number is not valid. Nothing was removed.")
        except (ValueError, TypeError):
            if 'cancel' in choice.lower():
                speak("Okay, nothing was removed.")
            else:
                speak("I didn't understand the number. Nothing was removed.")

def remove_todo_by_number():
    if not todo_list:
        speak("Your todo list is empty. There's nothing to remove.")
        return
    
    speak("Which item number would you like to remove?")
    number_input = listen()
    
    if not number_input:
        speak("I didn't hear a number. Skipping removal.")
        return
    
    try:
        # Convert word numbers to digits
        word_to_number = {
            'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5',
            'six': '6', 'seven': '7', 'eight': '8', 'nine': '9', 'ten': '10',
            'first': '1', 'second': '2', 'third': '3', 'fourth': '4', 'fifth': '5'
        }
        
        # Replace word numbers with digits
        input_lower = number_input.lower()
        for word, digit in word_to_number.items():
            if word in input_lower:
                number_input = digit
                break
        
        # Extract number from input
        import re
        numbers = re.findall(r'\d+', number_input)
        if not numbers:
            speak("I didn't hear a valid number. Please try again.")
            return
        
        item_num = int(numbers[0]) - 1
        if 0 <= item_num < len(todo_list):
            removed_item = todo_list.pop(item_num)
            speak(f"I removed item {item_num + 1}: {removed_item}")
            print(f"✅ Removed: {removed_item}")
        else:
            speak(f"Item number {item_num + 1} doesn't exist. You have {len(todo_list)} items on your list.")
            
    except (ValueError, IndexError):
        speak("I didn't understand the number. Please try again.")

def clear_todos():
    if not todo_list:
        speak("Your todo list is already empty.")
        return
    
    item_count = len(todo_list)
    speak(f"Are you sure you want to clear all {item_count} items from your todo list? Say yes to confirm or no to cancel.")
    confirmation = listen()
    
    if confirmation and ('yes' in confirmation.lower() or 'confirm' in confirmation.lower()):
        todo_list.clear()
        speak("I've cleared all items from your todo list.")
        print("✅ Todo list cleared")
    else:
        speak("Okay, I won't clear your todo list.")

def quit_assistant():
    farewells = ["Goodbye!", "See you later!", "Have a great day!", "Bye bye!"]
    speak(random.choice(farewells))
    sys.exit(0)

# Map intent tags to functions
intent_methods = {
    "greeting": hello,
    "create_note": create_note,
    "add_todo": add_todo,
    "show_todos": show_todos,
    "remove_todo": remove_todo,
    "remove_by_number": remove_todo_by_number,
    "clear_todos": clear_todos,
    "exit": quit_assistant
}

# -------------------- Intent Classification --------------------
class VoiceAssistant:
    def __init__(self, intents_file):
        self.intents_file = intents_file
        self.intents = self.load_intents()
        self.lemmatizer = WordNetLemmatizer()
        self.stop_words = set(stopwords.words('english'))
        self.model = None
        self.vectorizer = None
        
    def load_intents(self):
        try:
            with open(self.intents_file, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"Error: {self.intents_file} not found!")
            return {"intents": []}
    
    def preprocess_text(self, text):
        # Convert to lowercase and handle common variations
        text = text.lower()
        
        # Handle common variations and contractions
        replacements = {
            "what's": "what is",
            "what're": "what are", 
            "i'm": "i am",
            "to-do": "todo",
            "to do": "todo",
            "to dos": "todos",
            "to-dos": "todos",
        }
        
        for old, new in replacements.items():
            text = text.replace(old, new)
        
        # Remove punctuation
        text = text.translate(str.maketrans('', '', string.punctuation))
        
        # Tokenize
        tokens = word_tokenize(text)
        
        # Remove stop words but keep important words for todos
        important_words = {'what', 'show', 'list', 'my', 'todos', 'tasks', 'todo', 'task'}
        tokens = [self.lemmatizer.lemmatize(token) for token in tokens 
                 if (token not in self.stop_words or token in important_words) and len(token) > 1]
        
        return ' '.join(tokens)
    
    def prepare_training_data(self):
        patterns = []
        labels = []
        
        for intent in self.intents['intents']:
            for pattern in intent['patterns']:
                patterns.append(self.preprocess_text(pattern))
                labels.append(intent['tag'])
        
        return patterns, labels
    
    def train_model(self):
        print("Training model...")
        patterns, labels = self.prepare_training_data()
        
        if not patterns:
            print("No training data found!")
            return False
        
        # Create a pipeline with TF-IDF vectorizer and Naive Bayes classifier
        self.model = Pipeline([
            ('tfidf', TfidfVectorizer(ngram_range=(1, 2), max_features=1000)),
            ('classifier', MultinomialNB(alpha=0.1))
        ])
        
        # Train the model
        self.model.fit(patterns, labels)
        print(f"Model trained successfully with {len(patterns)} patterns!")
        return True
    
    def save_model(self, filename="voice_assistant_model.pkl"):
        if self.model:
            with open(filename, 'wb') as f:
                pickle.dump(self.model, f)
            print(f"Model saved as {filename}")
    
    def load_model(self, filename="voice_assistant_model.pkl"):
        try:
            with open(filename, 'rb') as f:
                self.model = pickle.load(f)
            print(f"Model loaded from {filename}")
            return True
        except FileNotFoundError:
            print(f"Model file {filename} not found")
            return False
        except Exception as e:
            print(f"Error loading model: {e}")
            return False
    
    def predict_intent(self, text):
        if not self.model:
            return "unknown"
        
        processed_text = self.preprocess_text(text)
        print(f"Processed text: '{processed_text}'")  # Debug info
        
        # Special handling for specific commands that might be misclassified
        text_lower = text.lower().strip()
        
        # Force delete/remove commands - more comprehensive detection
        delete_words = ['delete', 'remove', 'clear']
        has_delete_word = any(word in text_lower for word in delete_words)
        
        if has_delete_word:
            # Check for clear all commands
            if any(phrase in text_lower for phrase in ['clear', 'delete all', 'remove all', 'clear my', 'clear todo', 'clear list']):
                print("🎯 Detected 'clear' command - forcing clear_todos intent")
                return "clear_todos"
            
            # Check for number-based removal - expanded detection
            number_indicators = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '0', 
                               'first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth', 'ninth', 'tenth',
                               'number', 'item number', 'item 1', 'item 2', 'item 3', 'item 4', 'item 5',
                               'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten']
            
            if any(indicator in text_lower for indicator in number_indicators):
                print("🎯 Detected 'remove by number' command - forcing remove_by_number intent")
                return "remove_by_number"
            
            # Any other delete/remove command
            print("🎯 Detected 'remove/delete' command - forcing remove_todo intent")
            return "remove_todo"
        
        # Force add commands
        if text_lower.startswith('add ') and ('todo' in text_lower or 'task' in text_lower or 'list' in text_lower):
            print("🎯 Detected 'add' command - forcing add_todo intent")
            return "add_todo"
        
        if not processed_text:
            return "unknown"
        
        try:
            prediction = self.model.predict([processed_text])[0]
            probabilities = self.model.predict_proba([processed_text])[0]
            confidence = max(probabilities)
            
            print(f"Top predictions: {dict(zip(self.model.classes_, probabilities))}")  # Debug info
            
            # Lower confidence threshold for better recognition
            if confidence > 0.2:
                return prediction
            else:
                return "unknown"
        except Exception as e:
            print(f"Prediction error: {e}")
            return "unknown"
    
    def get_response(self, message):
        if not message.strip():
            speak("I didn't hear anything. Please try again.")
            return
        
        intent = self.predict_intent(message)
        print(f"🎯 Predicted intent: {intent}")
        
        if intent in intent_methods:
            print(f"📞 Calling function: {intent}")
            try:
                # Special handling for add_todo - try to extract item from command first
                if intent == "add_todo":
                    # Check if the original message contains the item to add
                    message_lower = message.lower().strip()
                    add_triggers = ["add ", "please add ", "can you add ", "put ", "create "]
                    
                    has_add_trigger = any(message_lower.startswith(trigger) for trigger in add_triggers)
                    
                    if has_add_trigger:
                        extracted_item = add_todo_from_command(message)
                        print(f"🔍 Extracted item: '{extracted_item}'")  # Debug
                        
                        if extracted_item and len(extracted_item.split()) >= 2:  # At least 2 words
                            todo_list.append(extracted_item)
                            speak(f"I added {extracted_item} to your todo list.")
                            print(f"✅ Added: {extracted_item}")
                        else:
                            print("🔄 Item too short or extraction failed, asking for input")
                            # Fall back to asking for input
                            intent_methods[intent]()
                    else:
                        # No add trigger found, use normal flow
                        intent_methods[intent]()
                else:
                    intent_methods[intent]()
                print(f"✅ Function {intent} completed successfully")
            except Exception as e:
                print(f"❌ Error executing {intent}: {e}")
                speak(f"Sorry, I had trouble with that command: {str(e)}")
        else:
            responses = [
                "Sorry, I didn't understand that.",
                "I'm not sure what you mean. Could you try rephrasing?",
                "I didn't catch that. Try saying hello, create note, add todo, show todos, or goodbye."
            ]
            speak(random.choice(responses))

# -------------------- Initialize Assistant --------------------
def initialize_assistant():
    # Check if intents.json exists
    if not os.path.exists("intents.json"):
        print("Error: intents.json file not found!")
        print("Creating a default intents.json file...")
        create_default_intents()
    
    assistant = VoiceAssistant("intents.json")
    
    # Force retrain if intents file is newer than model or if model fails to load
    model_file = "voice_assistant_model.pkl"
    retrain_needed = False
    
    if os.path.exists("intents.json") and os.path.exists(model_file):
        intents_time = os.path.getmtime("intents.json")
        model_time = os.path.getmtime(model_file)
        if intents_time > model_time:
            print("Intents file is newer than model. Retraining...")
            retrain_needed = True
    
    # Try to load existing model
    if not retrain_needed and assistant.load_model():
        return assistant
    
    # Train new model if loading failed or retrain needed
    print("Training model with updated patterns...")
    if assistant.train_model():
        assistant.save_model()
        return assistant
    
    print("Failed to initialize assistant")
    return None

def create_default_intents():
    """Create a default intents.json file if it doesn't exist"""
    default_intents = {
        "intents": [
            {
                "tag": "greeting",
                "patterns": [
                    "hello", "hi", "hey", "good morning", "good evening", "good afternoon",
                    "greetings", "what's up", "howdy", "yo", "sup"
                ]
            },
            {
                "tag": "create_note",
                "patterns": [
                    "create a note", "make a note", "write a note", "take a note",
                    "note this down", "write this down", "create note", "make note",
                    "new note", "add note"
                ]
            },
            {
                "tag": "add_todo",
                "patterns": [
                    "add todo", "add to do", "new task", "add task", "create task",
                    "add to my list", "put on my list", "todo", "add item",
                    "new todo", "add to todo list", "add wash the car",
                    "add something to my list", "add new todo", "add new task",
                    "I need to add", "can you add", "please add",
                    "add buy milk", "add clean house", "add go shopping",
                    "add call mom", "add finish project", "add exercise",
                    "add wash the car to my todo list", "add clean room to my list",
                    "put wash car on my todo list", "I want to add"
                ]
            },
            {
                "tag": "show_todos",
                "patterns": [
                    "show todos", "show tasks", "what's on my list", "todo list",
                    "my tasks", "list todos", "show my todos", "what tasks do i have",
                    "check my list", "view todos", "what are my todos", "what are my tasks",
                    "read my todos", "read my tasks", "show my list", "display todos",
                    "display tasks", "list my todos", "list my tasks", "what's my list",
                    "what do i have to do", "show to do list", "show to-do list",
                    "read my to do list", "read my to-do list", "what are my to dos",
                    "what are my to-dos", "show me my todos", "tell me my todos",
                    "what's on my todo list", "what's on my to do list"
                ]
            },
            {
                "tag": "remove_todo",
                "patterns": [
                    "remove todo", "delete todo", "remove task", "delete task",
                    "remove from my list", "delete from my list", "take off my list",
                    "remove item", "delete item", "remove from todo list",
                    "delete from todo list", "remove record video", "delete record video",
                    "remove wash car", "delete wash car", "remove buy milk", "delete buy milk",
                    "take record video off my list", "remove record video from my todo list",
                    "delete record video from my list", "I finished", "mark as done",
                    "completed", "done with", "finished with"
                ]
            },
            {
                "tag": "remove_by_number",
                "patterns": [
                    "remove number", "delete number", "remove item number", "delete item number",
                    "remove 1", "remove 2", "remove 3", "remove 4", "remove 5",
                    "delete 1", "delete 2", "delete 3", "delete 4", "delete 5",
                    "remove first item", "remove second item", "remove third item",
                    "delete first item", "delete second item", "delete third item"
                ]
            },
            {
                "tag": "clear_todos",
                "patterns": [
                    "clear todo list", "clear my list", "delete all todos", "remove all todos",
                    "clear all tasks", "delete all tasks", "empty my list", "clear everything",
                    "delete everything", "remove everything", "start fresh", "clear list"
                ]
            },
            {
                "tag": "exit",
                "patterns": [
                    "goodbye", "bye", "exit", "quit", "stop", "end", "close",
                    "see you later", "farewell", "that's all", "done"
                ]
            }
        ]
    }
    
    with open("intents.json", "w") as f:
        json.dump(default_intents, f, indent=2)
    print("Default intents.json created successfully!")

# -------------------- Main Loop --------------------
def main():
    global main_assistant  # Make assistant available globally for the add_todo function
    
    main_assistant = initialize_assistant()
    if not main_assistant:
        return
    
    print("🎙️ Voice Assistant is running. Speak your command or type if voice fails...")
    
    # Give a proper startup message with a pause
    startup_msg = "Voice assistant is ready. What can I do for you?"
    print(f"🔊 Assistant: {startup_msg}")
    
    if speaker and tts_available:
        try:
            speaker.say(startup_msg)
            speaker.runAndWait()
            print("✅ TTS is working")
        except Exception as e:
            print(f"⚠️ TTS failed on startup: {e}")
            print("📝 Continuing in text-only mode")
    else:
        print("📝 Running in text-only mode")
        try_windows_speech(startup_msg)
    
    consecutive_errors = 0
    max_consecutive_errors = 3
    
    while True:
        try:
            message = listen()
            
            if message:
                consecutive_errors = 0
                main_assistant.get_response(message)
            else:
                consecutive_errors += 1
                if consecutive_errors >= max_consecutive_errors:
                    speak("I'm having trouble hearing you. Switching to text input.")
                    message = listen_text()
                    if message:
                        main_assistant.get_response(message)
                    consecutive_errors = 0
                    
        except KeyboardInterrupt:
            print("\nShutting down...")
            speak("Goodbye!")
            if speaker:
                try:
                    speaker.stop()
                except:
                    pass
            break
        except Exception as e:
            print(f"Unexpected error: {e}")
            print("Switching to text input...")
            message = listen_text()
            if message:
                main_assistant.get_response(message)

if __name__ == "__main__":
    main() 