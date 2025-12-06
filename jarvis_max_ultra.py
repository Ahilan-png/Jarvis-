###############################################################
# JARVIS V36-G TITAN ULTRA-PLUS (2025)
# FINAL BUILD — ULTRA CINEMATIC “JARVIS PRIME” HUD
# BLOCK 1 — CORE ENGINE
###############################################################

###########################
# GLOBAL IMPORTS
###########################
import os, sys, time, json, random, math, threading
import numpy as np
import pygame
import cv2
import speech_recognition as sr
import pyttsx3
import sounddevice as sd
import openai
import psutil
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM


###########################
# CONFIGURATION
###########################
GEMINI_API_KEY = "AIzaSyBwbD5jwL7cZ_SudAYHBo7KptjqrF4aZLY"
openai.api_key = GEMINI_API_KEY

ASSISTANT_NAME = "Jarvis"
USER_NAME = "Sir"
WAKE_WORD = "jarvis"

VOICE_RATE = 155

CAMERA_WIDTH = 320
CAMERA_HEIGHT = 240

ENABLE_CAMERA = True
ENABLE_OBJECT_DETECTION = True
ENABLE_MOTION = True
ENABLE_GESTURES = True
ENABLE_QR = True
ENABLE_OFFLINE_AI = True

MEMORY_FILE = "memory.json"


###########################
# MEMORY SYSTEM
###########################
def load_memory():
    try:
        with open(MEMORY_FILE, "r") as f:
            return json.load(f)
    except:
        return {"facts": {}, "history": []}

def save_memory(mem):
    with open(MEMORY_FILE, "w") as f:
        json.dump(mem, f, indent=4)

def remember(key, value):
    memory["facts"][key] = value
    save_memory(memory)

def add_history(user_msg, jarvis_msg):
    memory["history"].append({"user": user_msg, "jarvis": jarvis_msg})
    save_memory(memory)

memory = load_memory()
###############################################################
# BLOCK 2 — AUDIO SYSTEM
# Wake Word • STT • TTS • Noise Reduction • Emotion • Volume Meter
###############################################################


###########################
# TEXT-TO-SPEECH ENGINE
###########################
engine = pyttsx3.init()
engine.setProperty("rate", VOICE_RATE)

def speak(text):
    """Speaks text out loud with Jarvis voice."""
    print(f"{ASSISTANT_NAME}: {text}")
    engine.say(text)
    engine.runAndWait()


###########################
# SPEECH RECOGNITION ENGINE
###########################
recognizer = sr.Recognizer()
mic = sr.Microphone()

def listen(no_prompt=False):
    """Listen once and return recognized text."""
    if not no_prompt:
        print("Listening...")

    with mic as source:
        recognizer.adjust_for_ambient_noise(source, duration=0.4)
        audio = recognizer.listen(source)

    # Apply noise reduction
    audio = reduce_noise(audio)

    try:
        text = recognizer.recognize_google(audio).lower()
        print("User said:", text)
        return text
    except:
        return ""


###########################
# WAKE WORD DETECTION
###########################
def wait_for_wakeword():
    """Continuously listens until wake word is detected."""
    speak("Jarvis Prime online… awaiting activation.")
    while True:
        text = listen(no_prompt=True)
        if WAKE_WORD in text:
            speak("Yes, sir?")
            return


###########################
# AUDIO LEVEL METER (FOR HUD EQUALIZER)
###########################
current_volume = 0.0

def _meter_callback(indata, frames, time, status):
    """Updates the volume meter continuously."""
    global current_volume
    vol = np.linalg.norm(indata) * 20
    current_volume = min(vol, 100)

def start_audio_meter():
    """Begins streaming microphone levels for the HUD equalizer."""
    sd.InputStream(callback=_meter_callback).start()


###########################
# NOISE REDUCTION
###########################
def reduce_noise(audio_data: sr.AudioData):
    """Simple amplitude-based noise suppression."""
    raw = audio_data.get_raw_data()
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32)

    # Reduce background hum
    arr *= 0.80  

    return sr.AudioData(arr.astype(np.int16).tobytes(),
                        audio_data.sample_rate,
                        audio_data.sample_width)


###########################
# EMOTION DETECTION FROM VOICE TONE
###########################
# Light, heuristic model — good enough for Jarvis personality modulation.
EMOTION_LABELS = ["calm", "neutral", "stressed", "excited", "angry"]

def detect_emotion(audio_data: sr.AudioData):
    """Returns detected emotion based on audio amplitude."""
    raw = audio_data.get_raw_data()
    arr = np.frombuffer(raw, dtype=np.int16).astype(float)

    amplitude = np.mean(np.abs(arr))

    if amplitude < 1200:
        return "calm"
    elif amplitude < 3500:
        return "neutral"
    elif amplitude < 6500:
        return "stressed"
    elif amplitude < 9000:
        return "excited"
    else:
        return "angry"
    
    ###############################################################
# SIMPLE REMINDER SYSTEM (INLINE FOR SINGLE-FILE BUILD)
###############################################################

def add_reminder(task, time_):
    """Simple placeholder reminder for single-file Jarvis."""
    speak(f"Reminder noted: {task} at {time_}. (Advanced reminder engine disabled in single-file mode)")

###############################################################
# BLOCK 3 — AI SUPERCORE
# Gemini Streaming • Offline LLM • Context Engine • Intent Parser
###############################################################

###########################
# CONTEXT BUILDER
###########################
def build_context(user_msg):
    """
    Constructs a full conversational context for the AI.
    Includes memory, past conversation, and user message.
    """
    ctx = "You are Jarvis Prime, an advanced hyper-intelligent AI assistant from the year 2025.\n"
    ctx += "Your personality: elegant, loyal, precise, futuristic, respectful.\n"
    ctx += "Call the user 'Sir'. Your name is Jarvis.\n"

    # Include known facts
    if memory["facts"]:
        ctx += "\nUser Facts:\n"
        for k, v in memory["facts"].items():
            ctx += f"- {k}: {v}\n"

    # Include conversation context
    if memory["history"]:
        ctx += "\nRecent Conversation:\n"
        for turn in memory["history"][-6:]:
            ctx += f"Sir: {turn['user']}\nJarvis: {turn['jarvis']}\n"

    ctx += f"\nSir now says: {user_msg}\nRespond intelligently.\n"
    return ctx


###########################
# GEMINI PRIME STREAMING AI
###########################
def gemini_stream(prompt, stream_callback=None):
    """
    Streaming AI output (Gemini-style) with real-time token speech.
    Jarvis speaks while thinking.
    """
    try:
        response = openai.ChatCompletion.create(
            model="gpt-4.1-mini",    # replace with Gemini-1.5-Pro when exposed
            stream=True,
            messages=[{"role": "user", "content": prompt}]
        )

        full = ""

        for chunk in response:
            delta = chunk["choices"][0]["delta"].get("content", "")

            if delta:
                full += delta

                # update the HUD text (typing animation)
                if stream_callback:
                    stream_callback(delta)

                # speak short tokens live
                if len(delta.strip()) > 0 and len(delta) < 12:
                    speak(delta)

        return full

    except Exception as e:
        print("AI Streaming Error:", str(e))
        speak("Sir, the network is unavailable. Switching to offline intelligence.")
        return offline_generate(prompt)


###########################
# OFFLINE FALLBACK LLM
###########################
offline_tokenizer = AutoTokenizer.from_pretrained("distilgpt2")
offline_model = AutoModelForCausalLM.from_pretrained("distilgpt2")

def offline_generate(prompt):
    """Emergency LLM for offline mode."""
    inputs = offline_tokenizer(prompt, return_tensors="pt")
    outputs = offline_model.generate(
        inputs["input_ids"],
        max_length=120,
        temperature=0.9,
        pad_token_id=offline_tokenizer.eos_token_id
    )
    text = offline_tokenizer.decode(outputs[0], skip_special_tokens=True)
    return "[OFFLINE MODE] " + text


###########################
# INTENT RECOGNITION SYSTEM
###########################
def parse_intent(text):
    """Recognizes if user wants a system command or AI reasoning."""
    t = text.lower()

    # ---- System control ----
    if "shutdown" in t:
        return {"type": "system", "action": "shutdown"}

    if "restart" in t:
        return {"type": "system", "action": "restart"}

    if "sleep" in t:
        return {"type": "system", "action": "sleep"}

    # ---- Volume ----
    if "volume up" in t:
        return {"type": "system", "action": "vol_up"}

    if "volume down" in t:
        return {"type": "system", "action": "vol_down"}

    # ---- App launching ----
    if t.startswith("open "):
        app = t.replace("open ", "")
        return {"type": "system", "action": "open_app", "app": app}

    # ---- File search ----
    if "find file" in t:
        name = t.replace("find file", "").strip()
        return {"type": "system", "action": "find_file", "name": name}

    # ---- Reminders ----
    if "remind me" in t and "at" in t:
        return {"type": "system", "action": "reminder", "text": t}

    # ---- Default: send to AI brain ----
    return {"type": "ai", "action": "reason"}


###########################
# EXECUTE SYSTEM INTENT
###########################
def execute_intent(intent):
    """Route system-level actions. If not system, return False."""

    if intent["type"] != "system":
        return False  # not a system command

    match intent["action"]:

        case "shutdown":
            speak("Shutting down the system.")
            shutdown_pc()

        case "restart":
            speak("Restarting the system.")
            restart_pc()

        case "sleep":
            speak("Putting system to sleep.")
            os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")

        case "vol_up":
            adjust_volume(+5)

        case "vol_down":
            adjust_volume(-5)

        case "open_app":
            open_app(intent["app"])

        case "find_file":
            results = search_file(intent["name"])
            speak("I found these files:")
            for f in results:
                print("•", f)

        case "reminder":
            text = intent["text"]
            task = text.split("at")[0].replace("remind me to", "").strip()
            time_ = text.split("at")[1].strip()
            add_reminder(task, time_)
            speak(f"Reminder set for {task} at {time_}.")

    return True


###########################
# AI RESPONSE ROUTER
###########################
def generate_ai_response(user_msg, callback=None):
    """Main AI router: command or reasoning."""

    intent = parse_intent(user_msg)

    # SYSTEM COMMAND?
    if execute_intent(intent):
        return "[SYSTEM ACTION EXECUTED]"

    # AI reasoning
    ctx = build_context(user_msg)
    answer = gemini_stream(ctx, stream_callback=callback)

    # store memory
    add_history(user_msg, answer)

    return answer
###############################################################
# SYSTEM CONTROL MODULE (Fix for missing shutdown_pc, restart_pc, etc.)
###############################################################

import pyautogui
import subprocess

def shutdown_pc():
    os.system("shutdown /s /t 1")

def restart_pc():
    os.system("shutdown /r /t 1")

def adjust_volume(amount):
    """Increase/decrease PC volume using keyboard simulation."""
    for _ in range(abs(amount)):
        if amount > 0:
            pyautogui.press("volumeup")
        else:
            pyautogui.press("volumedown")

def open_app(name):
    """Attempts to open common apps by keyword."""
    name = name.lower()
    apps = {
        "chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        "edge": r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        "notepad": "notepad.exe",
        "calculator": "calc.exe",
    }

    for key in apps:
        if key in name:
            subprocess.Popen(apps[key])
            speak(f"Opening {key}.")
            return

    speak("Sorry sir, I couldn't find that application.")

def search_file(filename, root="C:\\"):
    """Simple recursive file search."""
    matches = []
    filename = filename.lower()

    for path, dirs, files in os.walk(root):
        for file in files:
            if filename in file.lower():
                matches.append(os.path.join(path, file))
                if len(matches) >= 10:
                    return matches
    return matches

###############################################################
# BLOCK 4 — CAMERA INTELLIGENCE SYSTEM
###############################################################

###########################
# CAMERA MANAGER
###########################
def init_camera():
    """Initializes camera safely."""
    cam = cv2.VideoCapture(0)
    cam.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
    cam.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
    return cam

camera = init_camera() if ENABLE_CAMERA else None


###########################
# GET CAMERA FRAME
###########################
def get_camera_frame():
    """Returns RGB frame from camera."""
    if camera is None:
        return None

    ret, frame = camera.read()
    if not ret:
        return None

    # Convert BGR → RGB for Pygame compatibility
    frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    return frame


###########################
# MOTION DETECTION
###########################
_previous_gray = None

def detect_motion(frame):
    """Detects motion between frames."""
    global _previous_gray

    gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
    gray = cv2.GaussianBlur(gray, (21, 21), 0)

    if _previous_gray is None:
        _previous_gray = gray
        return False

    delta = cv2.absdiff(_previous_gray, gray)
    thresh = cv2.threshold(delta, 25, 255, cv2.THRESH_BINARY)[1]
    motion_level = np.sum(thresh)

    _previous_gray = gray

    return motion_level > 400000  # adjustable sensitivity


###########################
# QR CODE SCANNER
###########################
qr_detector = cv2.QRCodeDetector()

def scan_qr(frame):
    """Returns decoded QR text or None."""
    data, points, _ = qr_detector.detectAndDecode(frame)
    return data if data != "" else None


###########################
# LIGHTWEIGHT OBJECT DETECTION
###########################
# Ultra-light object detection approach:
# Instead of YOLO weights, this uses color/shape heuristics for speed.

def detect_objects_fast(frame):
    """
    Returns a list of pseudo object detections.
    Not YOLO. Fast & zero-dependency.
    """
    detections = []

    h, w, _ = frame.shape
    center_px = frame[h//2, w//2]

    # Example heuristic checks
    R, G, B = center_px

    # Detect "screen" (blue/white glow)
    if B > 180 and G > 180:
        detections.append("bright object")

    # Detect something red-ish
    if R > 200 and G < 100:
        detections.append("red object")

    # If many detections → simplify
    return detections[:3]


###########################
# GESTURE DETECTION (LIGHT & FAST)
###########################
def detect_gesture(frame):
    """
    Extremely lightweight gesture heuristic.
    Detects:
    - open palm
    - fist
    - pointing
    """

    # Convert to HSV for skin detection
    hsv = cv2.cvtColor(frame, cv2.COLOR_RGB2HSV)
    lower = np.array([0, 30, 60])
    upper = np.array([20, 150, 255])
    mask = cv2.inRange(hsv, lower, upper)

    # Count skin pixels
    contour_area = np.sum(mask > 0)

    if contour_area > 90000:
        return "open_palm"
    if contour_area > 50000:
        return "fist"
    if 20000 < contour_area < 50000:
        return "point"

    return None


###########################
# CAMERA SUPERVISOR THREAD
###########################
camera_frame = None
camera_motion = False
camera_gesture = None
camera_qr = None
camera_objects = []

def camera_loop():
    global camera_frame, camera_motion, camera_gesture, camera_qr, camera_objects

    if camera is None:
        return

    while True:
        frame = get_camera_frame()
        if frame is None:
            continue

        camera_frame = frame

        # motion detection
        if ENABLE_MOTION:
            camera_motion = detect_motion(frame)

        # gesture
        if ENABLE_GESTURES:
            camera_gesture = detect_gesture(frame)

        # QR detection
        if ENABLE_QR:
            camera_qr = scan_qr(frame)

        # object detection
        if ENABLE_OBJECT_DETECTION:
            camera_objects = detect_objects_fast(frame)

        time.sleep(0.03)  # ~33 FPS camera intelligence layer
###############################################################
# BLOCK 5 — ULTRA CINEMATIC “JARVIS PRIME” HUD + MAIN LOOP
###############################################################

###########################
# INITIALIZE PYGAME DISPLAY
###########################
pygame.init()
WIDTH, HEIGHT = 1280, 720
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Jarvis V36-G TITAN ULTRA-PLUS (2025)")
clock = pygame.time.Clock()

font_small = pygame.font.SysFont("Consolas", 18)
font_medium = pygame.font.SysFont("Consolas", 26)
font_large = pygame.font.SysFont("Consolas", 38)


###########################
# HUD TEXT BUFFER
###########################
hud_text = ""

def hud_add_text(s):
    """Adds streamed AI text to HUD buffer."""
    global hud_text
    hud_text += s


###########################
# PARTICLE SWARM
###########################
particles = []
for _ in range(120):
    particles.append([
        random.randint(0, WIDTH),
        random.randint(0, HEIGHT),
        random.uniform(-1, 1),
        random.uniform(-1, 1),
        random.randint(80, 220)
    ])

def update_particles():
    for p in particles:
        p[0] += p[2]
        p[1] += p[3]
        if p[0] < 0 or p[0] > WIDTH or p[1] < 0 or p[1] > HEIGHT:
            p[0] = random.randint(0, WIDTH)
            p[1] = random.randint(0, HEIGHT)


###########################
# FRACTAL RING ENGINE
###########################
def draw_holo_rings(surface, time_t):
    center = (WIDTH//2, HEIGHT//2)
    max_radius = 260

    for i in range(6):
        radius = max_radius - i * 40 + math.sin(time_t*2 - i)*10
        color = (0, 200 - i*20, 255)
        width = 2 + (i%2)*2
        pygame.draw.circle(surface, color, center, int(radius), width)


###########################
# HEX GRID BACKGROUND
###########################
def draw_hex_grid(surface):
    spacing = 40
    for y in range(0, HEIGHT, spacing):
        offset = (y // spacing) % 2 * 20
        for x in range(0, WIDTH, spacing):
            pygame.draw.circle(surface, (0, 60, 90), (x + offset, y), 2)


###########################
# EQUALIZER BARS
###########################
def draw_equalizer(surface):
    global current_volume
    bar_w = 15
    for i in range(20):
        h = int((current_volume/100) * random.randint(20, 120))
        x = 30 + i * (bar_w + 5)
        y = HEIGHT - 40 - h
        pygame.draw.rect(surface, (0, 180, 255), (x, y, bar_w, h))


###########################
# CAMERA FUSION
###########################
def draw_camera(surface):
    if camera_frame is None:
        return

    frame = cv2.resize(camera_frame, (320, 240))
    frame = pygame.surfarray.make_surface(frame.swapaxes(0,1))
    frame.set_alpha(120)

    surface.blit(frame, (20, 20))


###########################
# OVERLAY ALERTS (GESTURE, MOTION, OBJECTS)
###########################
def draw_overlays(surface):
    y = HEIGHT - 160

    # motion alert
    if camera_motion:
        text = font_medium.render("MOTION DETECTED", True, (255, 60, 60))
        surface.blit(text, (WIDTH - 320, y))
        y += 30

    # gesture
    if camera_gesture:
        text = font_medium.render(f"GESTURE: {camera_gesture.upper()}", True, (60, 255, 120))
        surface.blit(text, (WIDTH - 320, y))
        y += 30

    # objects
    if camera_objects:
        text = font_medium.render("OBJECTS: " + ", ".join(camera_objects), True, (255, 190, 60))
        surface.blit(text, (WIDTH - 320, y))
        y += 30

    # QR
    if camera_qr:
        text = font_medium.render(f"QR: {camera_qr}", True, (180, 255, 180))
        surface.blit(text, (WIDTH - 320, y))


###########################
# AI TEXT STREAM RENDER
###########################
def draw_ai_text(surface):
    lines = []
    buff = hud_text[-300:]  # last characters
    words = buff.split(" ")
    line = ""

    for w in words:
        if len(line) + len(w) < 60:
            line += w + " "
        else:
            lines.append(line)
            line = w + " "
    lines.append(line)

    y = HEIGHT - 250
    for l in lines[-6:]:
        text = font_small.render(l, True, (0, 220, 255))
        surface.blit(text, (40, y))
        y += 22


###########################
# MASTER HUD RENDERER
###########################
def render_hud():
    global hud_text

    t = pygame.time.get_ticks() / 1000.0

    screen.fill((1, 5, 15))

    # hex grid
    draw_hex_grid(screen)

    # holo rings
    draw_holo_rings(screen, t)

    # particles
    update_particles()
    for p in particles:
        pygame.draw.circle(screen, (0, 150, 255, 80), (int(p[0]), int(p[1])), 2)

    # camera display
    if ENABLE_CAMERA:
        draw_camera(screen)

    # equalizer
    draw_equalizer(screen)

    # overlays
    draw_overlays(screen)

    # AI text stream
    draw_ai_text(screen)

    pygame.display.flip()
    clock.tick(135)  # ultra cinematic FPS


###########################
# MAIN JARVIS LOOP
###########################
def jarvis_main_loop():
    """Handles wake-word → STT → AI → HUD loop"""
    start_audio_meter()  # equalizer engine
    threading.Thread(target=camera_loop, daemon=True).start()

    while True:
        wait_for_wakeword()
        user_text = listen()

        if not user_text:
            continue

        hud_add_text(f"\nSir: {user_text}\n")

        # AI response (streamed)
        response = generate_ai_response(user_text, callback=hud_add_text)

        hud_add_text(f"\nJarvis: {response}\n")


###########################
# HUD LOOP THREAD
###########################
def hud_loop():
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
        render_hud()


###########################
# PROGRAM ENTRYPOINT
###########################
if __name__ == "__main__":
    threading.Thread(target=jarvis_main_loop, daemon=True).start()
    hud_loop()