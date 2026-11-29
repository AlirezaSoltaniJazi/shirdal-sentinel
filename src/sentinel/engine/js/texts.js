// The texts a person can read on the page, for the localization checks: every
// visible piece of text, and the placeholders, tooltips, image descriptions and
// button labels that are written in attributes. Each comes with a short
// selector, whether it sits in a table cell (data, not wording) and whether a
// label, button or heading is cut off.
() => {
  const MAX_TEXTS = 1500, MAX_LENGTH = 300;
  const SKIP = 'script, style, noscript, template, code, pre, textarea, [translate="no"], .notranslate';
  const CHROME = 'button, a, label, legend, summary, th, h1, h2, h3, h4, h5, h6, ' +
    '[role="button"], [role="tab"], [role="menuitem"], [role="link"], [role="columnheader"]';
  const DATA = 'td, [role="gridcell"], [role="cell"]';
  const ATTRIBUTES = [['placeholder', 'placeholder'], ['title', 'title'], ['alt', 'alt'], ['aria-label', 'label']];
  const out = [];
  const seen = new Set();

  const visible = (el) => {
    if (typeof el.checkVisibility === 'function') {
      return el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true });
    }
    return el.getClientRects().length > 0;
  };
  const where = (el) => {
    if (el.id) return '#' + el.id;
    for (const name of ['data-testid', 'data-test-id', 'data-test', 'data-qa']) {
      const value = el.getAttribute(name);
      if (value) return `[${name}="${value}"]`;
    }
    const classes = [...el.classList].filter((name) => /^[a-zA-Z][\w-]*$/.test(name)).slice(0, 2);
    return el.tagName.toLowerCase() + classes.map((name) => '.' + name).join('');
  };
  // An icon drawn by an icon font is written as its name ("expand_more"),
  // which is a picture to the reader, not a text.
  const ICON_FONT = /material (icons|symbols)|font ?awesome|icomoon|ionicons|glyphicons|bootstrap-icons/i;
  const isIcon = (el) => ICON_FONT.test(getComputedStyle(el).fontFamily);
  const clipped = (el) => {
    const holder = el.closest(CHROME);
    if (!holder) return false;
    // A label kept for screen readers only is squeezed into one pixel on
    // purpose: nobody sees it cut off.
    if (holder.clientWidth <= 2 || holder.clientHeight <= 2) return false;
    const style = getComputedStyle(holder);
    const hides = style.textOverflow === 'ellipsis' || ['hidden', 'clip'].includes(style.overflowX);
    return hides && holder.scrollWidth > holder.clientWidth + 1;
  };
  const add = (raw, el, kind) => {
    const text = (raw || '').replace(/\s+/g, ' ').trim();
    if (!text || out.length >= MAX_TEXTS) return;
    const key = kind + '\n' + text;
    if (seen.has(key)) return;
    seen.add(key);
    out.push({
      text: text.slice(0, MAX_LENGTH),
      kind,
      where: where(el),
      data: !!el.closest(DATA),
      clipped: kind === 'text' && clipped(el),
    });
  };

  const walker = document.createTreeWalker(document.body || document.documentElement, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const parent = node.parentElement;
    if (!parent || !node.nodeValue.trim() || parent.closest(SKIP) || !visible(parent)) continue;
    if (isIcon(parent)) continue;
    add(node.nodeValue, parent, 'text');
  }
  for (const [attribute, kind] of ATTRIBUTES) {
    for (const el of document.querySelectorAll(`[${attribute}]`)) {
      if (el.closest(SKIP) || !visible(el)) continue;
      add(el.getAttribute(attribute), el, kind);
    }
  }
  for (const el of document.querySelectorAll('input[type="button"], input[type="submit"], input[type="reset"]')) {
    if (visible(el)) add(el.value, el, 'value');
  }
  return { lang: document.documentElement.getAttribute('lang') || '', texts: out };
};
