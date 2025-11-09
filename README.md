# 🖐️ Hand Gesture Control

This is a Python project that uses your webcam to control your computer's system functions using hand gestures. It's built with OpenCV for video capture and MediaPipe for real-time hand tracking.

---

## 🚀 Features

The controller can recognize and act on the following gestures:

* **Move Mode (Index Finger Up)**
    * **Mouse Movement:** Move your index finger to move the cursor.
    * **Click:** Quickly pinch your index finger and thumb.
    * **Drag & Drop:** Pinch and hold your index finger and thumb to "hold" the mouse button down. Release to "let go."

* **Scroll Mode (Middle Finger Up)**
    * Move your hand up and down to scroll vertically.

* **Volume Mode ("Peace Sign" - Index & Middle Up)**
    * Move your hand up to press "Volume Up."
    * Move your hand down to press "Volume Down."

---

## 🛠️ How to Run

This project is built in a Python virtual environment.

1.  **Clone or download the project.**
2.  **Activate the virtual environment:**
    ```bash
    source venv/Scripts/activate
    ```
3.  **Install the required libraries:**
    ```bash
    pip install opencv-python mediapipe numpy pyautogui
    ```
4.  **Run the main script:**
    ```bash
    python main.py
    ```
5.  **Press 'q'** in the video window to quit.
