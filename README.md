# Gesture Tree

**Gesture Tree** started as an interactive Christmas card and now brings two projects together in a single repository. The first is a **Python desktop app** in which the viewer builds their own tree with hand gestures in front of the camera: _opening the hand_ plants the tree, _twirling the index finger_ grows and decorates it, _pinching_ lights the star and _pointing down_ drops the gifts. The second is a **Nuxt website**, live at [xmas26.arturbomtempo.dev](https://xmas26.arturbomtempo.dev/), which opens with the same character tree growing on screen and bursting into light to reveal a page about the birth of Jesus, featuring an original video and a personalized greeting card to send to the people you love. Both share the same visual language: a 3D point cloud projected onto a grid of shaded, colored characters, with glow, falling snow and twinkling stars.

---

## 🚧 Project Status

[![Status](https://img.shields.io/badge/Status-Complete-2ea44f?style=for-the-badge)](https://xmas26.arturbomtempo.dev/)
[![Version](https://img.shields.io/badge/Version-2026.12.25-007ec6?style=for-the-badge)](https://github.com/arturbomtempo-dev/gesture-tree)
[![Website](https://img.shields.io/website?url=https%3A%2F%2Fxmas26.arturbomtempo.dev&style=for-the-badge&label=Website&up_message=online&logo=vercel)](https://xmas26.arturbomtempo.dev/)
[![Tests](https://img.shields.io/badge/Tests-120_passing-2ea44f?style=for-the-badge&logo=pytest&logoColor=white)](#-testing-and-code-quality)
[![License](https://img.shields.io/badge/License-MIT-007ec6?style=for-the-badge&logo=opensourceinitiative&logoColor=white)](#-license)

![Python](https://img.shields.io/badge/Python-3.10+-007ec6?style=for-the-badge&logo=python&logoColor=white)
![pygame-ce](https://img.shields.io/badge/pygame--ce-2.5-007ec6?style=for-the-badge&logo=python&logoColor=white)
![MediaPipe](https://img.shields.io/badge/MediaPipe-0.10-007ec6?style=for-the-badge&logo=google&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-4.9+-007ec6?style=for-the-badge&logo=opencv&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-1.26+-007ec6?style=for-the-badge&logo=numpy&logoColor=white)
![Nuxt](https://img.shields.io/badge/Nuxt-4.7-007ec6?style=for-the-badge&logo=nuxt&logoColor=white)
![Vue](https://img.shields.io/badge/Vue-3.5-007ec6?style=for-the-badge&logo=vuedotjs&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-6.0-007ec6?style=for-the-badge&logo=typescript&logoColor=white)
![Vercel](https://img.shields.io/badge/Deploy-Vercel-007ec6?style=for-the-badge&logo=vercel&logoColor=white)

![Last commit](https://img.shields.io/github/last-commit/arturbomtempo-dev/gesture-tree?style=for-the-badge&logo=github)
![Repository size](https://img.shields.io/github/repo-size/arturbomtempo-dev/gesture-tree?style=for-the-badge&logo=github)
![Languages](https://img.shields.io/github/languages/count/arturbomtempo-dev/gesture-tree?style=for-the-badge&logo=github)

---

## 📚 Table of Contents

- [Useful Links](#-useful-links)
- [About the Project](#-about-the-project)
- [Key Features](#-key-features)
  - [Gesture App](#gesture-app)
  - [Website](#website)
- [Tech Stack](#-tech-stack)
  - [Gesture App (Python)](#gesture-app-python)
  - [Website (Nuxt)](#website-nuxt)
  - [Infrastructure and Tooling](#infrastructure-and-tooling)
- [Architecture](#-architecture)
  - [Gesture App](#gesture-app-1)
  - [Website](#website-1)
- [Getting Started](#-getting-started)
  - [Prerequisites](#prerequisites)
  - [Cloning the Repository](#cloning-the-repository)
  - [Running the Gesture App](#running-the-gesture-app)
  - [Running the Website](#running-the-website)
  - [Environment Variables](#environment-variables)
- [Deployment](#-deployment)
- [Project Structure](#-project-structure)
- [Demo](#-demo)
- [Testing and Code Quality](#-testing-and-code-quality)
- [Privacy](#-privacy)
- [Troubleshooting](#-troubleshooting)
- [References](#-references)
- [Author](#-author)
- [Contributing](#-contributing)
- [License](#-license)

---

## 🔗 Useful Links

- **Live website:** [xmas26.arturbomtempo.dev](https://xmas26.arturbomtempo.dev/)
- **Personalized link example:** [xmas26.arturbomtempo.dev/?para=Maria](https://xmas26.arturbomtempo.dev/?para=Maria)
- **Website video:** [O nascimento de Jesus: a promessa que atravessou gerações](https://youtu.be/dKx2m4u5HhQ) (in Portuguese)

---

## 📝 About the Project

The project began with a simple question: how can a Christmas card become something you experience instead of something you just watch? The answer was the **gesture app**. Whoever stands in front of the camera builds their own tree with their hands, at their own pace. Once the tree is decorated there is no mandatory order: the star, the gifts, the camera angle, the zoom and the spin all work independently.

The main technical challenge was making gestures respond at the natural pace of the hand without ever being mistaken for one another. A real finger twirl, for example, does not look like a circle to the camera, because the fingertip keeps moving towards and away from the lens. The app therefore measures rotation from the fingertip's own recent motion, after stretching that motion back into a round shape. The result is a tree that grows at the speed of the twirl, stops right after the finger stops and turns the same way the finger appears to turn on screen.

The **website** brings the experience to anyone, with no camera and nothing to install. The same character tree is drawn with Canvas 2D: it grows, lights its star and opens into a wave of light that reveals the page. From there, the content focuses on what Christmas truly celebrates: the birth of Jesus, time with family and love that is meant to be shared. Anyone can create a link with someone's name (`?para=Name`), and the greeting, the page title and the WhatsApp link preview will all address that person by name. The website content is written in Brazilian Portuguese.

This is a personal project: a Christmas gift in the form of code, made to be shared with friends and family, and a study in real time rendering, computer vision and web performance.

---

## ✨ Key Features

### Gesture App

- **3D tree made of characters:** the trunk, branches, lights, ornaments, gifts and snow form a 3D point cloud projected onto a character grid with shading, color and glow.
- **Built at the pace of your hand:** the tree grows and gets decorated while the index finger twirls, speeds up with faster twirls and stops right after the hand does.
- **Independent controls:** once the tree is decorated, the star, gifts, camera, zoom and spin work in any order.
- **Two hands at once:** each hand is tracked separately, and two open hands control the zoom.
- **Free camera and spin with momentum:** the view from above or below stays where it was left, and the tree spins like a flywheel, keeping some of its momentum.
- **Animated finale:** the words **MERRY CHRISTMAS** decode out of bits, followed by a customizable message and signature.
- **Automatic mode:** the full show plays by itself with no camera, which is ideal for presentations and recordings.
- **Minimal interface:** a quiet title screen, a soft glow that follows the fingertip and a small live camera card that shows the detected hands and the recognized gesture.
- **Smart camera selection:** on macOS the built-in camera is chosen by default, even when an iPhone is connected through Continuity Camera.
- **Screenshots:** the current frame can be saved as a PNG with a single key.

| Gesture            | How to do it                                                             | What it does                                           |
| :----------------- | :----------------------------------------------------------------------- | :----------------------------------------------------- |
| **Open hand**      | Show an open hand and hold it still for a moment                         | A spark of light falls and plants the base of the tree |
| **Index twirl**    | Point your index finger and draw circles in the air                      | Builds and decorates the tree; once built, spins it    |
| **Pinch**          | Bring the tips of the thumb and index finger together, like an "OK" sign | Lights the star                                        |
| **Point down**     | Point your index finger down, or make a short downward move with it      | Drops the gifts                                        |
| **Closed hand**    | Make a fist and move it up or down                                       | Shows the tree from below or from above                |
| **Two open hands** | Spread both hands apart or bring them together                           | Zooms in or out                                        |

Gestures work best with good lighting, the whole hand inside the frame and the palm facing the camera. The camera card in the top right corner shows which gesture is being recognized, so it is easy to tell what the app is seeing.

### Website

- **Animated Canvas 2D intro:** a seed of light falls, a bed of snow forms, the tree grows in characters, receives lights and ornaments, lights its star and bursts into a wave of light that reveals the page.
- **Lightweight on mobile:** scene density adapts to the screen size, resolution drops automatically on slower devices and the intro waits for the browser to become idle before starting, so the animation stays smooth.
- **Accessible:** a "Skip intro" button (or the `Esc` key), plus support for the system's reduced motion preference, which skips the animation automatically.
- **Personalized greeting:** the `?para=Name` query parameter changes the greeting ("Feliz Natal, Name!"), the page title and the description used in link previews.
- **Shareable greeting card:** the final section builds the personalized link from a name, with buttons to copy it or send it through WhatsApp.
- **Content about the meaning of Christmas:** sections about time with family, the birth of Jesus (including the passage from Luke 2:10-11) and an original embedded YouTube video that only loads the player when clicked.
- **SEO and link previews:** Open Graph and Twitter metadata, a custom preview image, a canonical link and iOS icons.
- **Fully responsive:** a mobile first layout with its own menu and WebP images optimized for each screen size.

---

## 🛠 Tech Stack

### Gesture App (Python)

- **Language:** [Python](https://www.python.org/) 3.10 or newer
- **Window, drawing and input:** [pygame-ce](https://pyga.me/) 2.5
- **Vectorized 3D scene and rendering:** [NumPy](https://numpy.org/) 1.26 or newer
- **Hand tracking:** [MediaPipe Hand Landmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker) 0.10 (21 landmarks per hand, up to two hands)
- **Webcam capture:** [OpenCV](https://opencv.org/) 4.9 or newer
- **Camera names on macOS:** [PyObjC AVFoundation](https://pyobjc.readthedocs.io/)

### Website (Nuxt)

- **Framework:** [Nuxt](https://nuxt.com/) 4 with [Vue](https://vuejs.org/) 3 (Composition API and `<script setup>`)
- **Language:** [TypeScript](https://www.typescriptlang.org/) 6
- **Animation:** plain Canvas 2D with a custom engine in `site/app/engine`, no animation libraries
- **Styling:** component scoped CSS, BEM naming and global CSS custom properties
- **Utilities:** [VueUse](https://vueuse.org/) and [Lucide](https://lucide.dev/) icons
- **Fonts:** [@nuxt/fonts](https://fonts.nuxt.com/) with JetBrains Mono, Fraunces and Inter

### Infrastructure and Tooling

- **Website hosting:** [Vercel](https://vercel.com/)
- **Python quality:** [Ruff](https://docs.astral.sh/ruff/) and [pytest](https://docs.pytest.org/)
- **Website quality:** [Prettier](https://prettier.io/) and [vue-tsc](https://github.com/vuejs/language-tools) for type checking

---

## 🏗 Architecture

The repository is a simple monorepo with two independent projects, each with its own dependencies and commands. They share no code, only the visual idea: a 3D point cloud that is rotated, projected and converted into colored characters using a depth buffer per cell.

### Gesture App

The app is a single Python package, `xmas`, split into modules with clear and separate responsibilities. Input, interpretation, scene state and drawing never mix.

```
Webcam ─▶ camera.py ─▶ gestures.py ─▶ director.py ─▶ renderer.py ─▶ Screen
          landmarks     gestures       scene state    colored characters
```

- **`camera.py`:** captures the webcam and runs MediaPipe on a background thread, so the window opens instantly and never stalls.
- **`gestures.py`:** turns the 21 landmarks of each hand into gestures, with a dedicated recognizer per hand.
- **`director.py`:** drives the show from the gestures: how much of the tree has been built, the star, the camera, the zoom and the spin with momentum.
- **`geometry.py` and `renderer.py`:** generate the scene as a point cloud and convert it into characters, fully vectorized with NumPy.
- **`effects.py`, `title.py` and `hud.py`:** sky, snow, bloom, the animated finale and the minimal interface.
- **`timeline.py`:** defines when each part of the story happens: planting, trunk, branches, decorations, star, gifts and finale.
- **`app.py`:** window, main loop, keyboard, mouse and command line options.

#### Design Decisions

- **Playhead and target:** gestures move a target along the story, and the playhead chases that target at a limited speed. The tree therefore grows at the pace of the hand while the animation always stays smooth.
- **Two clocks:** story time controls what has been built, while wall time keeps the twinkles, the flicker and the snow moving even when the story waits for the user.
- **Direction from the screen:** the twirl direction is measured in 2D, from the orientation of the motion in the image. MediaPipe depth estimates were evaluated and rejected because they flipped the direction on real footage.
- **Gestures that never collide:** each gesture relies on signals the others lack. The pinch requires a bent index finger with the other fingers straight, which separates it from a fist and from pointing.
- **Single moment gestures:** planting and the pinch fire once and only fire again after the hand changes shape, so holding a pose never repeats an action.
- **Fully vectorized rendering:** the whole scene is computed with NumPy on every frame, with no per point Python loops. A full frame takes about 4 ms on a modern laptop, and the window targets 60 frames per second.

#### How Gesture Recognition Works

- **Landmarks:** MediaPipe returns 21 points per hand, normalized to the camera frame and mirrored like a selfie. Distances are measured in units of frame height and most thresholds are relative to the size of the hand, so recognition works near or far from the camera.
- **Smoothing:** the fingertip position goes through a [1€ filter](https://gery.casiez.net/1euro/), which removes jitter when the hand is slow while keeping latency low when it moves fast.
- **Twirl:** the recent fingertip path is whitened with PCA to undo the flattening caused by the finger moving towards the lens, then the turning of its heading gives the angular speed. Straight moves, waves and a resting hand do not count. A reversal mid twirl must last a moment before the tree follows, so a single misread frame never yanks the tree the other way.
- **Open hand:** fires when the hand turns open and holds still for a moment, and fires again only after the hand closes in between.
- **Pinch:** fires as soon as the thumb and index fingertips meet in an "OK" sign, confirmed over two consecutive frames so a blurred frame never triggers it.
- **Point down:** a downward movement is judged as a whole, from the moment the finger leaves rest until it stops, and only a short, straight movement drops the gifts.
- **Closed hand:** moving a fist up or down tilts the view at the pace of the hand. Opening or pointing the hand releases the view immediately, so the hand can come back without undoing it.
- **Zoom:** the change in distance between two open hands scales the scene.

These rules were tuned and validated against real webcam footage as well as synthetic hands, with checks for false triggers such as raising the hand, waving and resting.

### Website

The website is a single page Nuxt application, with components organized by domain and an animation engine written in plain TypeScript, independent of Vue.

```
TreeIntro (Vue) ─▶ ChristmasTreeIntro ─▶ TreeRenderer ─▶ GlyphAtlas ─▶ Canvas
                   clock and camera      depth buffer     glyph
                                         and shading      cache
```

- **`engine/scene.ts`:** builds the scene (snow, trunk, branches, ornaments and lights) as typed arrays sorted by the moment each point appears.
- **`engine/renderer.ts`:** projects the points, resolves depth per cell, shades them and draws each character.
- **`engine/glyphs.ts`:** caches every character and color combination in small atlas pages, rendering missing glyphs before drawing so WebKit on iPhone stays smooth.
- **`engine/quality.ts`:** measures frame times and lowers resolution and bloom on slower devices.
- **`engine/intro.ts`:** controls the timeline, the camera and the final shockwave, which becomes a CSS mask that reveals the page.
- **`composables/`:** intro state, recipient name (`?para=`), active menu section and the public site URL.
- **`components/`:** `intro`, `layout` (header, footer and night sky), `home` (page sections) and `common` (buttons, headings and video).

---

## 🔧 Getting Started

### Prerequisites

- **Python** 3.10 or newer, for the gesture app.
- **A webcam** (optional): without one, use the automatic mode.
- **Node.js** 20 or newer and **npm**, for the website.
- **An internet connection on the first app run,** to install the dependencies and download the MediaPipe hand model (about 8 MB, cached in `~/.cache/gesture-tree/`, or in `$XDG_CACHE_HOME/gesture-tree/` when that variable is set).
- **Camera permission on macOS:** allow camera access for the Terminal or your editor in **System Settings > Privacy & Security > Camera**.

The gesture app was developed and tested on macOS. It uses only cross platform libraries, so it is expected to run on Windows and Linux as well; camera names are listed on macOS only.

### Cloning the Repository

```bash
git clone https://github.com/arturbomtempo-dev/gesture-tree.git
cd gesture-tree
```

### Running the Gesture App

```bash
cd gesture-tree
python3 main.py
```

On the first run, `main.py` creates a virtual environment (`.venv`) and installs the dependencies automatically. Later runs open the window right away, and if a newer version needs additional packages, they are installed into the existing environment.

To set up the environment manually:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 main.py
```

On Windows, activate the environment with `.venv\Scripts\activate`.

The app can also be installed as a package, which provides the `xmas` command. It can be started with `python3 -m xmas` as well.

```bash
pip install -e ".[dev]"
xmas
```

| Option                      | Description                                                          |
| :-------------------------- | :------------------------------------------------------------------- |
| `--auto`                    | Plays the full show without the camera                               |
| `--fullscreen`              | Starts in fullscreen                                                 |
| `--size WxH`                | Window size, for example `1200x900`                                  |
| `--camera INDEX`            | Camera to use (default: the built-in camera)                         |
| `--list-cameras`            | Lists the available cameras and exits                                |
| `--message TEXT`            | Message shown below MERRY CHRISTMAS                                  |
| `--signature TEXT`          | Signature shown in the footer                                        |
| `--seed NUMBER`             | Random seed for the tree (default: `2026`)                           |
| `--screenshot SECONDS FILE` | Saves the automatic mode frame at the given time to a file and exits |

```bash
python3 main.py --fullscreen
python3 main.py --auto --message "Happy holidays to the whole team!"
python3 main.py --list-cameras
python3 main.py --camera 1
python3 main.py --screenshot 20 tree.png
```

| Key or action | Function                                        |
| :------------ | :---------------------------------------------- |
| `Enter`       | Plays the full show in automatic mode           |
| `Space`       | Pauses or resumes                               |
| `R`           | Restarts the scene                              |
| `C`           | Switches to the next camera                     |
| `F`           | Toggles fullscreen                              |
| `S`           | Saves the current frame as a PNG on the Desktop |
| `+` and `-`   | Adjust the idle spin speed of the tree          |
| `Esc` or `Q`  | Quits (in fullscreen, `Esc` exits fullscreen)   |
| Mouse drag    | Rotates and tilts the tree                      |
| Mouse wheel   | Zooms                                           |

### Running the Website

```bash
cd site
npm install
npm run dev
```

The website is available at **http://localhost:3000**. To try the personalization, open **http://localhost:3000/?para=Maria**.

| Command             | Description                                   |
| :------------------ | :-------------------------------------------- |
| `npm run dev`       | Starts the development server with hot reload |
| `npm run build`     | Builds the production version into `.output/` |
| `npm run preview`   | Serves the production build locally           |
| `npm run generate`  | Generates the website as static files         |
| `npm run typecheck` | Checks the TypeScript types                   |
| `npm run format`    | Formats the code with Prettier                |

> [!TIP]
> To watch the intro again during development, just reload the page. If reduced motion is enabled in your system settings, the intro is skipped on purpose.

### Environment Variables

Only the website uses environment variables. Copy the example file and set your domain:

```bash
cd site
cp .env.example .env
```

| Variable               | Description                                                                                                                                                       | Example                            |
| :--------------------- | :---------------------------------------------------------------------------------------------------------------------------------------------------------------- | :--------------------------------- |
| `NUXT_PUBLIC_SITE_URL` | Public address of the website, used for the canonical link, shared links and the preview image. When it is not set, the website falls back to the request origin. | `https://xmas26.arturbomtempo.dev` |

> [!NOTE]
> The `NUXT_PUBLIC_` prefix exposes the value to the browser. This is intentional and safe: the site URL is public, and the greeting card needs it on the client.

---

## 🚀 Deployment

The website is deployed on **Vercel**, which detects Nuxt automatically.

1. Import the repository into Vercel.
2. Under **Root Directory**, select the `site` folder.
3. Under **Environment Variables**, add `NUXT_PUBLIC_SITE_URL` with the final domain (for example, `https://xmas26.arturbomtempo.dev`).
4. Deploy. Every push to the main branch publishes a new version.

To build and test the production version locally:

```bash
cd site
npm run build
npm run preview
```

The gesture app runs locally and has no deployment step.

---

## 📂 Project Structure

```
.
├── gesture-tree/                # Python gesture app
│   ├── main.py                  # Entry point: prepares the environment and opens the window
│   ├── pyproject.toml           # Package metadata and Ruff and pytest configuration
│   ├── requirements.txt         # Runtime dependencies
│   ├── requirements-dev.txt     # Development dependencies (Ruff and pytest)
│   ├── xmas/                    # Source code
│   │   ├── __init__.py          # Package version and author
│   │   ├── __main__.py          # Enables python3 -m xmas
│   │   ├── app.py               # Window, main loop, keyboard, mouse and options
│   │   ├── camera.py            # Webcam and hand tracking on a background thread
│   │   ├── gestures.py          # Gesture recognition
│   │   ├── director.py          # Drives the show from the gestures
│   │   ├── timeline.py          # When each part of the story happens
│   │   ├── geometry.py          # 3D scene as a point cloud
│   │   ├── renderer.py          # Turns the scene into colored characters
│   │   ├── effects.py           # Sky, stars, snow, bloom and vignette
│   │   ├── title.py             # MERRY CHRISTMAS finale
│   │   └── hud.py               # Title screen, fingertip trail and camera card
│   └── tests/                   # Automated tests
│       ├── handmade.py          # Synthetic hands and motion scripts
│       ├── test_gestures.py     # Gesture recognition tests
│       └── test_director.py     # Show direction tests
│
├── site/                        # Nuxt website
│   ├── nuxt.config.ts           # Nuxt configuration, fonts and global metadata
│   ├── package.json             # Dependencies and scripts
│   ├── .env.example             # Environment variables example
│   ├── public/                  # WebP images, favicon, iOS icon and preview image
│   └── app/
│       ├── app.vue              # Application root
│       ├── pages/               # Home page and SEO metadata
│       ├── layouts/             # Layout with sky, header, footer and intro
│       ├── components/
│       │   ├── intro/           # Animated tree intro
│       │   ├── layout/          # Header, footer and night sky
│       │   ├── home/            # Sections: home, together, meaning and share
│       │   └── common/          # Button, section heading, video and more
│       ├── composables/         # Intro state, recipient, active section and site URL
│       ├── engine/              # Canvas 2D animation engine
│       ├── data/                # Static content, navigation and SEO data
│       ├── utils/               # Display helpers and recipient name formatting
│       ├── plugins/             # Reveal on scroll directive
│       └── assets/css/          # Global styles and theme variables
│
├── CITATION.cff                 # Citation metadata
├── CONTRIBUTING.md              # Contribution guide (branching, commits, pull requests)
├── LICENSE.md                   # MIT License
└── README.md                    # This document
```

---

## 🎥 Demo

### Gesture App

<p align="center">
  <img src="https://arturbomtempo-dev.github.io/arturbomtempo-cdn/assets/demos/gesture-tree/demo.gif" alt="A 3D Christmas tree made of characters being planted, built, decorated and lit with hand gestures in front of a webcam" width="100%">
</p>

<p align="center">
  <i>From the title screen to the closing message: planting, building, decorating and lighting the tree in real time, using only hand gestures.</i>
</p>

### Website

<p align="center">
  <a href="https://xmas26.arturbomtempo.dev/">
    <img src="https://xmas26.arturbomtempo.dev/og-image.jpg" alt="Preview of the Feliz Natal website with the character tree" width="100%">
  </a>
</p>

<p align="center">
  <i>Visit <a href="https://xmas26.arturbomtempo.dev/">xmas26.arturbomtempo.dev</a> to watch the full intro and create a personalized link.</i>
</p>

---

## 🧪 Testing and Code Quality

### Gesture App

The test suite runs without a camera. It relies on synthetic hands (`tests/handmade.py`): landmark sequences that mimic a real hand, including tremor, sensor noise and dropped frames, scripted into still poses, strokes, circles and twirls. The 120 tests cover, among other cases:

- twirls in both directions, flat and uneven loops, and the reaction time when a twirl starts and stops;
- gestures that must never fire by mistake, such as a pinch from a closed fist or gifts dropping during a twirl;
- single moment gestures that fire once and fire again only after the hand changes shape;
- the pace of the build, the spin direction from any angle, the independence of the controls, the persistence of the view, and the zoom and tilt limits.

When changing gesture recognition, add tests with synthetic hands that cover both the new behavior and the gestures it must not be confused with.

```bash
cd gesture-tree
pip install -r requirements-dev.txt
pytest
ruff check .
ruff format --check .
```

_Tools: pytest and Ruff._

### Website

```bash
cd site
npm run typecheck
npx prettier --check .
```

_Tools: vue-tsc and Prettier._ The intro performance was validated with automated Chrome and WebKit sessions through Playwright, simulating a slow CPU, a mobile network and a phone screen.

---

## 🔒 Privacy

All gesture processing happens locally. Camera frames are analyzed in memory to find the hands and are never stored or sent anywhere. The only network access is the one time download of the MediaPipe hand model from Google's public model storage. The website collects no data: the recipient name lives only in the link.

---

## 🩺 Troubleshooting

| Problem                                          | Solution                                                                                                                             |
| :----------------------------------------------- | :----------------------------------------------------------------------------------------------------------------------------------- |
| The camera does not open on macOS                | Allow camera access for the Terminal (or the editor) in **System Settings > Privacy & Security > Camera**, then start the app again. |
| The wrong camera opened (for example, an iPhone) | Press `C` to switch cameras, or run `--list-cameras` and then `--camera INDEX`.                                                      |
| Gestures are missed or feel slow                 | Improve the lighting, keep the whole hand inside the frame and face the palm towards the camera.                                     |
| The star does not light                          | The star only lights once the tree is decorated. Keep the other fingers up while pinching, so the pinch is not mistaken for a fist.  |
| The first run takes a while                      | The dependencies are being installed and the hand model downloaded. This only happens once.                                          |
| `Dependencies are still missing`                 | Install them manually with `.venv/bin/pip install -r requirements.txt`.                                                              |
| No webcam is available                           | Run `python3 main.py --auto` or press `Enter` on the title screen.                                                                   |
| The website intro does not play                  | Reduced motion is enabled in the system settings, so the intro is skipped on purpose.                                                |

---

## 📖 References

- **Hand tracking:** [MediaPipe Hand Landmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker)
- **Motion smoothing:** [1€ Filter (One Euro Filter)](https://gery.casiez.net/1euro/)
- **Window and drawing:** [pygame-ce documentation](https://pyga.me/docs/)
- **Vectorized computing:** [NumPy documentation](https://numpy.org/doc/)
- **Webcam capture:** [OpenCV VideoCapture](https://docs.opencv.org/4.x/d8/dfe/classcv_1_1VideoCapture.html)
- **Linting and formatting:** [Ruff documentation](https://docs.astral.sh/ruff/)
- **Website framework:** [Nuxt documentation](https://nuxt.com/docs)
- **Composables:** [VueUse documentation](https://vueuse.org/functions)
- **Canvas 2D:** [Canvas API on MDN](https://developer.mozilla.org/en-US/docs/Web/API/Canvas_API)
- **Link previews:** [The Open Graph protocol](https://ogp.me/)
- **Style guide:** [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) and the [contribution guide](./CONTRIBUTING.md)

---

## 👥 Author

| Name                 | Photo                                                                                                                 | GitHub                                                                                                                                                                                            | LinkedIn                                                                                                                                                                                                   | Gmail                                                                                                                                                                                    |
| -------------------- | --------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Artur Bomtempo Colen | <div align="center"><img src="https://avatars.githubusercontent.com/u/96635074?v=4" width="70px" height="70px"></div> | <div align="center"><a href="https://github.com/arturbomtempo-dev"><img src="https://arturbomtempo-dev.github.io/arturbomtempo-cdn/assets/icons/github.png" width="50px" height="50px"></a></div> | <div align="center"><a href="https://www.linkedin.com/in/artur-bomtempo/"><img src="https://arturbomtempo-dev.github.io/arturbomtempo-cdn/assets/icons/linkedin.png" width="50px" height="50px"></a></div> | <div align="center"><a href="mailto:arturbcolen@gmail.com"><img src="https://arturbomtempo-dev.github.io/arturbomtempo-cdn/assets/icons/gmail.png" width="50px" height="50px"></a></div> |

---

## 🤝 Contributing

Suggestions and improvements are welcome.

1. Fork the project.
2. Create a branch for your change (`git checkout -b feat/my-feature`).
3. Commit your changes (`git commit -m 'feat: add new feature'`) following the [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) convention.
4. Before opening a pull request, run the tests and checks of the project you changed (see [Testing and Code Quality](#-testing-and-code-quality)).
5. Push the branch (`git push origin feat/my-feature`).
6. Open a **Pull Request**.

Branch naming, commit rules and the review process are described in [`CONTRIBUTING.md`](./CONTRIBUTING.md). To cite this project, use the metadata in [`CITATION.cff`](./CITATION.cff).

---

## 📄 License

This project is distributed under the **[MIT License](./LICENSE.md)**.
