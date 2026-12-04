# Recording a flow

Part of the [Sentinel documentation](../README.md#documentation).

Instead of writing steps you can do the flow yourself and let Sentinel write
them. On the Cards page press **Record a flow**, or from the command line:

```bash
uv run sentinel record "Order a record" --url http://127.0.0.1:8765
uv run sentinel record "Check an order" --url example.com --profile work
```

A browser window opens with Playwright's recorder switched on. Every click,
typed text, chosen option and ticked box becomes a step. The small toolbar at
the top of the page adds checks: that an element is visible, what text it
shows, or what value it has. Close the browser window and the new card opens.

- **No AI is used.** Every step carries the locator the recorder found, as
  hand-written options, so the card replays at once with **Run**.
- The browser is the one a card would run in: the browser and device from the
  settings, and the saved profile you chose, already signed in.
- Enter pressed in a field you just filled becomes part of that step
  (`submit: true`), and the click that only put the cursor in a field is dropped.
- A password typed into a field named "password" is not saved. The step gets
  `{{password}}`, and the card a secret of that name, read from a variable
  named after the card: see [Secrets and variables](secrets-and-variables.md#secrets-and-variables). Other typed text is saved
  as you typed it.
- Only the first tab is recorded. Actions in another tab or window, file
  uploads and snapshot checks are left out, and the card's description says so.
- An element found inside another one, such as "the button in the row Beta",
  keeps the selector the recorder used, written as a `css` locator with `>>`
  between its parts.

Recording uses Playwright's own recorder, started through an internal call
that Playwright's Python package does not document. If a Playwright update
changes it, `sentinel record` says so and `tests/test_record_browser.py` fails.


## Recording a flow in an app

A flow in an Android or iOS app is recorded on the [Inspector](inspector.md).
Open the app on the device, open the Inspector for that device (**Record a
flow** on the Cards page takes you there from an Android or iOS section), and
press **Record a flow**. The app is opened afresh, as a run opens it. From
then on what you do to the device from the page is written down:

| You do | The step |
|---|---|
| Tap an element on the picture | `tap the button Search`, with the element's locators |
| Type a text | `type "blue" into the textbox Search records`; the tap that put the cursor in the field is dropped |
| Press Enter after typing | The typing step gets `submit: true` |
| Swipe, or press Back or Home | `swipe up`, `press back` |
| Pick an element and press **Add to the recording** | A check: that it is visible, or what it reads |

The steps show beside the picture as they come, each with a button that takes
it out again. **Stop and save** asks for a name and saves them as a new card
of that platform, for the app that was on the screen. **Throw away** ends the
recording and keeps nothing.

- **No AI is used.** Every step carries its locators, the first and its
  fallbacks, so the card replays at once with **Run**.
- A text typed into a password field is not saved. The step gets
  `{{password}}` and the card a secret of that name, as in a browser.
- Only what is done from the page is written down. What you do on the
  emulator's own window, or on the phone itself, is not seen: press **Look
  again** after it, and the recording goes on from there.
- A tap where the device describes no element is not kept, and the card's
  description says so. A long press and a double tap are not recorded: add
  such a step by hand.

- An iPhone does not say which field has the cursor: on iOS a typed text is
  written down when its field was tapped first.

Tried here with the Record Shop demo app: on an Android 16 emulator a flow of
five steps recorded from the page, and on an iOS 26.5 simulator the same flow
done through the Inspector by a script. Both were saved and run with no AI.
