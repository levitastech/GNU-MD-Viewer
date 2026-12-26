export type Command =
  | 'open'
  | 'open-new-window'
  | 'next-tab'
  | 'previous-tab'
  | 'close'
  | 'search'
  | 'reload'
  | 'toc'
  | 'theme'
  | 'zoom-in'
  | 'zoom-out'
  | 'zoom-reset'
  | 'help';
export function keyboardCommand(
  event: KeyboardEvent,
  mac: boolean,
): Command | null {
  if (event.defaultPrevented || event.isComposing || event.altKey) return null;
  const modifier = mac
    ? event.metaKey && !event.ctrlKey
    : event.ctrlKey && !event.metaKey;
  const key = event.key.toLowerCase();
  if (key === 'tab' && event.ctrlKey && !event.metaKey)
    return event.shiftKey ? 'previous-tab' : 'next-tab';
  if (key === 'f1' && !event.ctrlKey && !event.metaKey) return 'help';
  if (!modifier) return null;
  // Find is deliberately available while typing, to return focus to its field.
  if (key === 'f') return 'search';
  const target = event.target;
  if (
    target instanceof Element &&
    target.closest(
      'input,textarea,select,[contenteditable="true"],[role="textbox"]',
    )
  )
    return null;
  if (event.shiftKey && key === 't') return 'theme';
  if (event.shiftKey) return key === '+' ? 'zoom-in' : null;
  return (
    (
      {
        o: 'open',
        n: 'open-new-window',
        w: 'close',
        r: 'reload',
        t: 'toc',
        '+': 'zoom-in',
        '=': 'zoom-in',
        '-': 'zoom-out',
        '0': 'zoom-reset',
      } as Record<string, Command>
    )[key] ?? null
  );
}
