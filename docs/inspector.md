# Inspector

Part of the [Sentinel documentation](../README.md#documentation).

Which locator finds an element? The Inspector shows a page in a browser, or
the screen of a device, as a picture. Press an element on it and you get its
locators. Open it with **Inspector** on the Cards page, or with the Inspector
button in the row of a running device on the Devices page, and choose a
browser or a device at the top.

- **Pick an element.** Press an element on the picture. The page marks it and
  shows what it is: its kind, id, text, label, hint and state. Under that are
  the locators that find it and nothing else, in the order a card tries them:
  the first is the primary locator, the others are its fallbacks.
- **A press on a part of a control picks the control.** A button is often
  built of smaller pieces, such as a span that draws its words. The id, the
  name and the test id (`data-testid`) are on the button, so a press anywhere
  in a button, a link or a field picks that one, and a press on a label picks
  its field. **Pick only that part** then gives the piece itself. A piece
  with a test id of its own is picked as it is.
- **What holds it** picks the element the picked one sits in, such as the row
  of a text. **Every element** lists them all, for one that is hard to press.
- **Add to a card** makes a step of it: a click or a tap, typed text, a check
  that it is visible, or a check of what it reads. The step goes to the end of
  a card of that platform, or into a new card: for the app that is on the
  screen, or one that opens the page first.
- The copy button beside a locator copies it as `locator: {...}`, to paste
  into the options of a step under **Details**.
- **Save as an element** keeps the picked element under a name in the library
  of [saved elements](saved-elements.md), for this platform or as common, so
  steps can use it by that name.
- **Click the page** (on a device: **Tap the screen**) turns a press on the
  picture into a click or a tap. The arrows scroll or swipe, and the buttons
  beside them go back, press Enter, load the page again or press Home. A text
  typed below them goes into the field that has the cursor. After each of
  these the picture is read again. **Look again** reads it after something
  changed by itself.

**Time them**, above the locators of a picked element, tries each one now and
writes beside it how long finding took: the middle of five tries, and how many
elements it finds when that is not one.

- **In a browser** the page is asked for each locator, so each has a time of
  its own, and a slow one shows.
- **On a device** Sentinel reads the screen once and looks into what it read.
  The reading takes nearly all the time and is the same whichever locator is
  used: the page says how long it took, and the time beside each locator is
  the looking alone. So on a device no locator is the slow one, and the one
  to choose is the one that keeps finding the element when the app changes:
  an id before a text, a text before a path.

A step added here carries its locators as options, so it never uses Claude:

```yaml
- type: action
  text: tap the button Search
  options:
    verb: click
    locator: {strategy: test_id, value: search_button}
    fallbacks:
    - {strategy: role, value: button, name: Search}
    - {strategy: text, value: Search}
```

Each locator is tried on the page or the screen before it is listed, the way
the locators of a compiled step are: an id or a name that several elements
share is left out. An element with no id, text or label of its own is found
only by its place in the tree, which breaks when the layout changes.

**A browser.** Type an address and press **Open**. The browser is the one a
card runs in, as the settings say, and **Browser session** opens it with a
saved profile, already signed in. It has no window: the picture on the page is
the browser. **Show its window** opens it with a window of its own, to use the
page there as well; press **Look again** after. What is listed is what shows
in the window: scroll to reach the rest. What is inside an embedded page (an
iframe) is not listed: the frame is one element.

**A device.** The page needs Appium, as cards do, and holds the device while
it is open. Looking changes nothing on the device. A card that runs on that
device takes it over; **Look again** reaches the device anew.

**Screenshots and recordings.** **Take a screenshot** and **Start recording**,
at the top, capture the page or the screen the Inspector shows;
**Stop recording** ends the recording. Both are kept in the
[Captures](captures.md) library and named as the Captures page names them. A
real iPhone is captured only here: Appium records it, for half an hour at
most, with a program called `ffmpeg`. An Appium that Sentinel starts is lent
the FFmpeg that comes with Sentinel; one you start yourself needs FFmpeg on
its PATH (`brew install ffmpeg`). An Android device and an iOS simulator are
recorded as the Captures page records them.

Tried here in Chrome with the demo site, and on an Android 16 emulator and an
iOS 26.5 simulator with the Record Shop demo app: on each, a card built with
the Inspector alone passed with no AI. Not tried: a real phone; a real iPhone.
