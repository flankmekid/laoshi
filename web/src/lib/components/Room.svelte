<script lang="ts">
	import { onMount } from 'svelte';
	import { appState } from '$lib/app.svelte';
	import { fade } from 'svelte/transition';
	import { sync } from '$lib/offline/sync.svelte';
	import { available, type Shop } from '$lib/ink/cosmetics';
	import Fireflies from './Fireflies.svelte';
	import type { DeskItem, WallItem } from '$lib/cosmetics';
	import { bookUrl, loadManifest, roomAt, roomUrl, shelfBooks, type Manifest, type Room } from '$lib/yue/assets';

	let { room, desk: triedDesk, wall: triedWall, glow = false }: {
		room?: Room;
		/** Try an item on the desk without owning it. */
		desk?: DeskItem;
		/** Try an item on the wall without owning it. */
		wall?: WallItem;
		/** Show the fireflies without owning them. */
		glow?: boolean;
	} = $props();

	const id = $props.id();

	// The panes between the window bars, in pixels of the room pictures. Every room has the same window.
	const GLASS = {
		landscape: {
			width: 700, height: 692,
			panes: 'M0 0H50L181 44V680L0 692Z M225 60L398 122V661L225 673Z M433 134L565 181V648L433 658Z'
				+ ' M595 191L695 222V636L595 645Z M243 0H398V61Z M433 0H466L565 49V128L433 80Z M595 65L695 108V180L595 142Z'
		},
		portrait: {
			width: 356, height: 1190,
			panes: 'M0 352L110 408V1169L0 1190Z M151 430L244 478V1146L151 1163Z M279 496L356 537V1128L279 1140Z'
				+ ' M0 113L110 193V326L0 258Z M151 223L244 293V407L151 350Z M279 319L356 376V478L279 430Z'
		}
	};

	let portrait = $state<boolean | null>(null);
	let shown = $state<{ src: string; name: Room; upright: boolean }>();
	let hour = $state(new Date().getHours());
	let still = $state(true);
	let hidden = $state(false);
	let fireflies = $state(false);
	let manifest = $state.raw<Manifest | null>(null);
	let books = $derived(manifest ? shelfBooks(manifest, appState.me?.keepsakes) : []);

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
	let desk = $derived(triedDesk ?? appState.me?.settings.desk ?? 'none');
	let wall = $derived(triedWall ?? appState.me?.settings.wall ?? 'none');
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
			.then(async (loaded) => {
				manifest = loaded;
				const image = new Image();
				image.src = roomUrl(loaded, name, upright);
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
	<svg width="0" height="0">
		{#each Object.entries(GLASS) as [shape, { width, height, panes }] (shape)}
			<clipPath id="{id}-{shape}" clipPathUnits="objectBoundingBox">
				<path d={panes} transform="scale({1 / width} {1 / height})" />
			</clipPath>
		{/each}
	</svg>
	{#if shown}
		{@const glass = `url(#${id}-${shown.upright ? 'portrait' : 'landscape'})`}
		{#key shown.src}
			<div class="plate" class:portrait={shown.upright}
				in:fade={{ duration: still ? 0 : 650 }} out:fade={{ delay: still ? 0 : 650, duration: 0 }}>
				<img class="scene" src={shown.src} alt="" />
				{#if wall !== 'none'}
					<div class="wall {wall} {shown.name}"><img src="/yue/v1/wall/{wall}.webp" alt="" /></div>
				{/if}
				{#if books.length}
					<div class="books {shown.name}">
						{#each books as goal (goal)}<img src={bookUrl(goal)} alt="" />{/each}
					</div>
				{/if}
				{#if desk !== 'none'}
					<img class="clear" src="/yue/v1/clear/{shown.name}-{shown.upright ? 'portrait' : 'landscape'}.webp" alt="" />
					<div class="desk {desk} {shown.name}"><img src="/yue/v1/desk/{desk}.webp" alt="" /></div>
				{/if}
				{#if (glow || fireflies) && !hidden}
					<div class="window" style:clip-path={glass}><Fireflies /></div>
				{/if}
				{#if !still && !hidden && (shown.name === 'winter' || shown.name === 'rainNight')}
					<div class="window" class:rain={shown.name === 'rainNight'} style:clip-path={glass}>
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

	/* The same boxes as GLASS, as a share of the picture. */
	.window {
		position: absolute;
		left: 0;
		top: 0;
		width: 36.458%;
		height: 64.074%;
	}

	.portrait .window {
		width: 32.963%;
		height: 61.979%;
	}

	/* Hides the mug that is painted into the room. cut-art.py has the same boxes in pixels. */
	.clear {
		position: absolute;
		left: 11.979%;
		top: 67.593%;
		width: 7.292%;
		height: 16.667%;
	}

	.portrait .clear {
		left: 0;
		top: 64.583%;
		width: 15.741%;
		height: 12.5%;
	}

	.wall {
		--size: 1;
		position: absolute;
		left: 56%;
		top: 10%;
		height: calc(46% * var(--size));
		transform: translateX(-50%);
	}

	.portrait .wall {
		left: 76%;
		top: 25%;
		height: calc(28% * var(--size));
	}

	.wall img {
		display: block;
		height: 100%;
	}

	/* A stack on top of the bookcase. It grows upwards from the first book. */
	.books {
		position: absolute;
		left: 79%;
		bottom: 43.6%;
		display: flex;
		flex-direction: column-reverse;
		width: 7.5%;
		transform: translateX(-50%);
	}

	.portrait .books {
		left: 76%;
		bottom: 43.4%;
		width: 15%;
	}

	.books img {
		display: block;
		width: 100%;
	}

	.books img:nth-child(even) {
		transform: translateX(4%);
	}

	.books img:nth-child(3n) {
		transform: translateX(-3%);
	}

	/* Stands on the front of the desk. Widths follow each object's real size, and include its shadow. */
	.desk {
		--size: 1;
		position: absolute;
		left: 14.5%;
		bottom: 19.2%;
		width: calc(10.6% * var(--size));
		transform: translateX(-50%);
	}

	.portrait .desk {
		left: 19%;
		bottom: 27.5%;
		width: calc(19% * var(--size));
	}

	.desk img {
		display: block;
		width: 100%;
	}

	.brushpot, .gaiwan { --size: 0.6; }
	.thermos { --size: 0.62; }
	.vase { --size: 0.75; }
	.tiger { --size: 0.8; }
	.persimmons { --size: 0.95; }
	.knot, .lanterns { --size: 0.9; }
	.kite { --size: 0.75; }
	.fan { --size: 0.85; }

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
