// Collects everything the locator builder needs to know about one tagged element.
(ref) => {
  const el = document.querySelector('[data-sentinel-ref="' + ref + '"]');
  if (!el) return null;
  const clean = (text) => (text || '').replace(/\s+/g, ' ').trim();
  const TEST_ATTRS = ['data-testid', 'data-test-id', 'data-test', 'data-qa'];

  function stableId(id) {
    // Not ids a framework numbers as it draws the page, such as "id-260".
    if (/^(id|el|ui|ember|react|mui|radix)[-_]?\d+$/i.test(id || '')) return false;
    return !!id && id.length <= 40 && !/\d{4,}/.test(id) && !/[:.\s]/.test(id);
  }

  function cssPath(node) {
    const parts = [];
    let current = node;
    while (current && current.nodeType === Node.ELEMENT_NODE && current !== document.body) {
      if (stableId(current.id)) {
        parts.unshift('#' + CSS.escape(current.id));
        return parts.join(' > ');
      }
      const tag = current.tagName.toLowerCase();
      const parent = current.parentElement;
      if (!parent) return '';
      const same = Array.from(parent.children).filter((c) => c.tagName === current.tagName);
      parts.unshift(same.length > 1 ? tag + ':nth-of-type(' + (same.indexOf(current) + 1) + ')' : tag);
      current = parent;
    }
    return current === document.body ? 'body > ' + parts.join(' > ') : '';
  }

  function xpath(node) {
    const parts = [];
    let current = node;
    while (current && current.nodeType === Node.ELEMENT_NODE) {
      const tag = current.tagName.toLowerCase();
      const parent = current.parentElement;
      if (!parent) {
        parts.unshift(tag);
        break;
      }
      const same = Array.from(parent.children).filter((c) => c.tagName === current.tagName);
      parts.unshift(same.length > 1 ? tag + '[' + (same.indexOf(current) + 1) + ']' : tag);
      current = parent;
    }
    return current && !current.parentElement ? '/' + parts.join('/') : '';
  }

  let testAttr = '';
  let testId = '';
  for (const attr of TEST_ATTRS) {
    if (el.getAttribute(attr)) {
      testAttr = attr;
      testId = el.getAttribute(attr);
      break;
    }
  }
  let ownText = '';
  for (const node of el.childNodes) {
    if (node.nodeType === Node.TEXT_NODE) ownText += node.textContent;
  }
  // Class names that look hand-written: no generated hashes, no passing states.
  const STATE = /^(active|selected|hover|focus|focused|open|closed|disabled|hidden|show|visible|is-.*|has-.*)$/;
  const classes = Array.from(el.classList)
    .filter((name) => /^[a-zA-Z][\w-]{1,29}$/.test(name) && !/\d{3,}/.test(name) && !STATE.test(name))
    .slice(0, 3);
  const link = el.getAttribute('href') || '';
  const heading = /^H([1-6])$/.exec(el.tagName);
  return {
    tag: el.tagName.toLowerCase(),
    type: (el.getAttribute('type') || '').toLowerCase(),
    role: el.getAttribute('role') || '',
    id: stableId(el.id) ? el.id : '',
    testId,
    testAttr,
    ariaLabel: clean(el.getAttribute('aria-label')),
    labelText: el.labels && el.labels.length ? clean(el.labels[0].innerText) : '',
    placeholder: clean(el.getAttribute('placeholder')),
    alt: clean(el.getAttribute('alt')),
    title: clean(el.getAttribute('title')),
    text: clean(el.innerText || el.textContent).slice(0, 120),
    ownText: clean(ownText).slice(0, 120),
    nameAttr: el.getAttribute('name') || '',
    href: el.hasAttribute('href'),
    link: link.length <= 120 && !/^(javascript:|#$)/.test(link) ? link : '',
    classes,
    hasList: el.hasAttribute('list'),
    multiple: el.hasAttribute('multiple'),
    level: heading ? Number(heading[1]) : Number(el.getAttribute('aria-level')) || null,
    cssPath: cssPath(el),
    xpath: el.getRootNode() === document ? xpath(el) : '',
  };
}
