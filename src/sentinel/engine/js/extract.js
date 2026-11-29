// Reads the rows of a table, an ARIA grid or a list into plain text cells.
// Columns are keyed by aria-colindex when the page gives one, otherwise by
// position, so header and data cells line up even when a grid draws them in
// separate containers. With opts.scroll the nearest scrolling box is moved
// down afterwards, which makes a virtualised grid draw its next rows.
(root, opts) => {
  if (opts.fields) return readFields(root);
  if (opts.records) return readRecords(root, opts.records);
  const HEAD = '[role=columnheader], th';
  const CELL = '[role=gridcell], [role=cell], td';
  const ROW = '[role=row], tr';
  const ITEM = 'li, [role=listitem], [role=option]';
  // Icon fonts use private-use characters; they are not data.
  const clean = (text) => (text || '').replace(/[-]/g, '').replace(/\s+/g, ' ').trim();
  const own = (cell, row) => cell.closest(ROW) === row;
  const column = (cell, position) => cell.getAttribute('aria-colindex') || 'p' + (position + 1);

  const headers = {};
  let best = 0;
  for (const row of root.querySelectorAll(ROW)) {
    const cells = Array.from(row.querySelectorAll(HEAD)).filter((cell) => own(cell, row));
    if (cells.length < best || cells.length === 0) continue;
    best = cells.length;
    cells.forEach((cell, position) => {
      const text = clean(cell.innerText) || clean(cell.getAttribute('aria-label')) || clean(cell.title);
      headers[column(cell, position)] = text;
    });
  }

  const rows = [];
  let firstRow = null;
  let position = 0;
  for (const row of root.querySelectorAll(ROW)) {
    const cells = Array.from(row.querySelectorAll(CELL)).filter((cell) => own(cell, row));
    if (!cells.length) continue;
    firstRow = firstRow || row;
    position += 1;
    const values = {};
    cells.forEach((cell, index) => { values[column(cell, index)] = clean(cell.innerText); });
    rows.push({
      key: row.getAttribute('row-id') || row.getAttribute('aria-rowindex') || row.getAttribute('data-id') || '',
      position,
      cells: values,
    });
  }
  if (!rows.length) {
    for (const item of root.querySelectorAll(ITEM)) {
      if (item.querySelector(ITEM)) continue;  // only the innermost items
      firstRow = firstRow || item;
      position += 1;
      rows.push({ key: '', position, cells: { p1: clean(item.innerText) } });
    }
  }

  const moved = move(firstRow || root);
  const reported = Number(root.getAttribute('aria-rowcount'));
  return { headers, rows, moved, reported: Number.isFinite(reported) && reported > 0 ? reported : null };

  // Scrolls the box that holds the content: the nearest scrolling box around
  // the anchor, else the tallest one inside the root, else the page. Returns
  // whether anything moved. Apps that draw rows or form sections only when
  // they come into view show more after this.
  function move(anchor) {
    if (!opts.scroll && !opts.reset) return false;
    const scrolls = (el) =>
      el.scrollHeight > el.clientHeight + 4 && /(auto|scroll)/.test(getComputedStyle(el).overflowY);
    let box = anchor;
    while (box && box !== document.documentElement && !scrolls(box)) box = box.parentElement;
    if (!box || box === document.documentElement) {
      box = null;
      for (const el of root.querySelectorAll('*')) {
        if (el.scrollHeight <= el.clientHeight + 40) continue;
        if (scrolls(el) && (!box || el.clientHeight > box.clientHeight)) box = el;
      }
    }
    const target = box || document.scrollingElement;
    if (!target) return false;
    const before = target.scrollTop;
    const top = opts.reset ? 0 : before + Math.max(target.clientHeight * 0.8, 40);
    // At once: a page that scrolls smoothly has not moved yet when this
    // returns, and would look as if it were at its end.
    if (target.scrollTo) target.scrollTo({ top, behavior: 'instant' });
    else target.scrollTop = top;
    return target.scrollTop !== before;
  }

  // Repeated blocks such as search results: one row per block, and for every
  // column the first place inside the block that holds something.
  function readRecords(list, how) {
    const tidy = (text) => (text || '').replace(/[\uE000-\uF8FF]/g, '').replace(/\s+/g, ' ').trim();
    const number = (text) => ((/-?\d[\d,]*(\.\d+)?/.exec(text) || [''])[0]).replace(/,/g, '');
    const names = Object.keys(how.cells);
    const headers = {};
    names.forEach((name) => { headers[name] = name; });
    function valueOf(item, place) {
      if (place.text !== null) return place.text;
      const found = place.css ? item.querySelector(place.css) : item;
      if (!found) return '';
      if (!place.attr) return tidy(found.innerText || found.textContent);
      // A link or image address is wanted in full, not as written in the page.
      const whole = (place.attr === 'href' || place.attr === 'src') && typeof found[place.attr] === 'string';
      return tidy(whole ? found[place.attr] : found.getAttribute(place.attr));
    }
    const rows = [];
    let items;
    try {
      items = Array.from(list.querySelectorAll(how.row));
      for (const item of items) {
        const cells = {};
        for (const name of names) {
          const rule = how.cells[name];
          let value = '';
          for (const place of rule.places) {
            value = valueOf(item, place);
            if (rule.number) value = number(value);
            if (value) break;
          }
          cells[name] = value;
        }
        rows.push({ key: how.key ? cells[how.key] || '' : '', position: rows.length + 1, cells });
      }
    } catch (error) {
      return { headers, rows: [], moved: false, reported: null, problem: String(error.message || error) };
    }
    return { headers, rows, moved: move(items[items.length - 1] || list), reported: null };
  }

  // The labelled fields of a form, one row per field: its label and what it
  // holds right now. Works from the labels, so read-only values and lookups
  // that are not inputs are found too.
  function readFields(form) {
    const tidy = (text) => (text || '').replace(/[\uE000-\uF8FF]/g, '').replace(/\s+/g, ' ').trim();
    const EMPTY = new Set(['---', '--', '', 'Select to enter data']);
    const CONTROL =
      'input:not([type=hidden]):not([type=file]):not([type=button]):not([type=submit]),' +
      'select, textarea, [role=combobox], [role=switch], [role=checkbox], [role=spinbutton]';
    const yesNo = (on) => (on ? 'Yes' : 'No');

    function valueOf(control) {
      const role = control.getAttribute('role');
      if (control.type === 'checkbox' || control.type === 'radio') return yesNo(control.checked);
      if (role === 'switch' || role === 'checkbox') return yesNo(control.getAttribute('aria-checked') === 'true');
      if (control.tagName === 'SELECT') {
        return Array.from(control.selectedOptions).map((option) => tidy(option.textContent)).join(', ');
      }
      if (control.tagName === 'INPUT' || control.tagName === 'TEXTAREA') return tidy(control.value);
      return tidy(control.innerText || control.getAttribute('title') || control.value);
    }

    // Model-driven Power Apps forms: every field has a label whose id ends in
    // "-<name>-field-label" and a control block marked with "<name>.fieldControl".
    function powerAppsValue(label) {
      const name = (/-([A-Za-z0-9_]+)-field-label$/.exec(label.id) || [])[1];
      if (!name) return null;
      const blocks = form.querySelectorAll('[data-lp-id*="|' + name + '.fieldControl|"]');
      if (!blocks.length) return null;
      const block = blocks[0];
      const chosen = Array.from(block.querySelectorAll('[data-id*="selected_tag_text"]'));
      if (chosen.length) return chosen.map((tag) => tidy(tag.innerText || tag.textContent)).join(', ');
      const control = block.querySelector(CONTROL);
      if (control) return valueOf(control);
      return tidy(block.innerText);
    }

    const rows = [];
    const add = (label, value) => {
      const name = tidy(label).replace(/\s*\*$/, '');
      if (!name) return;
      rows.push({ key: '', position: rows.length + 1, cells: { p1: name, p2: EMPTY.has(value) ? '' : value } });
    };
    const fieldLabels = Array.from(form.querySelectorAll('label[id$="-field-label"]'));
    if (fieldLabels.length) {
      for (const label of fieldLabels) {
        const value = powerAppsValue(label);
        if (value !== null) add(label.innerText || label.textContent, value);
      }
    } else {
      const seen = new Set();
      for (const control of form.querySelectorAll(CONTROL)) {
        const style = getComputedStyle(control);
        if (style.display === 'none' || seen.has(control)) continue;
        seen.add(control);
        const labelledBy = (control.getAttribute('aria-labelledby') || '').split(/\s+/)
          .map((id) => (document.getElementById(id) || {}).innerText || '').join(' ');
        const label =
          control.getAttribute('aria-label') || labelledBy ||
          (control.labels && control.labels.length ? control.labels[0].innerText : '') ||
          control.getAttribute('placeholder') || control.getAttribute('name') || '';
        add(label, valueOf(control));
      }
    }
    const anchor = fieldLabels[0] || form.querySelector(CONTROL) || form;
    return { headers: { p1: 'Field', p2: 'Value' }, rows, moved: move(anchor), reported: null };
  }
}
