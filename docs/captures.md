# Screen captures

Part of the [Sentinel documentation](../README.md#documentation).

The **Captures** page, under **Results** in the menu, takes screenshots and
screen recordings and keeps them in a library. Choose what to capture, then
press **Take a screenshot** or **Start recording**, and **Stop recording** to
end a recording. Each capture is saved in the folder and the format chosen in
Settings, under a name that says what it shows.

## What it captures

| Choice | What it captures | How |
|---|---|---|
| **Screen** | The whole screen, a window or a tab | The browser the web app is open in asks which one |
| **Web page** | A web page, in a browser window of its own | The browser a card runs in, in a clean session or a saved profile |
| **Android** | A running emulator or phone | The device's own tools, through `adb` |
| **iOS simulator** | A running simulator | Xcode's `simctl` |

**Screen.** Browsers let a page capture the screen only when it is open at a
safe address, so open Sentinel at `http://127.0.0.1` or `http://localhost`.
Chrome, Edge, Firefox and Safari all can. **Record the sound too** adds the
sound of the tab or of the computer, when the browser offers it. A recording
ends with **Stop recording**, or when you stop sharing in the browser's own
bar.

**Web page.** Type the address and press **Open the page**. The page opens in
a visible window, where you use it as you would: sign in, scroll, open a menu.
The screenshot and the recording are of that window. **Close the browser**
closes it.

**Android and iOS simulator.** Start the device on the Devices page first; the
list shows the devices that are running, and **Look again** reads it anew.
Android records in parts of three minutes, which are joined into one video. A
real iPhone is captured from the [Inspector](inspector.md), which reaches it
through Appium.

## A shortcut for a screenshot

A keyboard shortcut takes a screenshot of the screen from any page of Sentinel.
Set it on the Settings page, under **Screen captures**: click the box under
**Screenshot shortcut**, then press the keys; the box shows them as you hold
them. A shortcut is `Ctrl`, `Alt` or `Command` held with another key, or a
function key. It is kept for the browser you are in, and **Remove the
shortcut** takes it away.

Press the keys, and the browser asks which screen, window or tab to capture.
The picture it took is then shown over the page: drag over the area to keep, or
press `Enter` to keep the whole picture. `Esc` takes no screenshot. The picture
is saved in the library like any other. The keys are heard while a page of
Sentinel is in front: a browser gives a page no keys that are pressed
elsewhere.

## File names

A capture is named `image` or `video`, then the time it was taken, to the
second, then what it shows:

- a device: its model and its system, such as `Pixel-9-Android-16`;
- a web page: the browser and its version, after the phone or tablet the
  browser acts as, when Settings chooses one;
- the screen: the computer's system and its version, such as `macOS-27.2`.

```text
image-2026-12-06_15-30-45-Pixel-9-Android-16.png
video-2026-12-06_15-31-02-iPhone-17-iOS-26.5.mp4
image-2026-12-06_15-32-10-Chromium-143.0.7499.40.png
video-2026-12-06_15-33-00-macOS-27.2.mp4
```

A name that is already taken gets `-2`, `-3` and so on.

## Formats and folder

Set on the Settings page, under **Screen captures** (or under
`[tool.sentinel.screen_captures]`):

| Setting | Choices | At first |
|---|---|---|
| **Folder** | Inside the project, or a full path | `.sentinel/captures` |
| **Pictures** | PNG, JPEG or WebP | PNG |
| **Quality of JPEG and WebP** | From 1 to 100 | 90 |
| **Videos** | MP4 (H.264), WebM (VP9) or GIF | MP4 |

```toml
[tool.sentinel.screen_captures]
folder = ".sentinel/captures"
image_format = "png"     # png, jpeg or webp
image_quality = 90       # JPEG and WebP, from 1 to 100
video_format = "mp4"     # mp4, webm or gif
```

PNG keeps text sharp. MP4 plays everywhere. GIF has no sound and fits in a bug
report. Sentinel converts with FFmpeg, which comes with it in the
`imageio-ffmpeg` package: nothing is installed for it. The video of a device is
already MP4, so it is kept as it is when MP4 is chosen.

## The library

Below the panel, **Library** shows every capture in the folder, the newest
first. **Pictures** and **Videos** show one kind only, and the search box finds
a capture by its name. Press a capture to see it large, or to play a video;
there it can be downloaded or deleted. Deleting asks first. A file you put in
the folder yourself shows up too.

## Drawing on a picture

Press **Edit** on a picture in the library to draw on it. The tools are along
the top:

| Tool | What it draws |
|---|---|
| **Arrow**, **Box**, **Circle** | Dragged out on the picture |
| **Pen** | A line where the mouse goes |
| **Marker** | A see-through band of colour over what matters |
| **Note** | Text typed where you click, on a band that keeps it readable |
| **Hide a private detail** | A black box over a password, a name or an address |
| **Numbered step**, **Tick**, **Cross**, **Exclamation mark**, **Question mark** | An icon where you click; the steps count up by themselves |

**Choose and move** picks a shape to move, resize or turn, and a colour or a
line width chosen then changes it. The Delete key removes the chosen shapes,
`Ctrl+Z` undoes and `Ctrl+Shift+Z` does again (`Cmd` on a Mac).

**Save** keeps the picture as a new capture beside the original, with
`-edited` added to its name, in the format Settings names. The shapes are kept
too, in `.edits` in the folder: opening the edited picture again shows them,
still movable, and saving replaces it. The original is never changed. The
editor is built on [Fabric.js](https://fabricjs.com/), which comes with
Sentinel.

## Cutting a video

Press **Cut** on a video in the library to trim its ends or take parts out of
it. Pause the video where a part starts or ends; the button beside each time
takes that moment, or type the time in seconds.

| Part | What it does |
|---|---|
| **Keep** | **Start (seconds)** and **End (seconds)** trim the beginning and the end |
| **Cut out a part** | **From (seconds)** and **To (seconds)** choose a part, and **Cut out** takes it away; the button beside it puts it back |
| **Keep the sound** | Off, the video is saved without sound |

The bar under the video shows the parts kept, and while the video plays the
parts cut out are skipped, so it plays as it will be saved.

**Save** keeps the cut video as a new capture beside the original, with
`-edited` added to its name, in the format Settings names; FFmpeg cuts it to
the tenth of a second. The cuts are kept too, in `.edits`: opening the cut
video again shows the original with the same cuts, and saving cuts it again.
