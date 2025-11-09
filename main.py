import cv2
import mediapipe as mp
import numpy as np
import pyautogui
import time
import math

# --- Global Variables & Constants ---

# Screen & Camera
SCREEN_WIDTH, SCREEN_HEIGHT = pyautogui.size()
CAM_WIDTH, CAM_HEIGHT = 640, 480

# Smoothing
PLOC_X, PLOC_Y = 0, 0
CLOC_X, CLOC_Y = 0, 0
SMOOTH_FACTOR = 7

# Click/Drag State
IS_PINCHING = False
IS_DRAGGING = False
PINCH_START_TIME = 0
DRAG_START_THRESHOLD = 0.3 # Time to hold pinch for drag
PINCH_RELEASE_THRESHOLD = 35 # Pixel distance to release
PINCH_PRESS_THRESHOLD = 30 # Pixel distance to press

# Scroll State
PREV_SCROLL_Y = 0
SCROLL_SENSITIVITY = 3

# Volume State
PREV_VOL_Y = 0
VOL_DEADZONE = 10
VOL_COOLDOWN = 0.3
LAST_VOL_TIME = 0

# FPS Counter
P_TIME = 0

# --- Helper Functions ---

def get_finger_states(hand_landmarks, frame_h, frame_w):
    """Checks which fingers are 'up'."""
    # Get all landmark coordinates
    landmarks = {}
    ids_to_track = [
        mp.solutions.hands.HandLandmark.INDEX_FINGER_TIP,
        mp.solutions.hands.HandLandmark.INDEX_FINGER_MCP,
        mp.solutions.hands.HandLandmark.MIDDLE_FINGER_TIP,
        mp.solutions.hands.HandLandmark.MIDDLE_FINGER_MCP,
        mp.solutions.hands.HandLandmark.THUMB_TIP,
    ]
    
    for id_landmark in ids_to_track:
        lm = hand_landmarks.landmark[id_landmark]
        landmarks[id_landmark] = (int(lm.x * frame_w), int(lm.y * frame_h))

    # Check finger states
    is_index_up = landmarks[mp.solutions.hands.HandLandmark.INDEX_FINGER_TIP][1] < landmarks[mp.solutions.hands.HandLandmark.INDEX_FINGER_MCP][1]
    is_middle_up = landmarks[mp.solutions.hands.HandLandmark.MIDDLE_FINGER_TIP][1] < landmarks[mp.solutions.hands.HandLandmark.MIDDLE_FINGER_MCP][1]
    
    return landmarks, is_index_up, is_middle_up

def handle_move_mode(landmarks, frame, current_time):
    """Handles mouse movement, clicking, and dragging."""
    global PLOC_X, PLOC_Y, CLOC_X, CLOC_Y, IS_PINCHING, IS_DRAGGING, PINCH_START_TIME
    
    index_tip = landmarks[mp.solutions.hands.HandLandmark.INDEX_FINGER_TIP]
    thumb_tip = landmarks[mp.solutions.hands.HandLandmark.THUMB_TIP]
    
    cv2.putText(frame, 'Move Mode', (10, 70), cv2.FONT_HERSHEY_PLAIN, 2, (0, 255, 0), 2)
    cv2.circle(frame, index_tip, 10, (0, 255, 0), cv2.FILLED)
    
    # --- Move Logic ---
    target_x = np.interp(index_tip[0], [0, CAM_WIDTH], [0, SCREEN_WIDTH])
    target_y = np.interp(index_tip[1], [0, CAM_HEIGHT], [0, SCREEN_HEIGHT])
    CLOC_X = PLOC_X + (target_x - PLOC_X) / SMOOTH_FACTOR
    CLOC_Y = PLOC_Y + (target_y - PLOC_Y) / SMOOTH_FACTOR
    pyautogui.moveTo(CLOC_X, CLOC_Y, duration=0)
    PLOC_X, PLOC_Y = CLOC_X, CLOC_Y
    
    # --- Click/Drag Logic ---
    distance = math.hypot(index_tip[0] - thumb_tip[0], index_tip[1] - thumb_tip[1])
    thumb_color = (0, 0, 255) # Default Red

    if distance < PINCH_PRESS_THRESHOLD and not IS_PINCHING:
        IS_PINCHING = True
        PINCH_START_TIME = current_time
    
    if IS_PINCHING and not IS_DRAGGING:
        if current_time - PINCH_START_TIME > DRAG_START_THRESHOLD:
            IS_DRAGGING = True
            pyautogui.mouseDown()
            print("Drag Start")
        thumb_color = (255, 255, 0) # Cyan (Holding)

    if distance > PINCH_RELEASE_THRESHOLD and IS_PINCHING:
        IS_PINCHING = False
        if IS_DRAGGING:
            IS_DRAGGING = False
            pyautogui.mouseUp()
            print("Drag End")
        else:
            print("CLICK!")
            pyautogui.click()
        thumb_color = (0, 0, 255) # Red (Released)

    if IS_DRAGGING:
        thumb_color = (0, 255, 255) # Yellow (Dragging)

    cv2.circle(frame, thumb_tip, 10, thumb_color, cv2.FILLED)

def handle_scroll_mode(landmarks, frame):
    """Handles vertical scrolling."""
    global PREV_SCROLL_Y
    
    middle_tip = landmarks[mp.solutions.hands.HandLandmark.MIDDLE_FINGER_TIP]
    
    cv2.putText(frame, 'Scroll Mode', (10, 70), cv2.FONT_HERSHEY_PLAIN, 2, (0, 0, 255), 2)
    cv2.circle(frame, middle_tip, 10, (0, 0, 255), cv2.FILLED)
    
    if PREV_SCROLL_Y == 0:
        PREV_SCROLL_Y = middle_tip[1]
    
    delta_y = middle_tip[1] - PREV_SCROLL_Y
    scroll_amount = int(-delta_y * SCROLL_SENSITIVITY)
    
    if abs(scroll_amount) > 1:
        pyautogui.scroll(scroll_amount)
    
    PREV_SCROLL_Y = middle_tip[1]

def handle_volume_mode(landmarks, frame, current_time):
    """Handles volume control using 'volumeup' and 'volumedown' keys."""
    global PREV_VOL_Y, LAST_VOL_TIME
    
    index_tip = landmarks[mp.solutions.hands.HandLandmark.INDEX_FINGER_TIP]
    middle_tip = landmarks[mp.solutions.hands.HandLandmark.MIDDLE_FINGER_TIP]
    
    cv2.putText(frame, 'Volume Mode', (10, 70), cv2.FONT_HERSHEY_PLAIN, 2, (255, 0, 0), 2)
    
    center_x = int((index_tip[0] + middle_tip[0]) / 2)
    center_y = int((index_tip[1] + middle_tip[1]) / 2)
    cv2.circle(frame, (center_x, center_y), 10, (255, 0, 0), cv2.FILLED)
    
    if PREV_VOL_Y == 0:
        PREV_VOL_Y = center_y
    
    delta_y = center_y - PREV_VOL_Y
    
    if current_time - LAST_VOL_TIME > VOL_COOLDOWN:
        if delta_y < -VOL_DEADZONE: # Moved UP
            print("Volume UP")
            pyautogui.press('volumeup')
            PREV_VOL_Y = center_y
            LAST_VOL_TIME = current_time
        elif delta_y > VOL_DEADZONE: # Moved DOWN
            print("Volume DOWN")
            pyautogui.press('volumedown')
            PREV_VOL_Y = center_y
            LAST_VOL_TIME = current_time

def reset_modes():
    """Resets state variables when no gesture is active."""
    global PREV_SCROLL_Y, PREV_VOL_Y, IS_DRAGGING, IS_PINCHING
    
    PREV_SCROLL_Y, PREV_VOL_Y = 0, 0
    if IS_DRAGGING: # Fail-safe release
        pyautogui.mouseUp()
        IS_DRAGGING = False
        IS_PINCHING = False

# --- Main Setup ---

# Setup webcam
cap = cv2.VideoCapture(0)
cap.set(3, CAM_WIDTH)
cap.set(4, CAM_HEIGHT)
if not cap.isOpened():
    print("Error: Could not open webcam.")
    exit()

# Setup MediaPipe Hands
mp_hands = mp.solutions.hands
hands = mp_hands.hands.Hands(min_detection_confidence=0.7, min_tracking_confidence=0.7)
mp_drawing = mp.solutions.drawing_utils

print("Starting Gesture Controller... Press 'q' to quit.")

# --- Main Loop ---

try:
    while cap.isOpened():
        success, frame = cap.read()
        if not success:
            continue

        frame = cv2.flip(frame, 1)
        frame_h, frame_w, _ = frame.shape
        current_time = time.time()

        # --- MediaPipe Processing ---
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb_frame)

        # --- Gesture Control Logic ---
        if results.multi_hand_landmarks:
            hand_landmarks = results.multi_hand_landmarks[0]

            # Get finger states
            landmarks, is_index_up, is_middle_up = get_finger_states(hand_landmarks, frame_h, frame_w)

            # --- Mode Selection ---
            if is_index_up and not is_middle_up:
                handle_move_mode(landmarks, frame, current_time)
            
            elif is_middle_up and not is_index_up:
                handle_scroll_mode(landmarks, frame)
            
            elif is_index_up and is_middle_up:
                handle_volume_mode(landmarks, frame, current_time)
            
            else:
                reset_modes()

            # Draw hand landmarks
            mp_drawing.draw_landmarks(
                frame, 
                hand_landmarks, 
                mp_hands.HAND_CONNECTIONS)
        
        else:
            reset_modes()
            
        # --- FPS Calculation ---
        fps = 1 / (current_time - P_TIME)
        P_TIME = current_time
        cv2.putText(frame, f'FPS: {int(fps)}', (10, 30), cv2.FONT_HERSHEY_PLAIN, 2, (255, 0, 0), 2)

        # Display the frame
        cv2.imshow('Hand Gesture Control', frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

finally:
    # Release and cleanup
    print("Releasing resources...")
    if IS_DRAGGING: # Safety release if quitting mid-drag
        pyautogui.mouseUp()
    cap.release()
    cv2.destroyAllWindows()