// Compile-time disabled in the normal build; contains no IPC or filesystem access.
const counts = new Map<string, number>();
export function trackLifecycle(kind: string): () => void {
  if (import.meta.env.VITE_V5_HARNESS !== '1') return () => {};
  counts.set(kind, (counts.get(kind) ?? 0) + 1);
  let released = false;
  return () => {
    if (!released) counts.set(kind, (counts.get(kind) ?? 1) - 1);
    released = true;
  };
}
export const lifecycleCounts = (): Readonly<Record<string, number>> =>
  Object.fromEntries(counts);
