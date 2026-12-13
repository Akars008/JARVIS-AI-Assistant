import sys
import subprocess
import datetime
import os
import re
import time
import webbrowser
import ast
import operator

# ============================================================
# AUDIO SETUP
# ============================================================

import pyaudiowpatch
sys.modules["pyaudio"] = pyaudiowpatch

import speech_recognition as sr
import ollama
import pyttsx3

from pycaw.pycaw import AudioUtilities

# Persistent memory
from memory import search_memory, save_memory


# ============================================================
# SETTINGS
# ============================================================

MODEL = "qwen3:4b"
VOICE_RATE = 210

conversation = []

SYSTEM_PROMPT = """
You are JARVIS, a personal AI assistant.

Be intelligent, helpful, friendly and concise.
Your answers will be spoken aloud.

Do not use emojis.
Do not use unnecessary markdown.
Keep normal answers short.
Only give detailed answers when the user asks for detail.

You have access to persistent memory from previous conversations.
Use that memory when it is relevant.

Do not claim to remember something unless it is actually
provided in the conversation or retrieved from memory.
"""


# ============================================================
# SPEECH OUTPUT
# ============================================================

def speak(text):

    print("JARVIS:", text)

    try:

        text = str(text)

        # Remove Qwen thinking sections
        text = re.sub(
            r"<think>.*?</think>",
            "",
            text,
            flags=re.DOTALL | re.IGNORECASE
        )

        # Remove emojis / unusual Unicode
        text = re.sub(
            r"[^\x00-\x7F]+",
            "",
            text
        )

        text = " ".join(text.split())

        if not text:
            return

        engine = pyttsx3.init("sapi5")

        engine.setProperty(
            "rate",
            VOICE_RATE
        )

        engine.setProperty(
            "volume",
            1.0
        )

        engine.say(text)
        engine.runAndWait()
        engine.stop()

    except Exception as e:

        print(
            "VOICE ERROR:",
            e
        )


# ============================================================
# MICROPHONE
# ============================================================

recognizer = sr.Recognizer()

# More tolerant microphone settings
recognizer.energy_threshold = 300
recognizer.dynamic_energy_threshold = True

# Wait longer before deciding speech has ended
recognizer.pause_threshold = 1.8

# Amount of silence kept around speech
recognizer.non_speaking_duration = 0.8

# Maximum time allowed while waiting
recognizer.operation_timeout = 15


def listen():

    try:

        with sr.Microphone() as source:

            print()
            print("Listening...")

            # Short calibration
            recognizer.adjust_for_ambient_noise(
                source,
                duration=0.3
            )

            print("Speak now...")

            audio = recognizer.listen(
                source,
                timeout=10,
                phrase_time_limit=15
            )

        print(
            "Converting speech..."
        )

        text = recognizer.recognize_google(
            audio
        )

        print(
            "Heard:",
            text
        )

        return text.lower().strip()

    except sr.WaitTimeoutError:

        print(
            "No speech detected."
        )

        return ""

    except sr.UnknownValueError:

        print(
            "Could not understand the audio."
        )

        return ""

    except sr.RequestError:

        print(
            "Speech recognition needs "
            "an internet connection."
        )

        return ""

    except Exception as e:

        print(
            "MICROPHONE ERROR:",
            e
        )

        return ""


# ============================================================
# VOLUME CONTROL
# ============================================================

def get_volume():

    devices = AudioUtilities.GetSpeakers()

    return devices.EndpointVolume


def volume_up():

    volume = get_volume()

    current = (
        volume.GetMasterVolumeLevelScalar()
    )

    volume.SetMasterVolumeLevelScalar(
        min(current + 0.10, 1.0),
        None
    )


def volume_down():

    volume = get_volume()

    current = (
        volume.GetMasterVolumeLevelScalar()
    )

    volume.SetMasterVolumeLevelScalar(
        max(current - 0.10, 0.0),
        None
    )


def volume_mute():

    get_volume().SetMute(
        1,
        None
    )


def volume_unmute():

    get_volume().SetMute(
        0,
        None
    )


# ============================================================
# GOOGLE SEARCH
# ============================================================

def google_search(query):

    if not query:

        speak(
            "What should I search for?"
        )

        return

    speak(
        "Searching Google."
    )

    url = (
        "https://www.google.com/search?q="
        + query.replace(" ", "+")
    )

    webbrowser.open(url)


# ============================================================
# YOUTUBE SEARCH
# ============================================================

def youtube_search(query):

    if not query:

        speak(
            "What should I search for on YouTube?"
        )

        return

    speak(
        "Searching YouTube."
    )

    url = (
        "https://www.youtube.com/results?search_query="
        + query.replace(" ", "+")
    )

    webbrowser.open(url)


# ============================================================
# CALCULATOR
# ============================================================

operators = {

    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg

}


def calculate(expression):

    try:

        expression = expression.lower()

        expression = expression.replace(
            "×",
            "*"
        )

        expression = expression.replace(
            "÷",
            "/"
        )

        expression = expression.replace(
            "x",
            "*"
        )

        tree = ast.parse(
            expression,
            mode="eval"
        )

        def evaluate(node):

            if isinstance(
                node,
                ast.Constant
            ):

                if isinstance(
                    node.value,
                    (int, float)
                ):

                    return node.value

                raise ValueError

            if isinstance(
                node,
                ast.BinOp
            ):

                left = evaluate(
                    node.left
                )

                right = evaluate(
                    node.right
                )

                operation = operators.get(
                    type(node.op)
                )

                if operation is None:

                    raise ValueError

                return operation(
                    left,
                    right
                )

            if isinstance(
                node,
                ast.UnaryOp
            ):

                value = evaluate(
                    node.operand
                )

                operation = operators.get(
                    type(node.op)
                )

                if operation is None:

                    raise ValueError

                return operation(
                    value
                )

            raise ValueError

        return evaluate(
            tree.body
        )

    except Exception:

        return None


# ============================================================
# WINDOWS / APP COMMANDS
# ============================================================

def handle_command(command):

    command = command.lower().strip()

    # --------------------------------------------------------
    # OPERA GX
    # --------------------------------------------------------

    if (
        "open opera" in command
        or "launch opera" in command
        or "start opera" in command
    ):

        speak(
            "Opening Opera GX."
        )

        try:

            subprocess.Popen(
                r"C:\Users\Akarsh\AppData\Local\Programs\Opera GX\opera.exe"
            )

        except Exception as e:

            print(
                "OPERA ERROR:",
                e
            )

        return True

    # --------------------------------------------------------
    # STEAM
    # --------------------------------------------------------

    if (
        "open steam" in command
        or "launch steam" in command
        or "start steam" in command
    ):

        speak(
            "Opening Steam."
        )

        try:

            os.startfile(
                "steam://open/main"
            )

        except Exception as e:

            print(
                "STEAM ERROR:",
                e
            )

        return True

    # --------------------------------------------------------
    # FILE EXPLORER
    # --------------------------------------------------------

    if (
        "open file explorer" in command
        or "open explorer" in command
        or "open files" in command
    ):

        speak(
            "Opening File Explorer."
        )

        subprocess.Popen(
            "explorer.exe"
        )

        return True

    # --------------------------------------------------------
    # NOTEPAD
    # --------------------------------------------------------

    if "open notepad" in command:

        speak(
            "Opening Notepad."
        )

        subprocess.Popen(
            "notepad.exe"
        )

        return True

    # --------------------------------------------------------
    # CALCULATOR APP
    # --------------------------------------------------------

    if (
        "open calculator" in command
        or "open calc" in command
    ):

        speak(
            "Opening Calculator."
        )

        subprocess.Popen(
            "calc.exe"
        )

        return True

    # --------------------------------------------------------
    # YOUTUBE
    # --------------------------------------------------------

    if command in [
        "open youtube",
        "launch youtube",
        "start youtube"
    ]:

        speak(
            "Opening YouTube."
        )

        webbrowser.open(
            "https://www.youtube.com"
        )

        return True

    # --------------------------------------------------------
    # GOOGLE
    # --------------------------------------------------------

    if command in [
        "open google",
        "launch google",
        "start google"
    ]:

        speak(
            "Opening Google."
        )

        webbrowser.open(
            "https://www.google.com"
        )

        return True

    # --------------------------------------------------------
    # GMAIL
    # --------------------------------------------------------

    if command in [
        "open gmail",
        "open mail",
        "launch gmail"
    ]:

        speak(
            "Opening Gmail."
        )

        webbrowser.open(
            "https://mail.google.com"
        )

        return True

    # --------------------------------------------------------
    # GITHUB
    # --------------------------------------------------------

    if command in [
        "open github",
        "launch github"
    ]:

        speak(
            "Opening GitHub."
        )

        webbrowser.open(
            "https://github.com"
        )

        return True

    # --------------------------------------------------------
    # WHATSAPP
    # --------------------------------------------------------

    if (
        command == "open whatsapp"
        or command == "open whatsapp web"
    ):

        speak(
            "Opening WhatsApp."
        )

        webbrowser.open(
            "https://web.whatsapp.com"
        )

        return True

    # --------------------------------------------------------
    # CHATGPT
    # --------------------------------------------------------

    if (
        command == "open chatgpt"
        or command == "launch chatgpt"
    ):

        speak(
            "Opening ChatGPT."
        )

        webbrowser.open(
            "https://chatgpt.com"
        )

        return True

    # --------------------------------------------------------
    # GOOGLE SEARCH
    # --------------------------------------------------------

    if command.startswith(
        "search google for "
    ):

        query = command[
            len("search google for "):
        ]

        google_search(
            query
        )

        return True

    if command.startswith(
        "google "
    ):

        query = command[
            len("google "):
        ]

        google_search(
            query
        )

        return True

    # --------------------------------------------------------
    # YOUTUBE SEARCH
    # --------------------------------------------------------

    if command.startswith(
        "search youtube for "
    ):

        query = command[
            len("search youtube for "):
        ]

        youtube_search(
            query
        )

        return True

    if command.startswith(
        "youtube search "
    ):

        query = command[
            len("youtube search "):
        ]

        youtube_search(
            query
        )

        return True

    # --------------------------------------------------------
    # TIME
    # --------------------------------------------------------

    if (
        "what time is it" in command
        or "tell me the time" in command
        or command == "time"
    ):

        current_time = (
            datetime.datetime.now()
            .strftime("%I:%M %p")
        )

        speak(
            f"The time is {current_time}."
        )

        return True

    # --------------------------------------------------------
    # DATE
    # --------------------------------------------------------

    if (
        "what is today's date" in command
        or "what is the date" in command
        or "tell me today's date" in command
        or command == "date"
    ):

        current_date = (
            datetime.datetime.now()
            .strftime("%A, %d %B %Y")
        )

        speak(
            f"Today is {current_date}."
        )

        return True

    # --------------------------------------------------------
    # VOLUME UP
    # --------------------------------------------------------

    if (
        "volume up" in command
        or "increase volume" in command
        or "turn up the volume" in command
        or "turn the volume up" in command
        or "make it louder" in command
    ):

        try:

            volume_up()

            speak(
                "Volume increased."
            )

        except Exception as e:

            print(
                "VOLUME ERROR:",
                e
            )

        return True

    # --------------------------------------------------------
    # VOLUME DOWN
    # --------------------------------------------------------

    if (
        "volume down" in command
        or "decrease volume" in command
        or "turn down the volume" in command
        or "turn the volume down" in command
        or "make it quieter" in command
    ):

        try:

            volume_down()

            speak(
                "Volume decreased."
            )

        except Exception as e:

            print(
                "VOLUME ERROR:",
                e
            )

        return True

    # --------------------------------------------------------
    # MUTE
    # --------------------------------------------------------

    if (
        command == "mute"
        or "mute volume" in command
        or "mute the volume" in command
    ):

        try:

            volume_mute()

            print(
                "JARVIS: Muted."
            )

        except Exception as e:

            print(
                "VOLUME ERROR:",
                e
            )

        return True

    # --------------------------------------------------------
    # UNMUTE
    # --------------------------------------------------------

    if (
        command == "unmute"
        or "unmute volume" in command
        or "unmute the volume" in command
    ):

        try:

            volume_unmute()

            speak(
                "Audio restored."
            )

        except Exception as e:

            print(
                "VOLUME ERROR:",
                e
            )

        return True

    # --------------------------------------------------------
    # CALCULATE
    # --------------------------------------------------------

    if command.startswith(
        "calculate "
    ):

        expression = command[
            len("calculate "):
        ]

        result = calculate(
            expression
        )

        if result is None:

            speak(
                "I could not calculate that."
            )

        else:

            speak(
                f"The answer is {result}."
            )

        return True

    # --------------------------------------------------------
    # SIMPLE MATH
    # --------------------------------------------------------

    if command.startswith(
        "what is "
    ):

        expression = command[
            len("what is "):
        ]

        if re.fullmatch(
            r"[0-9+\-*/(). x×÷%]+",
            expression
        ):

            result = calculate(
                expression
            )

            if result is not None:

                speak(
                    f"The answer is {result}."
                )

                return True

    return False


# ============================================================
# QWEN + PERSISTENT MEMORY
# ============================================================

def ask_qwen(user_text):

    global conversation

    # --------------------------------------------------------
    # SEARCH LONG-TERM MEMORY
    # --------------------------------------------------------

    memories = search_memory(
        user_text,
        limit=3
    )

    memory_text = ""

    if memories:

        memory_text = (
            "\n\nRelevant memories from "
            "previous conversations:\n"
        )

        for memory in memories:

            memory_text += (
                "\n" + memory
            )

    # --------------------------------------------------------
    # CURRENT SESSION MEMORY
    # --------------------------------------------------------

    conversation.append(
        {
            "role": "user",
            "content": user_text
        }
    )

    conversation = conversation[-10:]

    # --------------------------------------------------------
    # SEND TO QWEN
    # --------------------------------------------------------

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
            + memory_text
        }
    ]

    messages.extend(
        conversation
    )

    try:

        print(
            "Asking Qwen3..."
        )

        response = ollama.chat(
            model=MODEL,
            messages=messages
        )

        answer = response[
            "message"
        ][
            "content"
        ]

        # Remove Qwen thinking
        answer = re.sub(
            r"<think>.*?</think>",
            "",
            answer,
            flags=re.DOTALL | re.IGNORECASE
        ).strip()

        # Save current session
        conversation.append(
            {
                "role": "assistant",
                "content": answer
            }
        )

        # Save permanently
        save_memory(
            user_text,
            answer
        )

        return answer

    except Exception as e:

        print(
            "OLLAMA ERROR:",
            e
        )

        return (
            "I am having trouble "
            "connecting to my local brain."
        )


# ============================================================
# PROCESS COMMAND
# ============================================================

def process_command(command):

    command = command.lower().strip()

    if not command:

        return True

    # --------------------------------------------------------
    # EXIT
    # --------------------------------------------------------

    if command in [
        "exit",
        "quit",
        "goodbye",
        "stop",
        "close jarvis",
        "shutdown jarvis"
    ]:

        speak(
            "Goodbye, sir."
        )

        return False

    # --------------------------------------------------------
    # PC COMMAND
    # --------------------------------------------------------

    if handle_command(
        command
    ):

        return True

    # --------------------------------------------------------
    # AI COMMAND
    # --------------------------------------------------------

    answer = ask_qwen(
        command
    )

    speak(
        answer
    )

    return True


# ============================================================
# START JARVIS
# ============================================================

print()

print(
    "================================"
)

print(
    "        JARVIS IS ONLINE"
)

print(
    "================================"
)

print()

print(
    "Model:",
    MODEL
)

print(
    "Voice rate:",
    VOICE_RATE
)

print(
    "Persistent memory: ENABLED"
)

print()

speak(
    "JARVIS is online."
)


# ============================================================
# MAIN LOOP
# ============================================================

while True:

    try:

        print()

        print(
            "Waiting for wake word..."
        )

        command = listen()

        if not command:

            continue

        # ----------------------------------------------------
        # WAKE WORD
        # ----------------------------------------------------

        if (
            "jarvis" not in command
            and "hey jarvis" not in command
        ):

            continue

        # ----------------------------------------------------
        # REMOVE WAKE WORD
        # ----------------------------------------------------

        user_command = command.replace(
            "hey jarvis",
            ""
        )

        user_command = user_command.replace(
            "jarvis",
            ""
        )

        user_command = user_command.strip()

        # ----------------------------------------------------
        # DIRECT COMMAND
        # ----------------------------------------------------

        if user_command:

            print(
                "Command:",
                user_command
            )

            if not process_command(
                user_command
            ):

                break

            continue

        # ----------------------------------------------------
        # SECOND LISTEN
        # ----------------------------------------------------

        speak(
            "Yes, sir?"
        )

        user_command = listen()

        if not user_command:

            speak(
                "I didn't hear a command."
            )

            continue

        print(
            "You:",
            user_command
        )

        if not process_command(
            user_command
        ):

            break

    except KeyboardInterrupt:

        print()

        print(
            "JARVIS stopped."
        )

        break

    except Exception as e:

        print(
            "MAIN ERROR:",
            e
        )

        time.sleep(1)


print()

print(
    "JARVIS OFFLINE."
)