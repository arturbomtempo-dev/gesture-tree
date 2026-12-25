# 🎄 Gesture Tree

<div align="justify">
A Christmas project in two parts, both built around a 3D tree made entirely of characters. The original <b>Gesture Tree</b> is a desktop app in Python where you build, decorate and light the tree in the air with your own hand through the webcam. The <b>site</b> brings the same tree to the browser as an animated intro that opens a page about the true meaning of Christmas, with a personalized greeting you can send to the people you love.
</div>

<br>

<p align="center">
  <img src="https://arturbomtempo-dev.github.io/arturbomtempo-cdn/assets/demos/gesture-tree/demo.gif" alt="Gesture Tree demo: a 3D Christmas tree made of characters being planted, built, decorated and lit with hand gestures in front of a webcam" width="100%">
</p>

---

## 📦 Projects

| Folder | Project | Stack |
| --- | --- | --- |
| [`gesture-tree/`](./gesture-tree) | Interactive tree controlled by hand gestures through the webcam | Python, pygame-ce, NumPy, MediaPipe, OpenCV |
| [`site/`](./site) | Christmas website with the tree as an animated intro and personalized greetings | Nuxt 4, Vue 3, TypeScript, Canvas 2D |

---

## 🖐️ Gesture Tree

The full documentation, with gestures, architecture, options and tests, is in [`gesture-tree/README.md`](./gesture-tree/README.md).

```bash
cd gesture-tree
python3 main.py
```

On the first run, `main.py` creates a virtual environment and installs the dependencies automatically.

---

## 🌐 Site

A single page experience in Brazilian Portuguese. A tree of characters grows on the screen, lights its star and bursts into light to reveal the page. Adding `?para=Name` to the address personalizes the greeting, the page title and the link preview, and the share section builds that link for you.

```bash
cd site
npm install
npm run dev
```

| Command | Description |
| --- | --- |
| `npm run dev` | Starts the development server at `http://localhost:3000` |
| `npm run build` | Builds the site for production |
| `npm run preview` | Serves the production build locally |
| `npm run typecheck` | Checks the TypeScript types |
| `npm run format` | Formats the code with Prettier |

Set `NUXT_PUBLIC_SITE_URL` to the public address of the site so shared links and preview images point to the right domain. See [`site/.env.example`](./site/.env.example).

---

## 📂 Repository Structure

```
.
├── gesture-tree/            # Python app controlled by hand gestures
│   ├── xmas/                # Source code
│   ├── tests/               # Automated tests
│   ├── main.py              # Entry point
│   └── README.md            # Full documentation
│
├── site/                    # Nuxt website
│   ├── app/                 # Pages, components, composables and the canvas engine
│   ├── public/              # Images, icons and preview image
│   └── nuxt.config.ts       # Nuxt configuration
│
├── LICENSE.md               # MIT License
└── README.md                # This document
```

---

## 👤 Author

Written and developed by **[Artur Bomtempo](https://www.arturbomtempo.dev)**.

## 📄 License

This project is distributed under the **[MIT License](./LICENSE.md)**.
