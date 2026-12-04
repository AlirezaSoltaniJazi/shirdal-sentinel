// Lists every element of the page that shows in the window, for the Inspector.
// The elements are kept in the page, so one can be picked by its number.
(maxItems) => {
  const SKIPPED = new Set(['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE', 'HEAD', 'META', 'LINK']);
  const TEST_ATTRS = ['data-testid', 'data-test-id', 'data-test', 'data-qa'];
  // What a person means when they press a part of it: the button, and not
  // the span that draws its words.
  const CONTROLS = [
    'button', 'a[href]', 'input', 'select', 'textarea', 'summary', 'option',
    ...[
      'button', 'link', 'checkbox', 'radio', 'switch', 'tab', 'option', 'combobox',
      'menuitem', 'menuitemcheckbox', 'menuitemradio', 'textbox', 'searchbox',
      'slider', 'spinbutton',
    ].map((role) => '[role="' + role + '"]'),
  ].join(', ');
  const MAX_NAME = 40;
  const wide = window.innerWidth;
  const high = window.innerHeight;
  const clean = (text) => (text || '').replace(/\s+/g, ' ').trim();
  const cut = (text) => (text.length > MAX_NAME ? text.slice(0, MAX_NAME - 1) + '…' : text);

  function ownText(el) {
    let text = '';
    for (const node of el.childNodes) {
      if (node.nodeType === Node.TEXT_NODE) text += node.textContent;
    }
    return clean(text);
  }

  function nameOf(el) {
    const labelled = el.labels && el.labels.length ? el.labels[0].textContent : '';
    const said =
      el.getAttribute('aria-label') ||
      labelled ||
      ownText(el) ||
      el.getAttribute('placeholder') ||
      el.getAttribute('alt') ||
      el.getAttribute('title') ||
      (['BUTTON', 'A', 'LABEL', 'SUMMARY', 'OPTION'].includes(el.tagName) ? el.textContent : '') ||
      (el.tagName === 'INPUT' && ['button', 'submit', 'reset'].includes(el.type) ? el.value : '');
    return cut(clean(said)) || (el.id ? '#' + el.id : '');
  }

  const picks = [];
  const items = [];
  let dropped = 0;

  function walk(el, parent) {
    if (SKIPPED.has(el.tagName)) return;
    const style = window.getComputedStyle(el);
    if (style.display === 'none') return;
    if (el.tagName === 'INPUT' && el.type === 'hidden') return;
    let own = parent;
    const rect = el.getBoundingClientRect();
    const shown = style.visibility !== 'hidden' && style.visibility !== 'collapse';
    const inWindow =
      rect.width > 0 && rect.height > 0 &&
      rect.right > 0 && rect.bottom > 0 && rect.left < wide && rect.top < high;
    if (shown && inWindow) {
      if (items.length >= maxItems) {
        dropped += 1;
      } else {
        own = items.length;
        picks.push(el);
        items.push({
          number: own,
          parent: parent,
          tag: el.tagName.toLowerCase(),
          name: nameOf(el),
          // The part of it that is in the window.
          left: Math.max(rect.left, 0),
          top: Math.max(rect.top, 0),
          right: Math.min(rect.right, wide),
          bottom: Math.min(rect.bottom, high),
        });
      }
    }
    for (const child of el.children) walk(child, own);
  }

  // The control an element is a part of: the button or link it sits in, or
  // the field its label belongs to. An element with a test id of its own
  // stands for itself.
  function controlOf(el, numbers) {
    if (TEST_ATTRS.some((name) => el.hasAttribute(name))) return -1;
    let found = el.closest(CONTROLS);
    if (!found) {
      const label = el.closest('label');
      found = label ? label.control : null;
    }
    const number = found && found !== el ? numbers.get(found) : undefined;
    return number === undefined ? -1 : number;
  }

  if (document.body) walk(document.body, -1);
  const numbers = new Map(picks.map((el, number) => [el, number]));
  for (const item of items) item.control = controlOf(picks[item.number], numbers);
  window.__sentinelPicks = picks;
  return { width: wide, height: high, items: items, dropped: dropped };
}
