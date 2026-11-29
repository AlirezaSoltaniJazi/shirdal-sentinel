// Short texts of the other cells in the table, grid or list row around an
// element. The element's own cell is left out: it says what the element is,
// not which row it sits in.
(ref) => {
  const element = document.querySelector(`[data-sentinel-ref="${ref}"]`);
  if (!element) return [];
  const row = element.closest('[role="row"], tr, [role="listitem"], li, [role="option"]');
  if (!row || row === element) return [];
  const cells = row.querySelectorAll(
    '[role="gridcell"], [role="cell"], [role="rowheader"], td, th'
  );
  const pieces = cells.length ? [...cells] : [...row.children];
  const texts = new Set();
  for (const piece of pieces) {
    if (piece.contains(element)) continue;
    const text = (piece.innerText || '').replace(/\s+/g, ' ').trim();
    if (text.length >= 2 && text.length <= 60 && !text.includes('"')) texts.add(text);
  }
  return [...texts];
};
