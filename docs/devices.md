# Devices

Part of the [Sentinel documentation](../README.md#documentation).

The **Devices** page lists what Android and iOS cards can run on: every Android
emulator and iOS simulator of this computer, and the Android phones that are
plugged in. Each one shows its system version and whether it is running, the
running ones first.

Android and iOS each have a tab, and the page opens the one that was open
last.

- **Start** switches a device on, with its window; the arrow next to it starts
  it without one. **Stop** switches it off. The page follows a device while it
  starts.
- **Use for runs** makes the runs of that platform use the device. It is saved
  as `device` (Android) or `ios_device` (iOS) under `[tool.sentinel.mobile]`:
  an emulator by its name, a simulator by its id. A card can name its own
  device under **Card settings**, the same way.
- **A run starts the device it names** when it is off, waits until it can take
  an app, and leaves it running. With no device named, a run uses the one that
  is running.

The same from the command line:

```bash
uv run sentinel devices                           # list them
uv run sentinel devices start Pixel_9             # by name, or by the id in the list
uv run sentinel devices start "iPhone 17" --no-window
uv run sentinel devices stop Pixel_9
```

## Several devices at once

One run can use several devices, or several browsers, at the same time. The **Test distribution** page, under **Run** in the menu, takes the devices and browsers, the cards (none picked: all of them), and a way to run them:

| Way | What it does |
|---|---|
| **Sequential** | Every card on each device, one device after another |
| **Parallel** | Every card on each device, all devices at once |
| **Spread** | The cards shared out between the devices, so each card runs once |

**Spread** gives the longest card to whichever device is free first, then the next longest, until no card is left. How long a card takes comes from **Weigh cards by**: its **Last run times** (the median of its last five runs; a card that never ran is weighed by its steps), its **Steps**, or **One each**. Five cards of 10, 10, 10, 9 and 9 minutes take 28 minutes on two devices instead of 48 on one. **Show the plan** says which device would run which card and how long the run should take, and runs nothing.

A card runs only on the devices or browsers of its platform. The cards of a platform with none picked are left out, and the plan names them. API cards need no device: pick **API**, or give `--on api`, to run them once. Each device keeps its own Appium ports, and runs the cards itself even when a card names another device.

A card's own page runs that one card the same way. The arrow next to **Run** offers **On several devices or browsers…**: pick the devices or browsers of the card's platform, then **Sequential** or **Parallel**. It runs the card as it is saved, so compile it first.

The same from the command line, with `--on` once for each device or browser:

```bash
uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread
uv run sentinel run --on chromium --on firefox --on webkit
uv run sentinel run --on chromium --on api
uv run sentinel run --on "iPhone 17" --on "iPhone 16" --mode sequential
uv run sentinel run --on Pixel_9 --on Pixel_8 --mode spread --balance steps --plan
```

`--mode parallel` is the default.

## Real devices

Real phones are on the Devices page too, before the emulators and simulators,
with how each is reached (by cable or over the network) and, when it is not
ready, what it still needs.

**An Android phone by cable.** Switch on Developer options and USB debugging on
the phone and plug it in. The phone asks whether to allow this computer: until
you say yes, the page shows it as *Needs a yes on the device*.

**An Android phone over the network.** Open **Connect an Android phone over the
network** on the page. Both must be on the same network.

1. On the phone: Settings › Developer options › Wireless debugging, switched on.
2. A phone that was never connected to this computer is paired first: tap
   *Pair device with pairing code* on the phone, and give the page the address
   and the six digits it shows.
3. Connect to the address the phone shows at the top of Wireless debugging.

Phones that offer themselves on the network are listed with a **Connect**
button. A phone that is plugged in can also go on over Wi-Fi without pairing:
press **Use over Wi-Fi** in its row, then unplug it. **Disconnect** lets a
phone on the network go.

```bash
uv run sentinel devices pair 192.168.1.23:37199 --code 123456
uv run sentinel devices connect 192.168.1.23:41851
uv run sentinel devices disconnect 192.168.1.23:41851
```

**A real iPhone or iPad** is listed once it is plugged in and trusts this
computer; **Pair** answers a phone that asked. To run a card on one it needs
Developer Mode switched on (Settings › Privacy & Security on the phone), and
your Apple developer team, for signing the helper app that drives it:

```toml
[tool.sentinel.mobile]
ios_team = "ABCDE12345"    # the ten-character id of your team at Apple
```

With no device named, an iOS run uses the simulator that is running, and with
none running an iPhone that is ready.

A real device is not started or stopped from the page. A run that names one
which is not ready ends with what it still needs.

## Device logs

A device writes down what it and its apps do: logcat on Android, the system
log on iOS. Press the log button in the row of a running device on the Devices
page to read it live.

- **App** shows only what one app wrote: its package on Android, its name on
  iOS. The list offers the apps installed on the device.
- **This serious, or more** hides what is below a level: verbose, debug, info,
  warning, error, fatal.
- **Words** keeps the lines that have every word you type.
- **Pause** holds the page still while the log goes on being read; **Clear**
  empties the page; **Save** hands you the lines that are shown as a file.

The same in a terminal, until Ctrl-C:

```bash
uv run sentinel logs                                  # the one device that is running
uv run sentinel logs "Pixel 9" --app com.example.shop --level warning
uv run sentinel logs --grep "sign in" --save signin.log --seconds 30
```

**A run keeps the log of its app.** While an Android or iOS card runs, what
the device wrote about the card's app is kept with the run, and the run's page
links to it as **Device log of the app**. It holds the app's own lines and the
errors that name the app, such as a crash. Inside an iOS app, Apple's own
parts write thousands of lines a minute: of those only warnings and errors are
kept. The values of the card's secrets are written as dots. Switch it off under
**Settings › Evidence**, or:

```toml
[tool.sentinel.capture]
device_log = false
```

The log of a simulator is read with Xcode and that of an Android device with
`adb`. The log of a real iPhone is read with `idevicesyslog`
(`brew install libimobiledevice`), which no real iPhone was at hand to try.

## Network log

What a device asks of the internet, and what comes back: every request with
its address, headers and body, and the answer to it. Press **Network log** on
the Devices page.

A proxy on this computer stands between the device and the internet and reads
what passes. The proxy is [mitmproxy](https://mitmproxy.org), which Sentinel
runs as a program of its own. Install it once, either way:

```bash
uv add "shirdal-sentinel[network]"      # beside Sentinel
brew install mitmproxy                  # or for the whole computer
```

Two things are changed on a device, and the page takes both away again:

1. **Its proxy setting**, so its requests go through the proxy.
2. **One certificate it trusts**, so secure requests (HTTPS) can be read too.
   Without it the requests still show, as "unread", with the server they went
   to. The certificate is Sentinel's own, made once per person under
   `~/.sentinel/proxy`; its private key never leaves this computer.

| Device                                | Proxy setting                               | Certificate                                                    |
| ------------------------------------- | ------------------------------------------- | -------------------------------------------------------------- |
| Android emulator without Play Store   | **Read its network**                        | **Trust the certificate**: for every app, until it restarts    |
| Android emulator with Play Store      | **Read its network**                        | Installed by hand on its screen; the page opens the right place |
| Android phone, by cable or over Wi-Fi | **Read its network**                        | Installed by hand on its screen                                |
| iOS simulator                         | By hand: it uses the Mac's own proxy setting | **Trust the certificate**                                      |
| iPhone                                | By hand, in its Wi-Fi settings              | By hand, from `http://mitm.it`                                 |

Where a step is done by hand, the page lists what to tap. Four things to know:

- **A certificate installed by hand on Android** is read only by apps built to
  trust such certificates. Debug builds usually are, and Chrome is. An emulator
  without the Play Store has no such limit, as the certificate goes among the
  system's own.
- **Chrome reads only a certificate installed by hand**, on every device: it
  brings its own list of authorities and does not look at the system's. To read
  Chrome on an emulator without the Play Store, choose **Install it by hand**
  in the menu beside the certificate's button as well. Both can be there at
  once.
- **An app that pins its certificate** refuses the proxy's whatever the device
  trusts. Its requests stay "unread".
- **An iOS simulator has no network of its own.** It uses the Mac's, so reading
  it means setting the Mac's proxy, and then everything the Mac asks goes
  through the proxy too. Sentinel does not change the Mac's settings.

Stopping the proxy, or Sentinel, lets every device go that was pointed at it.
A device that still names a proxy that is gone has no internet: the page shows
it with **Take the proxy away**.

On the page:

- **Server**, **Method**, **Answer** and **Words** narrow the list. Words are
  looked for in the address and in what was sent and answered.
- Press a row for the whole exchange: headers and bodies, JSON laid out.
- **Pause**, **Clear**, and **Save**, which hands you a HAR file: browsers and
  API tools open it.
- **Other devices on this network** lets any device on the network use the
  proxy, which an iPhone needs. Off, only this computer and the devices it
  runs can.

The same in a terminal, until Ctrl-C. The device is let go at the end:

```bash
uv run sentinel network "Pixel 9"                       # read this device
uv run sentinel network "Pixel 9" --trust               # and make it trust the certificate first
uv run sentinel network "Pixel 9" --host api.example.com --failed --save failed.har
uv run sentinel network                                 # the proxy alone, for a device set by hand
uv run sentinel network "Pixel 9" --untrust             # take the trust away again
uv run sentinel network "Pixel 9" --trust --by-hand     # on the device's own screen: what Chrome needs
```

**A run can keep the network log of its device.** Switch it on under
**Settings › Evidence**, choose it for one run with **Keep** beside the Run
buttons (see [Logs of a run](evidence.md#logs-of-a-run)), or:

```toml
[tool.sentinel.capture]
network_log = true
```

While an Android card runs, the device is pointed at a proxy of the run's own
and away from it after, and the run's page links to the **Network log** as a
HAR file. The values of the card's secrets are written as dots. A device that
already uses a proxy is left as it is, and when the log cannot be kept the
run goes on and its closing lines say why. Secure requests are read when the
device trusts the certificate, which the Network log page sets up. Bodies are
kept up to 64,000 characters; pictures and other content that is not text are
noted, not kept.

The proxy listens at port 8899. Another port:

```toml
[tool.sentinel.proxy]
port = 8900
```

Tried here on Android 12 and Android 15 emulators without the Play Store
(proxy, certificate among the system's, HTTPS of an app read, both taken away;
on Android 15 also the certificate installed by hand, and Chrome read with
it), and on an iOS 26.5 simulator (certificate added and removed, checked with
a secure request through the proxy). Not tried: a real phone; a real iPhone.

## App data

What an app keeps on its device: its databases, its preferences and its other
files. Press the data button in the row of a running device on the Devices
page, choose the app, and its files are listed: databases first, then
preferences, then the rest.

- **A database** (SQLite, which Room and Core Data use too) shows its tables,
  each with its number of rows. Press a table to see what is in it, or write a
  query of your own in SQL and press **Run** (Ctrl+Enter). **Save rows** hands
  you the answer as CSV.
- **Preferences** show as names and values: SharedPreferences on Android, the
  app's defaults on iOS.
- **Any other file** shows as text when it is text. **Download** hands you a
  copy of any file.
- **Look again** copies the open file again and runs the same query;
  **Keep looking** does that every five seconds, so you see what the app
  writes while you use it.

Only a copy is read. A file is copied to this computer, with what a database
has written and not yet put into the file itself, and the copy is thrown away
when the page closes. Nothing on the device is changed from here: a query that
would change the database is refused. The first 500 rows of an answer are
fetched, and a query that takes longer than eight seconds is ended.

Which apps can be read depends on the device:

| Device                              | Which apps                                              |
| ----------------------------------- | ------------------------------------------------------- |
| Android emulator without Play Store | Every app: the device gives root                        |
| Any other Android device            | Apps built for debugging (debug builds), read as the app |
| iOS simulator                       | Every app: its folder is on this computer               |
| iPhone                              | None yet                                                |

The same in a terminal:

```bash
uv run sentinel appdata "Pixel 9"                                   # the apps on it
uv run sentinel appdata "Pixel 9" --app com.example.shop            # the app's files
uv run sentinel appdata --app com.example.shop --file shop.db       # a database's tables
uv run sentinel appdata --app com.example.shop --file shop.db \
    --query "SELECT title, added_at FROM basket ORDER BY added_at"  # add --csv for CSV
uv run sentinel appdata --app com.example.shop --file shop.db --save shop.db
```

The Record Shop demo apps keep something to look at: their records and the
basket in a database (`shop.db` on Android, `shop.sqlite` on iOS), and the
last search in their preferences. The Android one is a debug build.

Tried here on Android 12 and Android 15 emulators (the demo app read as the
app itself, Chrome's data read as root) and on an iOS 26.5 simulator. Not
tried: a real phone. What is not read: a database that is encrypted, such as
one kept with SQLCipher, and the storage of a web view on Android, which is
not SQLite.

## Inspector

The Inspector button in the row of a running device shows its screen as a
picture: press an element to get its locators, add it to a card as a step, or
record a flow. It has a page of its own: [Inspector](inspector.md).

## What the page needs

The page reads the tools the systems bring themselves: `adb` and `emulator` of
the Android SDK (found through `ANDROID_HOME`, or in its usual place), and
`xcrun simctl` of Xcode. Without one of them, that half of the page says what
to install, and the [platform health check](setup-mac.md#platform-health-check) on the
System page goes through everything a platform needs. Emulators are made in Android Studio (Device Manager), and
simulators installed in Xcode (Settings › Components).

An emulator that has just started can show Android's own box "System UI isn't
responding" over the app. A run presses **Wait** on it. A box that says the
tested app is not responding is left alone: that is a finding.
