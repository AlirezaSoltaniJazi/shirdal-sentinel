// How a language writes numbers, dates and times, taken from the browser's own
// locale data (CLDR) so that nothing is written from memory.
(locale) => {
  try { Intl.getCanonicalLocales(locale); } catch (error) { return { known: false }; }
  const sample = new Date(2026, 2, 7, 14, 5);
  const number = new Intl.NumberFormat(locale, { numberingSystem: 'latn' });
  const parts = number.formatToParts(1234567.891);
  const pick = (type) => (parts.find((part) => part.type === type) || {}).value || '';
  const dateOptions = { day: '2-digit', month: '2-digit', year: 'numeric', numberingSystem: 'latn' };
  const date = new Intl.DateTimeFormat(locale, dateOptions);
  const dateParts = date.formatToParts(sample);
  const time = new Intl.DateTimeFormat(locale, { hour: 'numeric', minute: '2-digit', numberingSystem: 'latn' });
  const timeParts = time.formatToParts(sample);
  const between = (list, first, second) => {
    const from = list.findIndex((part) => part.type === first);
    const to = list.findIndex((part) => part.type === second);
    const literal = list.slice(Math.min(from, to) + 1, Math.max(from, to)).find((part) => part.type === 'literal');
    return literal ? literal.value : '';
  };
  return {
    known: Intl.NumberFormat.supportedLocalesOf([locale]).length > 0,
    decimal: pick('decimal'),
    group: pick('group'),
    numberExample: number.format(1234567.891),
    dateOrder: dateParts.filter((part) => ['day', 'month', 'year'].includes(part.type)).map((part) => part.type),
    dateSeparator: (dateParts.find((part) => part.type === 'literal') || {}).value || '',
    dateExample: date.format(sample),
    timeSeparator: between(timeParts, 'hour', 'minute'),
    hour12: !!time.resolvedOptions().hour12,
  };
};
