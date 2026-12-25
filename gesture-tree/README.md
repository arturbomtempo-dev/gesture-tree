# 🎄 Gesture Tree

<div align="justify">
<b>Gesture Tree</b> is an interactive 3D Christmas tree made entirely of characters, built in the air with your own hand through the webcam. There is no mouse, no keyboard and no script to follow: the camera tracks up to two hands in real time and every gesture controls a part of the scene. <i>Opening the hand</i> drops a spark of light that plants the tree, <i>twirling the index finger</i> builds and decorates it at the pace of your hand, <i>pinching</i> lights the star, <i>pointing down</i> drops the gifts, <i>a closed hand</i> moves the camera above or below the tree and <i>two open hands</i> zoom. Everything is drawn as a grid of shaded, colored characters, with falling snow, twinkling lights, bloom and a closing <b>MERRY CHRISTMAS</b> message.
</div>

<br>

<p align="center">
  <img src="https://arturbomtempo-dev.github.io/arturbomtempo-cdn/assets/demos/gesture-tree/demo.gif" alt="Gesture Tree demo: a 3D Christmas tree made of characters being planted, built, decorated and lit with hand gestures in front of a webcam" width="100%">
</p>

<p align="center">
  <i>From the title screen to the closing message: planting, building, decorating and lighting the tree in real time, using only hand gestures in front of the webcam.</i>
</p>

---

## 🚧 Project Status

![Status](https://img.shields.io/badge/Status-Complete-2ea44f?style=for-the-badge)
![Version](https://img.shields.io/badge/Version-2026.12.25-007ec6?style=for-the-badge)
![License](https://img.shields.io/badge/License-MIT-007ec6?style=for-the-badge&logo=opensourceinitiative&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-120_passing-2ea44f?style=for-the-badge&logo=pytest&logoColor=white)

![Python](https://img.shields.io/badge/Python-3.10+-007ec6?style=for-the-badge&logo=python&logoColor=white)
![pygame-ce](https://img.shields.io/badge/pygame--ce-2.5-007ec6?style=for-the-badge&logo=python&logoColor=white)
![MediaPipe](https://img.shields.io/badge/MediaPipe-0.10-007ec6?style=for-the-badge&logo=google&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-4.9+-007ec6?style=for-the-badge&logo=opencv&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-1.26+-007ec6?style=for-the-badge&logo=numpy&logoColor=white)
![Ruff](https://img.shields.io/badge/Code_style-Ruff-007ec6?style=for-the-badge&logo=ruff&logoColor=white)

![Last commit](https://img.shields.io/github/last-commit/arturbomtempo-dev/gesture-tree?style=for-the-badge&logo=github)
![Repository size](https://img.shields.io/github/repo-size/arturbomtempo-dev/gesture-tree?style=for-the-badge&logo=github)

---

## 📚 Table of Contents

- [Project Status](#-project-status)
- [About the Project](#-about-the-project)
- [Key Features](#-key-features)
- [The Experience](#-the-experience)
- [Gestures](#️-gestures)
- [Keyboard and Mouse](#️-keyboard-and-mouse)
- [Tech Stack](#-tech-stack)
- [Architecture](#-architecture)
  - [Data Flow](#data-flow)
  - [Modules](#modules)
  - [Design Decisions](#design-decisions)
- [How Gesture Recognition Works](#-how-gesture-recognition-works)
- [Getting Started](#-getting-started)
  - [Prerequisites](#prerequisites)
  - [Quick Start](#quick-start)
  - [Manual Installation](#manual-installation)
  - [Installing as a Package](#installing-as-a-package)
  - [Command Line Options](#command-line-options)
- [Project Structure](#-project-structure)
- [Testing and Code Quality](#-testing-and-code-quality)
- [Performance](#-performance)
- [Privacy](#-privacy)
- [Troubleshooting](#-troubleshooting)
- [References](#-references)
- [Author](#-author)
- [Contributing](#-contributing)
- [License](#-license)

---

## 📝 About the Project

Gesture Tree started as an interactive Christmas card. Instead of watching a prerecorded animation, the viewer builds their own tree with their hands in front of the camera. The goal is a feeling of autonomy: once the tree is decorated there are no mandatory steps, and every control works on its own and in any order. You can drop the gifts before lighting the star, look at the tree from below and leave the view there, or spin it from any angle.

The main challenge was making gestures that respond at the natural pace of the hand and never get mistaken for one another. A real finger twirl, for example, does not look like a circle to the camera: the fingertip moves towards and away from the lens half of the time, so the camera sees flat, uneven loops. Gesture Tree measures rotation around the center of the fingertip's own recent motion, after stretching that motion back into a round shape. As a result, the tree grows at the speed of the twirl, stops right after the finger stops, and turns the same way the finger appears to turn on screen.

The project can also run without a camera. The automatic mode (the **Enter** key or the `--auto` option) plays the whole show on its own, which is useful for presentations and recordings.

---

## ✨ Key Features

- **3D tree made of characters:** the scene is a 3D point cloud (trunk, branches, lights, ornaments, gifts and snow) projected onto a character grid with shading, color and glow.
- **Built at the pace of your hand:** the tree grows and gets decorated while the finger twirls, speeds up with faster twirls and stops right after the hand does.
- **Independent controls:** once the tree is decorated, the star, the gifts, the view, the zoom and the spin all work in any order.
- **Two hands at once:** each hand is tracked separately, so one hand can twirl while the other rests, enters or leaves the frame.
- **Free camera:** the view from above or below stays where it was left, and the tree keeps spinning at any angle.
- **Spin with momentum:** once built, the tree spins like a flywheel and keeps some of its momentum after the hand stops.
- **Minimal interface:** a quiet title screen, a soft glow that follows the fingertip and a small live camera card in the top right corner that shows the detected hands and the recognized gesture.
- **Animated finale:** the words **MERRY CHRISTMAS** decode out of bits, followed by a customizable message and signature.
- **Automatic mode:** the full show plays by itself, with no camera required.
- **Screenshots:** the current frame can be saved as a PNG with a single key.
- **Smart camera selection:** on macOS the built-in camera is chosen by default, even when an iPhone is connected through Continuity Camera.

---

## 🎬 The Experience

1. **Title screen.** The window opens on a quiet **CHRISTMAS 2026** title with a single line of guidance while the camera starts in the background.
2. **Planting.** Show your hand and open it. A spark of light falls, splashes on the snow and plants the base of the tree.
3. **Building.** Point your index finger and twirl it. The trunk, the branches, the lights and the ornaments appear at the pace of your hand, and the tree gently turns along with the finger.
4. **Free play.** Once the tree is decorated, every control is available in any order: light the star, drop the gifts, look from above or below, zoom and spin the tree with momentum.
5. **Finale.** After the gifts land, **MERRY CHRISTMAS** decodes on screen with the message and the signature.

---

## 🖐️ Gestures

| Gesture | How to do it | What it does |
| :--- | :--- | :--- |
| **Open hand** | Show an open hand and hold it still for a moment | A spark of light falls and plants the base of the tree |
| **Index twirl** | Point your index finger and draw circles in the air | Builds and decorates the tree at the pace of the twirl; once built, spins the tree |
| **Pinch** | Bring the tips of the thumb and index finger together with the other fingers up, like an "OK" sign | Lights the star on top of the tree (once the tree is decorated) |
| **Point down** | Point your index finger down, or make a short, straight downward move with it | Drops the gifts |
| **Closed hand** | Make a fist and move it up or down | Shows the tree from below or from above; opening the hand lets go and the view stays where it was left |
| **Two open hands** | Spread both open hands apart or bring them together | Zooms in or out |

Gestures work best with good lighting, the whole hand inside the frame and the palm facing the camera. The camera card in the top right corner shows which gesture is being recognized, so it is easy to tell what the application is seeing.

---

## ⌨️ Keyboard and Mouse

| Key or action | Function |
| :--- | :--- |
| `Enter` | Plays the full show in automatic mode |
| `Space` | Pauses or resumes |
| `R` | Restarts the scene |
| `C` | Switches to the next camera |
| `F` | Toggles fullscreen |
| `S` | Saves the current frame as a PNG on the Desktop |
| `+` and `-` | Adjust the idle spin speed of the tree |
| `Esc` or `Q` | Quits (in fullscreen, `Esc` returns to the window first) |
| Mouse drag | Rotates the tree (horizontal) and tilts the view (vertical) |
| Mouse wheel | Zooms |

---

## 🛠 Tech Stack

| Area | Technology |
| :--- | :--- |
| Language | [Python](https://www.python.org/) 3.10 or newer |
| Window, drawing and input | [pygame-ce](https://pyga.me/) 2.5 |
| Vectorized 3D scene and rendering | [NumPy](https://numpy.org/) 1.26 or newer |
| Hand tracking | [MediaPipe Hand Landmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker) 0.10 (21 landmarks per hand, up to two hands) |
| Webcam capture | [OpenCV](https://opencv.org/) 4.9 or newer |
| Camera names on macOS | [PyObjC AVFoundation](https://pyobjc.readthedocs.io/) |
| Linting and formatting | [Ruff](https://docs.astral.sh/ruff/) |
| Testing | [pytest](https://docs.pytest.org/) |

---

## 🏗 Architecture

Gesture Tree is a single Python package, `xmas`, split into modules with clear and separate responsibilities. Input, interpretation, scene state and drawing never mix, which keeps each part small, testable and easy to tune.

### Data Flow

```
Webcam ─▶ camera.py ─▶ gestures.py ─▶ director.py ─▶ renderer.py ─▶ Screen
          landmarks     gestures       scene state    colored characters
```

Every frame, the camera thread delivers the latest hand landmarks, the gesture recognizer turns them into high level gestures, the director updates the state of the show, and the renderer draws the scene as characters on top of the atmospheric effects.

### Modules

| Module | Responsibility |
| :--- | :--- |
| `camera.py` | Captures the webcam and runs MediaPipe on a background thread, so the window opens instantly and never stalls while the camera warms up. Downloads the hand model on the first run and picks the built-in camera by default on macOS. |
| `gestures.py` | Turns the 21 landmarks of each hand into gestures: open hand, twirl, pinch, pointing down, closed hand tilt and two hand zoom. Each hand has its own recognizer. |
| `director.py` | Drives the show from the gestures: how far the tree has been built, when the star lights, the view, the zoom and the spin with momentum. |
| `timeline.py` | Defines when each part of the story happens: planting, trunk, branches, decorations, star, gifts and finale. |
| `geometry.py` | Generates the 3D scene as a point cloud: tree, snow, lights, ornaments and gifts, grouped so whole objects can pop in or fall from the sky as a unit. |
| `renderer.py` | Turns the point cloud into characters: rotation, projection, culling, a z-buffer per cell, shading, glyph selection and glow sprites. |
| `effects.py` | Atmosphere: night sky, twinkling stars, falling snow, bloom and vignette. |
| `title.py` | The finale, with **MERRY CHRISTMAS** decoding out of bits. |
| `hud.py` | The minimal interface: title screen, fingertip glow trail and live camera card. |
| `app.py` | Window, main loop, keyboard, mouse and command line options. |

### Design Decisions

- **Playhead and target:** gestures move a target along the story, and the playhead chases that target at a limited speed. The tree therefore grows at the pace of the hand while the animation always stays smooth.
- **Two clocks:** story time controls what has been built, while wall time keeps the twinkles, the flicker and the snow moving even when the story waits for the user.
- **Direction from the screen:** the twirl direction is measured in 2D, from the orientation of the motion in the image. MediaPipe depth estimates were evaluated and rejected because they flipped the direction on real footage.
- **Gestures that never collide:** each gesture relies on signals the others lack. The pinch requires a bent index finger with the other fingers straight, which separates it from a fist (where the thumb also rests on the index finger) and from pointing (where the index finger is straight).
- **Single moment gestures:** planting and the pinch fire once and only fire again after the hand changes shape, so holding a pose never repeats an action.
- **Fully vectorized rendering:** the whole scene is computed with NumPy on every frame, with no per point Python loops.

---

## 🔬 How Gesture Recognition Works

- **Landmarks:** MediaPipe returns 21 points per hand, normalized to the camera frame and mirrored like a selfie. Internally, every distance is measured in units of frame height, so shapes stay true on wide camera images, and most thresholds are relative to the size of the hand, so they work near or far from the camera.
- **Smoothing:** the fingertip position goes through a [1€ filter](https://gery.casiez.net/1euro/), which removes jitter when the hand is slow while keeping latency low when it moves fast.
- **Twirl:** the recent fingertip path is whitened with PCA to undo the flattening caused by the finger moving towards the lens, then the turning of its heading gives the angular speed. Straight moves, waves and a resting hand do not count, and only a hand that points its index finger can twirl. When a reversal happens mid twirl, it must last a moment before the tree follows, so a single misread frame never yanks the tree the other way.
- **Open hand:** fires when the hand turns open (or appears open) and holds still for a moment. It fires again only after the hand closes in between.
- **Pinch:** fires as soon as the thumb and index fingertips meet in an "OK" sign, confirmed over two consecutive frames so a blurred frame never triggers it.
- **Point down:** a downward movement is judged as a whole, from the moment the finger leaves rest until it stops, and only a short, straight movement drops the gifts.
- **Closed hand:** moving a fist up or down tilts the view at the pace of the hand once it has clearly moved. Opening or pointing the hand releases the view immediately, so the hand can come back without undoing it.
- **Zoom:** the change in distance between two open hands scales the scene.

These rules were tuned and validated against real webcam footage as well as synthetic hands, with checks for false triggers in scenes such as raising the hand, waving and resting.

---

## 🔧 Getting Started

### Prerequisites

- **Python** 3.10 or newer.
- **A webcam.** It is optional: without one, use the automatic mode.
- **An internet connection on the first run,** to install the dependencies and download the MediaPipe hand model (about 8 MB, cached in `~/.cache/gesture-tree/`, or in `$XDG_CACHE_HOME/gesture-tree/` when that variable is set).
- **Camera permission on macOS:** on the first run, allow camera access for the Terminal (or for the editor the project runs from) in **System Settings > Privacy & Security > Camera**.

The project was developed and tested on macOS. It uses only cross platform libraries, so it is expected to run on Windows and Linux as well; camera names are listed on macOS only.

### Quick Start

```bash
git clone https://github.com/arturbomtempo-dev/gesture-tree.git
cd gesture-tree/gesture-tree
python3 main.py
```

On the first run, `main.py` creates a virtual environment (`.venv`) and installs the dependencies automatically. Later runs open right away. If a newer version of the project needs additional packages, they are installed into the existing environment.

### Manual Installation

To set up the environment yourself:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 main.py
```

On Windows, activate the environment with `.venv\Scripts\activate`.

### Installing as a Package

The project can also be installed as a package, which provides the `xmas` command:

```bash
pip install -e ".[dev]"
xmas
```

It can also be started with `python3 -m xmas`.

### Command Line Options

| Option | Description |
| :--- | :--- |
| `--auto` | Plays the full show without the camera |
| `--fullscreen` | Starts in fullscreen |
| `--size WxH` | Window size, for example `1200x900` |
| `--camera INDEX` | Camera to use (default: the built-in camera) |
| `--list-cameras` | Lists the available cameras and exits |
| `--message TEXT` | Message shown below MERRY CHRISTMAS |
| `--signature TEXT` | Signature shown in the footer |
| `--seed NUMBER` | Random seed for the tree (default: `2026`) |
| `--screenshot SECONDS FILE` | Saves the automatic mode frame at the given time to a file and exits |

Examples:

```bash
python3 main.py --fullscreen
python3 main.py --auto --message "Happy holidays to the whole team!"
python3 main.py --list-cameras
python3 main.py --camera 1
python3 main.py --screenshot 20 tree.png
```

---

## 📂 Project Structure

All commands in this document run from the `gesture-tree/` folder of the repository.

```
gesture-tree/
├── main.py                  # Entry point: prepares the environment and opens the window
├── pyproject.toml           # Package metadata and Ruff and pytest configuration
├── requirements.txt         # Runtime dependencies
├── requirements-dev.txt     # Development dependencies (Ruff and pytest)
├── README.md                # Project documentation
│
├── xmas/                    # Source code
│   ├── __init__.py          # Package version and author
│   ├── __main__.py          # Enables python3 -m xmas
│   ├── app.py               # Window, main loop, keyboard, mouse and options
│   ├── camera.py            # Webcam and hand tracking on a background thread
│   ├── gestures.py          # Gesture recognition
│   ├── director.py          # Drives the show from the gestures
│   ├── timeline.py          # When each part of the story happens
│   ├── geometry.py          # 3D scene as a point cloud
│   ├── renderer.py          # Turns the scene into colored characters
│   ├── effects.py           # Sky, stars, snow, bloom and vignette
│   ├── title.py             # MERRY CHRISTMAS finale
│   └── hud.py               # Title screen, fingertip trail and camera card
│
└── tests/                   # Automated tests
    ├── handmade.py          # Synthetic hands and motion scripts
    ├── test_gestures.py     # Gesture recognition tests
    └── test_director.py     # Show direction tests
```

---

## 🧪 Testing and Code Quality

The test suite runs without a camera. It relies on synthetic hands (`tests/handmade.py`): landmark sequences that mimic a real hand, including tremor, sensor noise and dropped frames, scripted into still poses, strokes, circles and twirls.

The 120 tests cover, among other cases:

- twirls in both directions, flat and uneven loops, and the reaction time when a twirl starts and stops;
- gestures that must never fire by mistake, such as a pinch from a closed fist or gifts dropping during a twirl;
- single moment gestures that fire once and fire again only after the hand changes shape;
- the pace of the build, the spin direction from any angle, the independence of the controls, the persistence of the view, and the zoom and tilt limits.

To run the tests and the code quality checks:

```bash
pip install -r requirements-dev.txt
pytest
ruff format --check .
ruff check .
```

The code follows a few conventions: code and interface text in English, docstrings instead of line comments, lines up to 120 characters, and formatting and linting with Ruff.

---

## ⚡ Performance

- The window targets 60 frames per second.
- Rendering a full frame of the scene takes about 4 ms on a modern laptop, thanks to fully vectorized NumPy code.
- Hand tracking runs on its own thread, so camera latency never slows down the animation.
- Heavy imports, the model download and the camera startup also happen on that thread, so the window opens instantly.

---

## 🔒 Privacy

All processing happens locally. Camera frames are analyzed in memory to find the hands and are never stored or sent anywhere. The only network access is the one time download of the MediaPipe hand model from Google's public model storage.

---

## 🩺 Troubleshooting

| Problem | Solution |
| :--- | :--- |
| The camera does not open on macOS | Allow camera access for the Terminal (or the editor) in **System Settings > Privacy & Security > Camera**, then start the project again. |
| The wrong camera opened (for example, an iPhone through Continuity Camera) | Press `C` to switch cameras, or run `--list-cameras` and then `--camera INDEX`. |
| Gestures are missed or feel slow | Improve the lighting, keep the whole hand inside the frame and face the palm towards the camera. The camera card shows what is being recognized. |
| The star does not light | The star only lights once the tree is decorated. Keep the other fingers up while pinching, so the pinch is not mistaken for a fist. |
| The first run takes a while | The dependencies are being installed and the hand model downloaded. This only happens once. |
| `Dependencies are still missing` | Install them manually with `.venv/bin/pip install -r requirements.txt`. |
| No webcam is available | Run `python3 main.py --auto` or press `Enter` on the title screen. |

---

## 🔗 References

- [**MediaPipe Hand Landmarker**](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker): detection of the 21 landmarks of each hand
- [**pygame-ce documentation**](https://pyga.me/docs/): window, drawing and input
- [**NumPy documentation**](https://numpy.org/doc/stable/): vectorized computation of the scene
- [**OpenCV VideoCapture**](https://docs.opencv.org/4.x/d8/dfe/classcv_1_1VideoCapture.html): webcam capture
- [**1€ Filter**](https://gery.casiez.net/1euro/): fingertip smoothing
- [**Ruff**](https://docs.astral.sh/ruff/): linting and formatting
- [**Conventional Commits**](https://www.conventionalcommits.org/en/v1.0.0/): commit message convention

---

## 👥 Author

| Name | Photo | GitHub | LinkedIn | Gmail |
| ---- | ----- | ------ | -------- | ----- |
| Artur Bomtempo Colen | <div align="center"><img src="https://avatars.githubusercontent.com/u/96635074?v=4" width="70px" height="70px"></div> | <div align="center"><a href="https://github.com/arturbomtempo-dev"><img src="https://arturbomtempo-dev.github.io/arturbomtempo-cdn/assets/icons/github.png" width="50px" height="50px"></a></div> | <div align="center"><a href="https://www.linkedin.com/in/artur-bomtempo/"><img src="https://arturbomtempo-dev.github.io/arturbomtempo-cdn/assets/icons/linkedin.png" width="50px" height="50px"></a></div> | <div align="center"><a href="mailto:arturbcolen@gmail.com"><img src="https://arturbomtempo-dev.github.io/arturbomtempo-cdn/assets/icons/gmail.png" width="50px" height="50px"></a></div> |

---

## 🤝 Contributing

Contributions are welcome. To propose a change:

1. Fork the project.
2. Create a branch for your change (`git checkout -b feature/my-feature`).
3. Make sure the tests and the code quality checks pass (`pytest`, `ruff format .` and `ruff check .`).
4. Commit following [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) (`git commit -m "feat: add a new gesture"`).
5. Push the branch (`git push origin feature/my-feature`) and open a **Pull Request**.

When changing gesture recognition, please add tests with synthetic hands that cover both the new behavior and the gestures it must not be confused with.

---

## 📄 License

This project is distributed under the **[MIT License](../LICENSE.md)**.
