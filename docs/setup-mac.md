# Setting up a Mac for Android and iOS

Part of the [Sentinel documentation](../README.md#documentation).

## Setting up a Mac for Android and iOS

Web and API cards need nothing but Sentinel and a browser. Android and iOS
cards drive a device through [Appium](https://appium.io), which needs the
tools below. Install them once. The commands use [Homebrew](https://brew.sh):
install that first if `brew` is not there.

After any step, the **Platform health check** on the System page, or
`uv run sentinel health`, says what is in place and what is still missing.

### For both: Node.js and Appium

```bash
brew install node          # brings npm, which installs Appium
npm install -g appium
```

A run starts Appium by itself, and stops it again, so there is nothing to keep
running.

### Android

1. **Android Studio**, which brings the Android SDK, `adb` and the emulator:

   ```bash
   brew install --cask android-studio
   ```

   Open it once and let its setup wizard finish: it puts the SDK in
   `~/Library/Android/sdk`.
2. **The SDK's tools.** In Android Studio: Settings, Languages & Frameworks,
   Android SDK, SDK Tools. Tick **Android SDK Build-Tools**, **Android SDK
   Platform-Tools** and **Android Emulator**, and apply.
3. **Say where the SDK is.** Appium looks for it under `ANDROID_HOME`. Add
   these lines to `~/.zshrc`:

   ```bash
   export ANDROID_HOME="$HOME/Library/Android/sdk"
   export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
   ```

   The second line is for you: with it `adb devices` works in a terminal.
4. **Java.** Appium needs a Java under `JAVA_HOME`. Android Studio brings one;
   the health check finds it and gives the `export JAVA_HOME=...` line to
   copy into `~/.zshrc`. Without Android Studio's:

   ```bash
   brew install openjdk@17
   export JAVA_HOME="$(brew --prefix openjdk@17)/libexec/openjdk.jdk/Contents/Home"
   ```
5. **Appium's Android driver:**

   ```bash
   appium driver install uiautomator2
   ```
6. **A device.** An emulator: Android Studio, Device Manager, the plus sign.
   A system image without the Play Store ("Google APIs") lets Sentinel read
   the data and the network of every app. Or a phone: switch on USB debugging
   in its Developer options and plug it in.

### iOS

iOS apps are tested on a Mac only: Xcode runs nowhere else.

1. **Xcode**, from the App Store. Open it once, then let it finish from a
   terminal:

   ```bash
   sudo xcode-select -s /Applications/Xcode.app/Contents/Developer
   sudo xcodebuild -license accept
   sudo xcodebuild -runFirstLaunch
   ```
2. **An iOS simulator runtime:** Xcode, Settings, Components, or

   ```bash
   xcodebuild -downloadPlatform iOS
   ```
3. **Appium's iOS driver:**

   ```bash
   appium driver install xcuitest
   ```
4. **A device.** The runtime brings simulators: start one on the Devices
   page. The first run on a simulator takes a few minutes, while Appium builds
   the helper app that drives it. A real iPhone needs your Apple developer
   team as well: see [Real devices](devices.md#real-devices).

### For the logs

| For | Install |
|---|---|
| The network log of a device | `brew install mitmproxy`, or `uv add "shirdal-sentinel[network]"` beside Sentinel |
| The log of a real iPhone | `brew install libimobiledevice` |

The log of an Android device and of a simulator, a video of the device's
screen, and the network log and console of a browser need nothing more.

### Check it

Start Sentinel from a new terminal, so it sees the lines added to `~/.zshrc`,
and look at the health check:

```bash
uv run sentinel health            # everything
uv run sentinel health android    # one platform; ends with 1 while something is missing
```

Each platform should say **Ready**. Then start a device on the Devices page
and run **Example: Record shop app (Android)** or **(iOS)**: it installs the
demo app that comes with Sentinel and runs against it.

## Platform health check

Is everything installed that a platform needs? The **System** page answers it
per platform, and so does `sentinel health`. Each item says whether it is in
place, which version it is, and how to put it right, with the command to copy
where a command does it. The check only looks: it installs nothing and changes
nothing.

| Platform | What is looked for |
|---|---|
| Web | The browser the runs use, as the settings say, and the others a card can ask for: Chrome, Edge, and Playwright's Chromium, Firefox and WebKit. The video recorder, which is needed when runs record video |
| Android | The Android SDK and whether `ANDROID_HOME` names it, `adb`, the SDK's build tools, the emulator program, a device to run on (an emulator or a phone), Java, Node.js, Appium and its `uiautomator2` driver |
| iOS | Xcode (the whole of it, with its first start done), an iOS simulator runtime, a device to run on (a simulator or an iPhone), Node.js, Appium and its `xcuitest` driver |
| Extras | mitmproxy for the network log, and `idevicesyslog` for the log of a real iPhone |

A platform is **Ready**, has **things to put right**, or is **Not set up**:
its base (the Android SDK, Xcode) is not there at all, which is no fault for
someone who tests one platform only. An item marked optional does not hold a
platform back.

The check looks from where Sentinel runs, so it sees what a run sees. A tool
that only one terminal knows (its folder is added to the `PATH` by that
terminal's start-up file) is missing when Sentinel was started from somewhere
else. Two more things it finds that are easy to miss: an SDK that Sentinel
finds in its usual place while `ANDROID_HOME` is not set, which Appium needs;
and a `JAVA_HOME` that names a folder with no Java in it.

When Appium runs on another computer (`appium_url`), only whether it answers
is checked: its drivers cannot be read from here.

```bash
uv run sentinel health                 # every platform
uv run sentinel health android ios     # only these
uv run sentinel health web --json      # as JSON, for another program
```

The command ends with 1 when something needs putting right. A platform that
was never set up counts only when it is named: on a computer without the
Android SDK, `sentinel health android` ends with 1 and `sentinel health` does
not.

The check knows macOS first. On Linux and Windows it looks for the same
things, and what it says about installing them is written for a Mac. Tried
here on a Mac that has everything, and on the same Mac started with an empty
environment; not tried on Linux or Windows.
