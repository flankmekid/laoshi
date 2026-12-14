<script lang="ts">
	import { onMount } from 'svelte';
	import { appState } from '$lib/app.svelte';
	import { avatarState } from '$lib/avatar.svelte';
	import { audioPlayer } from '$lib/audio.svelte';

	let {
		class: className = '',
		parts = null
	}: { class?: string; parts?: Record<string, unknown> | null } = $props();
	let mount = $state<HTMLDivElement | null>(null);
	let error = $state(false);
	let ready = $state(false);

	interface ManifestLayer {
		id: string;
		group: string;
		file?: string;
		variants?: Record<string, string | null>;
	}
	interface Manifest {
		canvas: { width: number; height: number };
		anchors: Record<string, { x?: number; y?: number }>;
		layers: ManifestLayer[];
		defaults?: { accessory?: string };
		expressions: Record<string, { eyes: string; brows: string; mouth: string }>;
	}

	function collectFiles(manifest: Manifest): string[] {
		const files: string[] = [];
		for (const layer of manifest.layers) {
			if (layer.file) files.push(layer.file);
			if (layer.variants) {
				for (const file of Object.values(layer.variants)) {
					if (file) files.push(file);
				}
			}
		}
		return [...new Set(files)];
	}

	onMount(() => {
		let destroyed = false;
		let app: any = null;
		const reduced =
			typeof window !== 'undefined' &&
			window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

		async function boot() {
			try {
				const PIXI = await import('pixi.js');
				const manifest: Manifest = await fetch('/avatar/manifest.json').then((response) =>
					response.json()
				);
				if (!mount) return;
				const files = collectFiles(manifest);
				const loaded: Record<string, any> = {};
				const textures = await Promise.all(
					files.map((file) => PIXI.Assets.load('/avatar/' + file))
				);
				files.forEach((file, index) => {
					loaded[file] = textures[index];
				});
				if (destroyed || !mount) return;

				const { width, height } = manifest.canvas;
				app = new PIXI.Application();
				await app.init({
					width,
					height,
					backgroundAlpha: 0,
					antialias: true,
					resolution: Math.min(2, window.devicePixelRatio || 1),
					autoDensity: true
				});
				if (destroyed) {
					app.destroy(true, { children: true });
					return;
				}
				const canvas = app.canvas as HTMLCanvasElement;
				canvas.style.width = '100%';
				canvas.style.height = '100%';
				canvas.style.display = 'block';
				canvas.setAttribute('role', 'img');
				canvas.setAttribute('aria-label', 'laoshi, your animated Mandarin tutor');
				mount.appendChild(canvas);

				const neck = manifest.anchors.neck_base ?? { x: width / 2, y: height * 0.53 };
				const neckX = neck.x ?? width / 2;
				const neckY = neck.y ?? height * 0.53;
				const bottom = { x: width / 2, y: height };

				function container(pivot: { x: number; y: number }) {
					const c = new PIXI.Container();
					c.position.set(pivot.x, pivot.y);
					c.pivot.set(pivot.x, pivot.y);
					return c;
				}
				const hairBack = container({ x: neckX, y: neckY });
				const body = container(bottom);
				const head = container({ x: neckX, y: neckY });
				const hairFront = container({ x: neckX, y: neckY });
				const accessories = container({ x: neckX, y: neckY });

				app.stage.addChild(hairBack, body, head, hairFront, accessories);

				const buckets: Record<string, any> = {
					hair_back: hairBack,
					body,
					neck: body,
					face: head,
					eyes: head,
					brows: head,
					mouth: head,
					hair_front: hairFront,
					accessories
				};
				const variantSprites: Record<string, Record<string, any>> = {};
				const shownVariants: Record<string, string> = {
					eyes: 'open',
					brows: 'neutral',
					mouth: 'closed',
					accessories: 'none'
				};

				function addSprite(bucket: any, file: string) {
					const sprite = new PIXI.Sprite(loaded[file]);
					sprite.position.set(0, 0);
					sprite.width = width;
					sprite.height = height;
					bucket.addChild(sprite);
					return sprite;
				}

				for (const layer of manifest.layers) {
					const bucket = buckets[layer.group];
					if (!bucket) continue;
					if (layer.variants) {
						variantSprites[layer.id] = {};
						for (const [variant, file] of Object.entries(layer.variants)) {
							if (!file) continue;
							const sprite = addSprite(bucket, file);
							sprite.alpha = 0;
							variantSprites[layer.id][variant] = sprite;
						}
					} else if (layer.file) {
						addSprite(bucket, layer.file);
					}
				}

				function wantedAccessory(): string {
					const custom = parts?.accessory ?? appState.me?.character.avatar_parts?.accessory;
					if (typeof custom === 'string' && custom) return custom;
					return manifest.defaults?.accessory ?? 'none';
				}

				let time = 0;
				let hairOffset = 0;
				let hairVelocity = 0;
				let nextBlink = 2 + Math.random() * 4;
				let blinkAt = -1;
				let level = 0;

				function setVariant(group: string, wanted: string, dt: number, immediate = false) {
					const sprites = variantSprites[group];
					if (!sprites) return;
					const instant = immediate || reduced;
					for (const [name, sprite] of Object.entries(sprites)) {
						const target = name === wanted ? 1 : 0;
						sprite.alpha = instant ? target : sprite.alpha + (target - sprite.alpha) * Math.min(1, dt * 14);
					}
					shownVariants[group] = wanted;
				}

				const tick = (ticker: { deltaMS: number }) => {
					const dt = Math.min(0.05, (ticker.deltaMS || 16) / 1000);
					time += dt;
					const expression =
						manifest.expressions[avatarState.expression] ?? manifest.expressions.neutral;

					if (!reduced) {
						const breath = 1 + 0.0125 + 0.0025 * Math.sin(time * 1.35);
						body.scale.y = breath;
						head.scale.y = 1 + (breath - 1) * 0.85;

						const sway = 0.013 * Math.sin(time * 0.55 + 0.4);
						head.rotation = sway;

						// A damped spring makes the hair trail the head's sway.
						const stiffness = 70;
						const damping = 9;
						hairVelocity +=
							(stiffness * (sway - hairOffset) - damping * hairVelocity) * dt;
						hairOffset += hairVelocity * dt;
						hairBack.rotation = hairOffset * 0.55;
						hairFront.rotation = hairOffset;
						hairBack.position.x = neckX - hairOffset * 150;
						hairFront.position.x = neckX - hairOffset * 230;
					}

					let eyes = expression.eyes;
					if (!reduced) {
						if (eyes === 'open') {
							if (blinkAt < 0 && time > nextBlink) {
								blinkAt = time;
								nextBlink = time + 2 + Math.random() * 4;
							}
							if (blinkAt >= 0) {
								const elapsed = time - blinkAt;
								if (elapsed >= 0.18) blinkAt = -1;
								else eyes = ['half', 'closed', 'half', 'open'][Math.min(3, Math.floor(elapsed / 0.045))];
							}
						} else {
							blinkAt = -1;
						}
					}

					let mouth = expression.mouth;
					const raw = audioPlayer.playing ? audioPlayer.amplitude() : 0;
					level += (raw - level) * Math.min(1, dt * 18);
					if (level > 0.012) {
						if (level > 0.11) mouth = 'OU';
						else if (level > 0.07) mouth = 'A';
						else mouth = 'IE';
					}

					setVariant('eyes', eyes, dt);
					setVariant('brows', expression.brows, dt);
					setVariant('mouth', mouth, dt);
					setVariant('accessories', wantedAccessory(), dt);
				};

				for (const group of Object.keys(variantSprites)) {
					const first =
						group === 'accessories'
							? wantedAccessory()
							: manifest.expressions.neutral[group as 'eyes' | 'brows' | 'mouth'];
					setVariant(group, first, 0.016, true);
				}
				app.ticker.add(tick);
				ready = true;
			} catch (cause) {
				console.error('avatar failed to start', cause);
				error = true;
			}
		}
		void boot();

		return () => {
			destroyed = true;
			try {
				app?.destroy(true, { children: true, texture: false });
			} catch {
				// Nothing else to clean up.
			}
		};
	});
</script>

<div class="avatar-root {className}" class:ready>
	<div class="pixi-mount" bind:this={mount}></div>
	{#if !ready}
		<img class="fallback" src="/avatar/fallback.png" alt="laoshi, a friendly Mandarin tutor" />
	{/if}
</div>

<style>
	.avatar-root {
		position: relative;
		width: 100%;
		aspect-ratio: 2 / 3;
		/* The placeholder (and a bust-style final rig) fades into the page at the cut. */
		-webkit-mask-image: linear-gradient(to bottom, #000 0%, #000 91%, transparent 100%);
		mask-image: linear-gradient(to bottom, #000 0%, #000 91%, transparent 100%);
	}

	.pixi-mount,
	.fallback {
		position: absolute;
		inset: 0;
		width: 100%;
		height: 100%;
	}

	.fallback {
		object-fit: contain;
		transition: opacity 240ms ease;
	}

	.avatar-root.ready .fallback {
		opacity: 0;
		pointer-events: none;
	}
</style>
