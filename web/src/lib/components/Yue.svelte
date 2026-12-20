<script lang="ts">
	import { onMount } from 'svelte';
	import { appState } from '$lib/app.svelte';
	import { audioPlayer } from '$lib/audio.svelte';
	import { avatarState } from '$lib/avatar.svelte';
	import type { Outfit } from '$lib/cosmetics';
	import { loadOutfit } from '$lib/yue/assets';
	import { poseFor, type Activity } from '$lib/yue/pose';
	import { YueStage } from '$lib/yue/stage';

	let { activity = 'resting', outfit }: { activity?: Activity; outfit?: Outfit } = $props();

	let canvas: HTMLCanvasElement;
	let stage = $state<YueStage | null>(null);
	let status = $state<'loading' | 'ready' | 'failed'>('loading');
	let attempt = $state(0);

	let wearing = $derived(outfit ?? appState.me?.settings.outfit ?? 'calligraphy');
	let doing = $derived<Activity>(audioPlayer.playing ? 'speaking' : activity);
	let name = $derived(appState.me?.character.name ?? '林月');

	onMount(() => {
		const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
		const created = new YueStage(canvas, {
			level: () => audioPlayer.amplitude(),
			speaking: () => audioPlayer.playing,
			still: () => motion.matches
		});
		stage = created;
		const size = new ResizeObserver(([entry]) =>
			created.resize(entry.contentRect.width, entry.contentRect.height)
		);
		size.observe(canvas);
		const retry = () => (attempt += 1);
		window.addEventListener('online', retry);
		return () => {
			size.disconnect();
			window.removeEventListener('online', retry);
			created.destroy();
		};
	});

	$effect(() => {
		void attempt;
		if (!stage) return;
		const current = stage;
		const expression = avatarState.expression;
		const [clothes, action] = [wearing, doing];
		loadOutfit(clothes)
			.then((assets) =>
				current.show(clothes, poseFor(action, expression, assets.manifest.expressions))
			)
			.then(() => (status = 'ready'))
			.catch(() => {
				if (status !== 'ready') status = 'failed';
			});
	});
</script>

<div class="yue" class:ready={status === 'ready'}>
	<div class="picture" role="img" aria-label={name}><canvas bind:this={canvas}></canvas></div>
	{#if status === 'failed'}
		<div class="missing">
			<span class="cjk-display" aria-hidden="true">月</span>
			<button class="btn btn-ghost btn-sm" type="button" onclick={() => (attempt += 1)}>
				Load {name}'s picture again
			</button>
		</div>
	{/if}
</div>

<style>
	.yue {
		position: relative;
		width: 100%;
		height: 100%;
	}

	.picture {
		height: 100%;
	}

	canvas {
		display: block;
		width: 100%;
		height: 100%;
		opacity: 0;
		transition: opacity 240ms ease;
	}

	.ready canvas {
		opacity: 1;
	}

	.missing {
		position: absolute;
		inset: auto 0 12%;
		display: grid;
		justify-items: center;
		gap: 16px;
	}

	.missing span {
		font-size: 7rem;
		line-height: 1;
		color: var(--cinnabar);
	}
</style>
