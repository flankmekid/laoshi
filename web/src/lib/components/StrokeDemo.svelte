<script lang="ts">
	import { onDestroy, untrack } from 'svelte';
	import type { Character } from '$lib/ink/strokes';
	import Icon from './Icon.svelte';

	let {
		character,
		controls = true,
		autoplay = true,
		highlight = []
	}: {
		character: Character;
		controls?: boolean;
		autoplay?: boolean;
		/** Strokes to point out, counted from zero. */
		highlight?: number[];
	} = $props();

	const STROKE_MS = 750;
	const id = $props.id();

	let total = $derived(character.outlines.length);
	let shown = $state(0);
	let playing = $state(false);
	let timer: ReturnType<typeof setTimeout> | undefined;

	function stop() {
		clearTimeout(timer);
		playing = false;
	}

	function play() {
		stop();
		shown = 0;
		playing = true;
		const step = () => {
			if (shown >= total) return stop();
			shown += 1;
			timer = setTimeout(step, STROKE_MS);
		};
		timer = setTimeout(step, 250);
	}

	function show(count: number) {
		stop();
		shown = Math.max(0, Math.min(total, count));
	}

	$effect(() => {
		character;
		untrack(() => {
			const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
			if (autoplay && !still) play();
			else show(total);
		});
	});

	onDestroy(stop);

	const points = (line: Character['lines'][number]) =>
		line.map(([x, y]) => `${x * 1024},${900 - y * 1024}`).join(' ');
</script>

<div class="demo">
	<svg
		viewBox="0 0 1024 1024"
		role="img"
		aria-label={`${character.character}, ${total} ${total === 1 ? 'stroke' : 'strokes'}`}
	>
		<path class="grid" d="M0 0L1024 1024M1024 0L0 1024M512 0V1024M0 512H1024" />
		<g transform="translate(0 900) scale(1 -1)">
			{#each character.outlines as outline, index (index)}
				<path class="ghost" d={outline} />
				{#if index < shown}
					<clipPath id={`${id}-${index}`}><path d={outline} /></clipPath>
					<polyline
						class="ink"
						class:newest={playing && index === shown - 1}
						class:marked={highlight.includes(index)}
						clip-path={`url(#${id}-${index})`}
						pathLength="1"
						points={points(character.lines[index])}
					/>
				{/if}
			{/each}
		</g>
	</svg>
	{#if controls}
		<div class="controls">
			<button
				class="btn btn-ghost btn-icon"
				type="button"
				aria-label="Previous stroke"
				disabled={shown === 0}
				onclick={() => show(shown - 1)}
			>
				<Icon name="arrow-left" size={20} />
			</button>
			<button class="btn btn-ghost btn-icon" type="button" aria-label="Play all strokes" onclick={play}>
				<Icon name="play" size={20} />
			</button>
			<button
				class="btn btn-ghost btn-icon"
				type="button"
				aria-label="Next stroke"
				disabled={shown === total}
				onclick={() => show(shown + 1)}
			>
				<Icon name="chevron-right" size={20} />
			</button>
			<span class="count">{shown} / {total}</span>
		</div>
	{/if}
</div>

<style>
	.demo {
		display: grid;
		gap: 10px;
	}

	svg {
		display: block;
		width: 100%;
		border: 1px solid var(--line-strong);
		border-radius: var(--radius-sm);
		background: var(--card-bright);
	}

	.grid {
		fill: none;
		stroke: var(--cinnabar);
		stroke-width: 3;
		stroke-dasharray: 18 18;
		opacity: 0.3;
	}

	.ghost {
		fill: var(--ink);
		opacity: 0.13;
	}

	.ink {
		fill: none;
		stroke: var(--ink);
		stroke-width: 200;
		stroke-linecap: round;
		stroke-linejoin: round;
	}

	.newest {
		stroke: var(--cinnabar);
		stroke-dasharray: 1 1;
		animation: draw 600ms ease-in-out both;
	}

	.marked {
		stroke: var(--cinnabar);
	}

	@keyframes draw {
		from {
			stroke-dashoffset: 1;
		}
		to {
			stroke-dashoffset: 0;
		}
	}

	.controls {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		justify-content: center;
		gap: 8px;
	}

	.count {
		font-size: var(--text-sm);
		font-variant-numeric: tabular-nums;
	}
</style>
