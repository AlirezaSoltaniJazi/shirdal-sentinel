# Evidence: screenshots, video and logs

Part of the [Sentinel documentation](../README.md#documentation).

Set on the Settings page (or under `[tool.sentinel.capture]`):

- **Screenshots:** only when a step fails (default), or after every step.
- **Video:** record every run: the browser of a web card as `video.webm`, the
  screen of the device of an Android or iOS card as `device.mp4`.

A card can decide about video for itself: **Video recording** in its card
settings is **As in Settings**, **Always record** or **Never record**
(`session: {video: true}` or `false` in the file). Use it to record one card
without recording all of them, or to keep one card out of the recordings.

Both are shown on the run's page and stored under `.sentinel/runs/<run id>/`.

**The video of a device** is made with what the systems bring: the screen
recorder of the Android device, reached through `adb`, and Xcode's for a
simulator. Nothing is installed for it.

- Android's recorder ends a file after three minutes, so a longer run comes in
  parts, `device.mp4`, `device-2.mp4` and so on, each shown on the run's page.
  A part is kept on the device while the run goes on, and taken off it after.
- A card that uses a browser and a device gets both videos.
- Xcode's recorder writes a picture only when the screen changes. So the last
  picture of a simulator's video is held until the run is over: a run on a
  screen that never changes keeps a video as long as the run, of that one
  picture.
- The screen of a real iPhone is not recorded yet. When a video cannot be made
  the run goes on, and its closing lines say why.
- A video shows what the screen showed: a secret typed into a field that does
  not hide it can be read there.

Tried here on an Android 16 emulator and an iOS 26.5 simulator with the
example cards: both videos were kept and play on the run's page. Not tried: a
real phone, and a run longer than three minutes, which is tested with a
stand-in recorder only.

## Logs of a run

A run can keep what was asked of the internet and what was written down while
its card ran. Each is a file under `.sentinel/runs/<run id>/`, linked from the
run's page, with the values of the card's secrets written as dots.

| What | For | File | Setting |
|---|---|---|---|
| Network log of the browser | Web cards | `browser.har` | `network_log` |
| Console of the browser | Web cards | `console.log` | `console_log` |
| Network log of the device | Android cards | `network.har` | `network_log` |
| Log of the app | Android and iOS cards | `device.log` | `device_log` |

```toml
[tool.sentinel.capture]
network_log = true     # off unless set
console_log = true     # off unless set
device_log = false     # on unless set
```

- **The network log of a browser** holds every request of the session with
  what was sent and answered: a HAR file, which browsers and API tools open.
  The browser writes it itself, so nothing is installed for it and no proxy is
  involved. A body that is not text, such as a picture, is noted and not
  kept, and a body is kept up to 64,000 characters.
- **The console** holds what the pages wrote to it, with how serious each line
  is and where in a script it came from, and the errors of scripts that
  nobody caught. A run whose pages wrote nothing keeps no file.
- A card that is checked in several languages opens a browser for each: it
  keeps one of each file per language, such as `browser-de-DE.har`.
- The network log of an Android device and the log of an app are described
  under [Devices](devices.md).
- An iOS run keeps no network log. A simulator uses the Mac's own network, so
  reading it means setting the Mac's proxy, and Sentinel leaves the Mac's
  settings alone. The [Network log](devices.md#network-log) page lists how to read a
  simulator by hand.

**Choosing for one run.** **Keep** beside the Run buttons of a card says what
the next run keeps: video, network log, console, log of the app. It starts as
**As the Settings and the card say**; switch that off to choose. The choice is
your own, stays for the runs that follow, and goes before what the Settings
and the card say. From the command line:

```bash
uv run sentinel run my-card --keep video,network,console
uv run sentinel run --keep none          # keep nothing, whatever the settings say
```

Tried here in Chrome and Chromium with the demo site: the requests with their
bodies and a line of the console were kept, a secret was written as dots, and
the choice beside **Run** was passed to the run.
