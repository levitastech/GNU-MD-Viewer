// @vitest-environment jsdom
import { describe, expect, it } from 'vitest';
import { keyboardCommand } from './commands';
describe('commandes clavier L20', () => {
  it('permet de parcourir les onglets dans les deux sens depuis la recherche', () => {
    const input = document.createElement('input');
    const commands: (string | null)[] = [];
    input.addEventListener('keydown', (event) =>
      commands.push(keyboardCommand(event, true)),
    );
    input.dispatchEvent(
      new KeyboardEvent('keydown', { key: 'Tab', ctrlKey: true }),
    );
    input.dispatchEvent(
      new KeyboardEvent('keydown', {
        key: 'Tab',
        ctrlKey: true,
        shiftKey: true,
      }),
    );
    input.dispatchEvent(new KeyboardEvent('keydown', { key: 'Tab' }));
    expect(commands).toEqual(['next-tab', 'previous-tab', null]);
  });
  it('adapte Ctrl/Cmd et protège saisie, IME, modificateurs et événements traités', () => {
    expect(
      keyboardCommand(
        new KeyboardEvent('keydown', { key: 'o', ctrlKey: true }),
        false,
      ),
    ).toBe('open');
    expect(
      keyboardCommand(
        new KeyboardEvent('keydown', { key: 'n', ctrlKey: true }),
        false,
      ),
    ).toBe('open-new-window');
    expect(
      keyboardCommand(
        new KeyboardEvent('keydown', { key: 'o', metaKey: true }),
        true,
      ),
    ).toBe('open');
    expect(
      keyboardCommand(
        new KeyboardEvent('keydown', { key: 'o', ctrlKey: true }),
        true,
      ),
    ).toBeNull();
    const input = document.createElement('input');
    const keys: (string | null)[] = [];
    input.addEventListener('keydown', (e) =>
      keys.push(keyboardCommand(e, false)),
    );
    input.dispatchEvent(
      new KeyboardEvent('keydown', { key: 'o', ctrlKey: true }),
    );
    input.dispatchEvent(
      new KeyboardEvent('keydown', { key: 'f', ctrlKey: true }),
    );
    input.dispatchEvent(
      new KeyboardEvent('keydown', {
        key: 'r',
        ctrlKey: true,
        isComposing: true,
      }),
    );
    expect(keys).toEqual([null, 'search', null]);
    expect(
      keyboardCommand(
        new KeyboardEvent('keydown', {
          key: 't',
          ctrlKey: true,
          shiftKey: true,
        }),
        false,
      ),
    ).toBe('theme');
    expect(
      keyboardCommand(
        new KeyboardEvent('keydown', {
          key: '+',
          ctrlKey: true,
          shiftKey: true,
        }),
        false,
      ),
    ).toBe('zoom-in');
  });
});
