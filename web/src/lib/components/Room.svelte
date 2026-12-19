<script lang="ts">
	import { onMount } from 'svelte';
	import { appState } from '$lib/app.svelte';
	import { fade } from 'svelte/transition';
	import { loadManifest, roomAt, roomUrl, type Room } from '$lib/yue/assets';

	let { room }: { room?: Room } = $props();

	let portrait = $state<boolean | null>(null);
	let shown = $state<{ src: string; name: Room; upright: boolean }>();
	let hour = $state(new Date().getHours());
	let still = $state(true);
	let hidden = $state(false);
	let wanted = $derived(roomAt(room ?? appState.me?.settings.room ?? 'overcast', hour));

	onMount(() => {
		const shape = window.matchMedia('(orientation: portrait)');
		const motion = matchMedia('(prefers-reduced-motion: reduce)');
		const read = () => {
			portrait = shape.matches;
			still = motion.matches;
			hidden = document.hidden;
			hour = new Date().getHours();
		};
		read();
		const timer = setInterval(read, 60000);
		shape.addEventListener('change', read);
		motion.addEventListener('change', read);
		document.addEventListener('visibilitychange', read);
		return () => {
			clearInterval(timer);
			shape.removeEventListener('change', read);
			motion.removeEventListener('change', read);
			document.removeEventListener('visibilitychange', read);
		};
	});

	$effect(() => {
		if (portrait === null) return;
		let stale = false;
		const [name, upright] = [wanted, portrait];
		loadManifest()
			.then(async (manifest) => {
				const image = new Image();
				image.src = roomUrl(manifest, name, upright);
				await image.decode();
				if (!stale) shown = { src: image.src, name, upright };
			})
			// Without the picture the page keeps its paper background.
			.catch(() => {});
		return () => {
			stale = true;
		};
	});
</script>

<div class="room" aria-hidden="true">
	{#if shown}
		{#key shown.src}
			<div class="plate" class:portrait={shown.upright}
				in:fade={{ duration: still ? 0 : 650 }} out:fade={{ delay: still ? 0 : 650, duration: 0 }}>
				<img src={shown.src} alt="" />
				{#if !still && !hidden && (shown.name === 'winter' || shown.name === 'rainNight')}
					<div class="window" class:rain={shown.name === 'rainNight'}>
						{#each Array(36) as _, i}
							<i style:left={(i * 37) % 100 + '%'} style:animation-delay={-i * 1.37 + 's'}
								style:--speed={0.75 + (i % 7) * 0.1}></i>
						{/each}
					</div>
				{/if}
			</div>
		{/key}
	{/if}
</div>

<style>
	.room {
		position: absolute;
		inset: 0;
		overflow: hidden;
		container-type: size;
		pointer-events: none;
	}

	/* Anchor the glass to image coordinates even when cover crops the room. */
	.plate {
		position: absolute;
		bottom: 0;
		left: 50%;
		transform: translateX(-50%);
		width: max(100cqw, 177.778cqh);
		aspect-ratio: 16 / 9;
	}

	.portrait {
		width: max(100cqw, 56.25cqh);
		aspect-ratio: 9 / 16;
	}

	.window {
		position: absolute;
		inset: 0 62% 35% 7%;
		clip-path: polygon(0 0, 100% 23%, 100% 84%, 0 100%);
		overflow: hidden;
	}

	.portrait .window {
		inset: 0 68% 45% 0;
		clip-path: polygon(0 0, 100% 11%, 100% 90%, 0 100%);
	}

	i {
		position: absolute;
		width: 3px;
		height: 3px;
		border-radius: 50%;
		background: #fff9;
		animation: fall calc(8s * var(--speed)) linear infinite;
	}

	.rain i {
		width: 1px;
		height: 12px;
		background: #deedff44;
		animation-duration: calc(0.85s * var(--speed));
	}

	@keyframes fall {
		from { transform: translate(10px, -14px); }
		to { transform: translate(-18px, 70cqh); }
	}

	img {
		display: block;
		position: absolute;
		inset: 0;
		width: 100%;
		height: 100%;
		object-fit: cover;
		object-position: 50% 100%;
	}
</style>
