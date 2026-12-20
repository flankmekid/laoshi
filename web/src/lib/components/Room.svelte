<script lang="ts">
	import { onMount } from 'svelte';
	import { appState } from '$lib/app.svelte';
	import { fade } from 'svelte/transition';
	import { sync } from '$lib/offline/sync.svelte';
	import { available, type Shop } from '$lib/ink/cosmetics';
	import Fireflies from './Fireflies.svelte';
	import type { DeskItem } from '$lib/cosmetics';
	import { loadManifest, roomAt, roomUrl, type Room } from '$lib/yue/assets';

	let { room, desk: tried, glow = false }: {
		room?: Room;
		/** Try an item on the desk without owning it. */
		desk?: DeskItem;
		/** Show the fireflies without owning them. */
		glow?: boolean;
	} = $props();

	let portrait = $state<boolean | null>(null);
	let shown = $state<{ src: string; name: Room; upright: boolean }>();
	let hour = $state(new Date().getHours());
	let still = $state(true);
	let hidden = $state(false);
	let fireflies = $state(false);

	$effect(() => {
		fireflies = false;
		if (!appState.me) return;
		let stale = false;
		void Promise.all([sync.recall<boolean>('room-fireflies'), sync.recall<Shop>('/api/shop')])
			.then(([active, shop]) => {
				if (!stale && active && shop) fireflies = available(shop).includes('room-fireflies');
			})
			.catch(() => {});
		return () => { stale = true; };
	});
	let desk = $derived(tried ?? appState.me?.settings.desk ?? 'none');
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
				<img class="scene" src={shown.src} alt="" />
				{#if desk !== 'none'}
					<div class="desk {desk} {shown.name}"><img src="/yue/v1/desk/{desk}.webp" alt="" /></div>
				{/if}
				{#if (glow || fireflies) && !hidden}
					<div class="window"><Fireflies /></div>
				{/if}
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

	/* Stands on the front of the desk. Widths follow each object's real size. */
	.desk {
		--size: 1;
		position: absolute;
		left: 13.3%;
		bottom: 18.5%;
		width: calc(9.5% * var(--size));
		transform: translateX(-50%);
	}

	.portrait .desk {
		left: 20%;
		bottom: 26.6%;
		width: calc(17% * var(--size));
	}

	.desk::before {
		content: '';
		position: absolute;
		inset: auto -4% -3%;
		height: 14%;
		border-radius: 50%;
		background: radial-gradient(closest-side, #1a0f0a99, transparent);
	}

	.desk img {
		position: relative;
		display: block;
		width: 100%;
	}

	.brushes { --size: 0.8; }
	.teapot { --size: 1.35; }
	.radio { --size: 1.25; }
	.cat { --size: 1.4; }

	.sunset img { filter: brightness(0.86) sepia(0.22); }
	.rainNight img { filter: brightness(0.6) saturate(0.85); }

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

	.scene {
		display: block;
		position: absolute;
		inset: 0;
		width: 100%;
		height: 100%;
		object-fit: cover;
		object-position: 50% 100%;
	}
</style>
