// Builds a compact outline of the visible page for the AI compiler.
// Every emitted element is tagged with data-sentinel-ref so the engine can
// later prove that a locator resolves to exactly the element Claude picked.
// An iframe gets a line of its own and is reported in `frames`; the driver
// outlines its document separately and places those lines under it.
// Nesting is shown by one space per level.
(opts) => {
  const REF = 'data-sentinel-ref';
  const MAX_TEXT = 80;
  const SKIP = new Set([
    'SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE', 'META', 'LINK', 'HEAD', 'BR', 'HR',
    'SVG', 'OBJECT', 'EMBED', 'CANVAS',
  ]);
  const STRUCTURE = new Set([
    'NAV', 'MAIN', 'HEADER', 'FOOTER', 'FORM', 'DIALOG', 'ASIDE', 'UL', 'OL', 'LI',
    'TABLE', 'TR', 'TH', 'TD', 'H1', 'H2', 'H3', 'H4', 'H5', 'H6', 'IMG',
  ]);
  // role=presentation and role=none say "this element means nothing", so they
  // are not listed for their role alone.
  const INTERACTIVE =
    'a[href],button,input,select,textarea,summary,label,[onclick],[tabindex],' +
    '[role]:not([role=presentation]):not([role=none]),' +
    '[contenteditable=""],[contenteditable="true"]';
  // Roles named by what they contain. Other roles are containers: naming those
  // by their text would repeat their children's text on every level.
  const NAMED_BY_CONTENT = new Set([
    'button', 'link', 'menuitem', 'menuitemcheckbox', 'menuitemradio', 'tab', 'option',
    'checkbox', 'radio', 'switch', 'heading', 'cell', 'gridcell', 'columnheader',
    'rowheader', 'row', 'treeitem', 'listitem', 'tooltip', 'alert', 'status',
  ]);
  const ROW = '[role=row], tr';
  const GRID = '[role=grid], [role=treegrid], [role=table], table';
  const HEADER_CELL = '[role=columnheader], th';
  // A long table is shown in three parts: its first rows cell by cell, the next
  // rows as one line each, and the rest as a count.
  const ROWS_IN_FULL = 5;
  const ROWS_AS_LINES = 40;
  const MAX_ROW_TEXT = 160;
  const MAX_INDENT = 20;
  const TEST_ATTRS = ['data-testid', 'data-test-id', 'data-test', 'data-qa'];

  document.querySelectorAll('[' + REF + ']').forEach((el) => el.removeAttribute(REF));

  // Icon fonts use private-use characters; they say nothing in an outline.
  const clean = (text) =>
    (text || '').replace(/[\uE000-\uF8FF]/g, '').replace(/\s+/g, ' ').trim();
  // Ids that look generated (long, or with long numbers in them) are noise.
  const stableId = (id) =>
    !!id && id.length <= 40 && !/\d{4,}/.test(id) && !/[:.\s]/.test(id) &&
    !/^(id|el|ui|ember|react|mui|radix)[-_]?\d+$/i.test(id);
  const cut = (text) => (text.length > MAX_TEXT ? text.slice(0, MAX_TEXT - 1) + '…' : text);
  const quote = (text) => '"' + cut(clean(text)).replace(/"/g, "'") + '"';

  // Hidden together with everything inside it.
  function isRemoved(el, style) {
    if (style.display === 'none') return true;
    if (el.getAttribute('aria-hidden') === 'true') return true;
    return el.tagName === 'INPUT' && el.type === 'hidden';
  }

  // `visibility` is different: a child may switch itself back to visible, so a
  // hidden element is left out of the outline but its children are still walked.
  function isShown(style) {
    return style.visibility !== 'hidden' && style.visibility !== 'collapse';
  }

  function hasBox(el) {
    const rect = el.getBoundingClientRect();
    return rect.width > 0 && rect.height > 0;
  }

  function ownText(el) {
    let text = '';
    for (const node of el.childNodes) {
      if (node.nodeType === Node.TEXT_NODE) text += node.textContent;
    }
    return clean(text);
  }

  function testId(el) {
    for (const attr of TEST_ATTRS) {
      const value = el.getAttribute(attr);
      if (value) return value;
    }
    return '';
  }

  function hasBackgroundImage(style) {
    return /url\(/.test(style.backgroundImage || '');
  }

  function nameOf(el) {
    const aria = el.getAttribute('aria-label');
    if (aria) return aria;
    const labelledBy = el.getAttribute('aria-labelledby');
    if (labelledBy) {
      const text = labelledBy.split(/\s+/).map((id) => {
        const source = document.getElementById(id);
        return source ? source.innerText || source.textContent || '' : '';
      }).join(' ');
      if (clean(text)) return text;
    }
    if (el.labels && el.labels.length) return el.labels[0].innerText;
    if (el.tagName === 'IMG') return el.getAttribute('alt') || '';
    if (el.tagName === 'IFRAME') return el.getAttribute('title') || '';
    if (el.tagName === 'INPUT' && /^(button|submit|reset)$/.test(el.type)) return el.value;
    if (/^(INPUT|SELECT|TEXTAREA)$/.test(el.tagName)) return '';
    const role = (el.getAttribute('role') || '').split(' ')[0];
    if (/^(A|BUTTON|H[1-6]|LABEL|SUMMARY|TH|OPTION)$/.test(el.tagName) || NAMED_BY_CONTENT.has(role)) {
      return el.innerText || el.textContent || '';
    }
    return ownText(el);
  }

  function describe(el, style, ref) {
    const parts = [ref, el.tagName.toLowerCase()];
    const role = el.getAttribute('role');
    if (role) parts[1] += '[role=' + role + ']';
    const name = clean(nameOf(el));
    if (name) parts.push(quote(name));
    if (stableId(el.id)) parts.push('#' + el.id);
    const tid = testId(el);
    if (tid) parts.push('testid=' + tid);
    if (/^(INPUT|BUTTON)$/.test(el.tagName) && el.type) parts.push('type=' + el.type);
    const placeholder = el.getAttribute('placeholder');
    if (placeholder) parts.push('placeholder=' + quote(placeholder));
    if (/^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName)) {
      if (el.name) parts.push('name=' + el.name);
      if (el.value && el.type !== 'password' && !/^(checkbox|radio)$/.test(el.type)) {
        parts.push('value=' + quote(el.value));
      }
      if (el.checked) parts.push('checked');
    }
    if (el.disabled || el.getAttribute('aria-disabled') === 'true') parts.push('disabled');
    if (hasBackgroundImage(style)) parts.push('bg-image');
    return parts.join(' ');
  }

  function isInteresting(el, style) {
    if (STRUCTURE.has(el.tagName) || el.tagName === 'IFRAME') return true;
    if (el.matches(INTERACTIVE)) return true;
    if (testId(el)) return true;
    if (hasBackgroundImage(style)) return true;
    return ownText(el).length > 0;
  }

  // How a table row is shown: 'full', 'line', 'skip', or null when it is no row.
  const rowsSeen = new Map();
  const rowsSkipped = new Map();
  function rowMode(el) {
    if (!el.matches(ROW)) return null;
    const grid = el.closest(GRID);
    if (!grid || el.querySelector(HEADER_CELL)) return grid ? 'full' : null;
    const seen = (rowsSeen.get(grid) || 0) + 1;
    rowsSeen.set(grid, seen);
    if (seen <= ROWS_IN_FULL) return 'full';
    if (seen <= ROWS_IN_FULL + ROWS_AS_LINES) return 'line';
    rowsSkipped.set(grid, (rowsSkipped.get(grid) || 0) + 1);
    return 'skip';
  }

  const pad = (depth) => ' '.repeat(Math.min(depth, MAX_INDENT));
  const lines = [];
  const frames = [];
  const base = opts.depth || 0;
  const first = opts.start || 0;
  let chars = 0;
  let count = 0;
  let dropped = 0;

  function emit(el, line) {
    if (chars >= opts.maxChars) {
      dropped += 1;
      return null;
    }
    count += 1;
    const ref = 'e' + (first + count);
    el.setAttribute(REF, ref);
    const text = line(ref);
    lines.push(text);
    chars += text.length + 1;
    return ref;
  }

  function walk(node, depth) {
    for (const el of node.children) {
      if (SKIP.has(el.tagName.toUpperCase())) continue;
      const style = getComputedStyle(el);
      if (isRemoved(el, style)) continue;
      const shown = isShown(style) && (hasBox(el) || style.display === 'contents');
      const mode = rowMode(el);
      if (mode === 'skip') continue;
      if (mode === 'line') {
        if (shown) {
          const text = clean(el.innerText || el.textContent).slice(0, MAX_ROW_TEXT);
          emit(el, (ref) => pad(base + depth) + ref + ' row "' + text.replace(/"/g, "'") + '"');
        }
        continue;
      }
      let childDepth = depth;
      if (shown && isInteresting(el, style)) {
        const ref = emit(el, (given) => pad(base + depth) + describe(el, style, given));
        if (ref && el.tagName === 'IFRAME') {
          frames.push({ ref, line: lines.length - 1, depth: base + depth });
        }
        childDepth = depth + 1;
      }
      if (el.tagName === 'IFRAME') continue;
      walk(el, childDepth);
      if (el.shadowRoot) walk(el.shadowRoot, childDepth);
      const skipped = rowsSkipped.get(el);
      if (skipped) {
        const note = pad(base + childDepth) + '… ' + skipped + ' more rows not listed';
        lines.push(note);
        chars += note.length + 1;
        rowsSkipped.delete(el);
      }
    }
  }

  if (document.body) walk(document.body, 0);
  return {
    lines,
    frames,
    chars,
    count,
    dropped,
    url: location.href,
    title: document.title,
  };
}
