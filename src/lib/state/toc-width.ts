export const DEFAULT_TOC_WIDTH = 320;
export const MIN_TOC_WIDTH = 192;
export const MAX_TOC_WIDTH = 600;

export function clampTocWidth(width: number, available = Infinity): number {
  return Math.round(
    Math.max(MIN_TOC_WIDTH, Math.min(MAX_TOC_WIDTH, available * 0.45, width)),
  );
}
