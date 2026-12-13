import sys
import pyaudiowpatch

sys.modules["pyaudio"] = pyaudiowpatch

import speech_recognition as sr

recognizer = sr.Recognizer()

print("Say something...")

with sr.Microphone() as source:
    audio = recognizer.listen(source, timeout=10, phrase_time_limit=5)

print("Microphone captured your voice!")