# Settings, cost and limits

Part of the [Sentinel documentation](../README.md#documentation).

## Settings

All settings live under `[tool.sentinel]` in `pyproject.toml`, so the web app,
pytest and CI share them. The Settings page edits the common ones (browser and
its program, device and window size, the implicit wait, internet connection,
user agent, screenshots, video, Claude model, effort, budget cap, outline size,
the environments on offer) and writes them back to that file, leaving the rest of it alone. A card can
take over the browser, device, connection, wait and user agent for itself.

## Appearance

The top of the Settings page chooses how the web app looks. This is kept for
the browser you are in, not in `pyproject.toml`, and is used at once.

| Theme | Its colours |
|---|---|
| **Shirdal** | Gold on black, the colours of the logo. The main theme |
| **Indigo** | The look Sentinel had before its logo |
| **Ocean** | A calm blue-green |
| **Plum** | A deep purple |
| **Slate** | Grey, with no colour of its own |

Every theme has a light and a dark side; the switch in the top bar turns
between them. The words of every theme keep a contrast of 4.5 to 1 or more
against what they stand on, the AA level of WCAG, light and dark. That is why
the gold of the logo fills buttons, with dark words on it, and a darker gold
is used for words on a light page.

## Cost

Measured on the demo card with the Claude CLI's default model at the time
(Opus 5.5): about 2,300–3,000 input and 170–300 output tokens per compiled
step, roughly $0.015–0.02. Replays cost nothing. To spend less, set a smaller
model:

```toml
[tool.sentinel.claude]
model = "haiku"
```

## Limits

- Sites with bot protection may block automated browsers. DuckDuckGo refuses
  a headless browser (error 418) but works in a visible one, so keep the
  bundled DuckDuckGo card headed. Google serves a CAPTCHA either way.
- The page outline sent to Claude grows with the page. A heavy page such as a
  search results page can reach the `snapshot_max_chars` cap (about 12,000
  input tokens per compiled step). To keep it small, wrappers that carry no
  meaning are left out and a long table shows its first 5 rows cell by cell,
  the next 40 as one line each, and the rest as a count. A step that must act
  on a row further down needs the table filtered or searched first.
- The page outline covers the main document, open shadow DOM and visible
  iframes (up to 8 frames, 3 levels deep). A locator inside a frame carries a
  `frame:` list of iframe selectors. Accessibility scans still cover the main
  document only.
- Safari is tested through WebKit, its engine. The Safari app itself, and
  Internet Explorer, cannot be driven.
- A browser's version cannot be picked from a list: see "Browser version".
