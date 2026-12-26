<script module lang="ts">
  const paths = {
    open: 'M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v2M3 7v11a1 1 0 0 0 1 1h14a1.6 1.6 0 0 0 1.5-1l2-6a1 1 0 0 0-1-1.4H7l-3 7.7',
    window: 'M9 9h11v11H9zM5 15H4V4h11v1m-1 7v5m-2.5-2.5h5',
    tab: 'M3 7a2 2 0 0 1 2-2h4l3 3h7a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2zm9 4v5m-2.5-2.5h5',
    search: 'M15.5 15.5 21 21M17 10.5a6.5 6.5 0 1 1-13 0 6.5 6.5 0 0 1 13 0Z',
    reload: 'M20 7v5h-5M20 12a8 8 0 1 0-2 5.3',
    folder:
      'M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2zm9 3v6m-3-3h6',
    close: 'm6 6 12 12M18 6 6 18',
    settings:
      'M9.5 4.5 10 3h4l.5 1.5a2 2 0 0 0 2.7 1.6l1.6-.4 2 3.5-1.1 1.2a2.4 2.4 0 0 0 0 3.2l1.1 1.2-2 3.5-1.6-.4a2 2 0 0 0-2.7 1.6L14 21h-4l-.5-1.5a2 2 0 0 0-2.7-1.6l-1.6.4-2-3.5 1.1-1.2a2.4 2.4 0 0 0 0-3.2L3.2 9.2l2-3.5 1.6.4a2 2 0 0 0 2.7-1.6ZM15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z',
    collapse:
      'M5 5h14a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1Zm4 0v14m6-10-3 3 3 3',
    expand:
      'M5 5h14a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1Zm4 0v14m4-10 3 3-3 3',
    up: 'm6 14 6-6 6 6',
    down: 'm6 10 6 6 6-6',
    trash: 'M4 6h16M9 6V3h6v3m3 0-1 14H7L6 6m4 4v6m4-6v6',
  } satisfies Record<string, string>;

  export type IconName = keyof typeof paths;
</script>

<script lang="ts">
  let { name }: { name: IconName } = $props();
</script>

<svg
  aria-hidden="true"
  focusable="false"
  width="20"
  height="20"
  viewBox="0 0 24 24"
  fill="none"
  stroke="currentColor"
  stroke-width="1.65"
  stroke-linecap="round"
  stroke-linejoin="round"><path d={paths[name]} /></svg
>
