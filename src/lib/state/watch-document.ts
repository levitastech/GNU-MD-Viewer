import { trackLifecycle } from '../platform/lifecycle-diagnostics';
// One pending timer/poll per active document, never overlapping reads.
export const watchDocument = (
  poll: () => Promise<boolean>,
  reload: () => Promise<void>,
  onError: (error: unknown) => void,
): (() => void) => {
  const release = trackLifecycle('watch');
  let stopped = false;
  let timer: ReturnType<typeof setTimeout>;
  const check = async (): Promise<void> => {
    try {
      const changed = await poll();
      if (!stopped && changed) await reload();
    } catch (error) {
      if (!stopped) onError(error);
    } finally {
      if (!stopped)
        timer = setTimeout(() => {
          void check();
        }, 150);
    }
  };
  timer = setTimeout(() => {
    void check();
  }, 150);
  return () => {
    release();
    stopped = true;
    clearTimeout(timer);
  };
};
