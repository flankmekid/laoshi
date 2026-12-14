<script lang="ts">
	import type { ProfileIconId } from '$lib/profileIcons';

	let { name = 'seal', size = 24 }: { name?: ProfileIconId | string; size?: number } = $props();
</script>

<svg
	width={size}
	height={size}
	viewBox="0 0 24 24"
	fill="none"
	stroke="currentColor"
	stroke-width="1.7"
	stroke-linecap="round"
	stroke-linejoin="round"
	aria-hidden="true"
	focusable="false"
>
	{#if name === 'panda'}
		<circle cx="12" cy="13" r="7" />
		<circle class="accent" cx="6" cy="6" r="2.5" />
		<circle class="accent" cx="18" cy="6" r="2.5" />
		<circle class="accent" cx="9" cy="12" r="1.4" />
		<circle class="accent" cx="15" cy="12" r="1.4" />
		<path d="M10 16h4" />
	{:else if name === 'bamboo'}
		<path d="M8 3v18M15 5v16" />
		<path d="M6 8h4M6 13h4M6 18h4M13 10h4M13 15h4" />
		<path class="accent" d="M8 8c2-3 4-4 4-4M15 10c2-2 3-3 4-3" />
	{:else if name === 'tea'}
		<path d="M5 10h11v5a4 4 0 0 1-4 4H9a4 4 0 0 1-4-4z" />
		<path d="M16 11h2a2 2 0 0 1 0 4h-2" />
		<path class="accent" d="M8 6c-1-1 1-2 0-3M12 6c-1-1 1-2 0-3" />
	{:else if name === 'lantern'}
		<ellipse cx="12" cy="11" rx="6" ry="7" />
		<path d="M9 4h6M9 18h6M12 18v3" />
		<path class="accent" d="M8 11h8" />
	{:else if name === 'crane'}
		<path d="M4 17c4-1 7-4 8-8 1-2 3-3 5-2" />
		<path d="M17 7l3-1-2 3" />
		<path d="M8 14l-3 4M12 15l2 4" />
		<path class="accent" d="M10 20h4" />
	{:else if name === 'koi'}
		<path d="M4 12c3-5 9-5 13 0-4 5-10 5-13 0z" />
		<path class="accent" d="M17 12l3-3v6z" />
		<circle cx="8" cy="11.5" r="0.8" fill="currentColor" stroke="none" />
		<path class="accent" d="M10 8c0 2 0 6 0 8" />
	{:else if name === 'moon'}
		<path d="M15 4a8 8 0 1 0 5 14 7 7 0 0 1-5-14z" />
		<path
			class="accent"
			d="M17 6l.8 1.6L19.4 8.4l-1.6.8L17 10.8l-.8-1.6L14.6 8.4l1.6-.8z"
		/>
	{:else if name === 'cloud'}
		<path d="M7 17a4 4 0 0 1-.5-8 6 6 0 0 1 11 1 3.5 3.5 0 0 1 0 7z" />
		<path class="accent" d="M9 12c1-1 3-1 4 0" />
	{:else if name === 'peak'}
		<path d="M3 19l6-10 4 6 3-4 5 8z" />
		<path class="accent" d="M9 9l1.5 2.5L12 9" />
	{:else if name === 'plum'}
		<path d="M4 20c4-2 7-6 9-11 1-2 3-4 6-5" />
		<circle class="accent" cx="10" cy="8" r="1.8" />
		<circle class="accent" cx="16" cy="6" r="1.8" />
		<circle class="accent" cx="14" cy="13" r="1.8" />
	{:else if name === 'orchid'}
		<path d="M12 21V10" />
		<path d="M12 10c-3-2-3-5 0-6 3 1 3 4 0 6z" />
		<path
			class="accent"
			d="M12 14c-4 0-6-2-6-4 2 0 5 1 6 4zM12 17c4 0 6-2 6-4-2 0-5 1-6 4z"
		/>
	{:else}
		<rect x="4" y="4" width="16" height="16" rx="4" />
		<path d="M8 9h8M8 13h8M12 9v8" />
	{/if}
</svg>

<style>
	.accent {
		stroke: var(--cinnabar);
	}
</style>
