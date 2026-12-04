// Says what one element the Inspector listed is, and gives it a ref the
// engine finds it by. Returns null when the element is no longer in the page.
([number, ref]) => {
  const el = (window.__sentinelPicks || [])[number];
  if (!el || !el.isConnected) return null;
  for (const old of document.querySelectorAll('[data-sentinel-ref="' + ref + '"]')) {
    old.removeAttribute('data-sentinel-ref');
  }
  const attributes = {};
  for (const attr of el.attributes) attributes[attr.name] = attr.value;
  el.setAttribute('data-sentinel-ref', ref);
  const flags = [];
  if ('disabled' in el) flags.push(el.disabled ? 'disabled' : 'enabled');
  if (el.checked === true) flags.push('checked');
  if (el.selected === true) flags.push('selected');
  if (document.activeElement === el) flags.push('focused');
  if (el.readOnly === true) flags.push('read only');
  if (el.required === true) flags.push('required');
  if (el.tagName === 'INPUT' && el.type === 'password') flags.push('password');
  const value = 'value' in el && typeof el.value === 'string' ? el.value : '';
  return { attributes: attributes, flags: flags, value: value };
}
