<script lang="ts">
	import type { Snippet } from 'svelte';
	import type { DeskItem, Group, Outfit, WallItem } from '$lib/cosmetics';
	import type { Activity } from '$lib/yue/pose';
	import Room from './Room.svelte';
	import Teacher from './Teacher.svelte';

	let {
		activity = 'resting',
		outfit,
		desk,
		wall,
		glow,
		onpick,
		talk,
		below,
		panel
	}: {
		activity?: Activity;
		outfit?: Outfit;
		desk?: DeskItem;
		wall?: WallItem;
		glow?: boolean;
		/** Makes her, the desk and the wall open their part of the shop. */
		onpick?: (group: Group) => void;
		/** Speech bubble. It stays clear of her face. */
		talk?: Snippet;
		/** Controls at the bottom edge, in front of her. */
		below?: Snippet;
		/** Takes the place of the bubble and controls, beside her or under her. */
		panel?: Snippet;
	} = $props();
	let talkHeight = $state(0);
</script>

<div class="backdrop" class:shared={panel}>
	<Room {desk} {wall} {glow} />
	{#if onpick}
		<div class="plate">
			<button class="spot" type="button" aria-label="Choose something for the desk" onclick={() => onpick('Desk')}>
				<span class="chip">Desk</span>
			</button>
			<button class="spot hung" type="button" aria-label="Choose something for the wall" onclick={() => onpick('Wall')}>
				<span class="chip">Wall</span>
			</button>
		</div>
	{/if}
</div>
<main class:shared={panel}>
	<div class="talk" bind:clientHeight={talkHeight}>{#if !panel}{@render talk?.()}{/if}</div>
	<div class="teacher" style:--talk={talkHeight + 'px'}>
		<Teacher {activity} {outfit} />
		{#if onpick}
			<button class="spot her" type="button" aria-label="Choose an outfit" onclick={() => onpick('Outfits')}>
				<span class="chip">Outfits</span>
			</button>
		{/if}
	</div>
	<div class="below">{#if !panel}{@render below?.()}{/if}</div>
</main>
{#if panel}<aside>{@render panel()}</aside>{/if}

<style>
	.backdrop {
		position: absolute;
		inset: 0;
		container-type: size;
	}

	/* Follows the picture in Room, so the desk stays under the button when the room is cropped. */
	.plate {
		position: absolute;
		bottom: 0;
		left: 50%;
		transform: translateX(-50%);
		width: max(100cqw, 177.778cqh);
		aspect-ratio: 16 / 9;
		pointer-events: none;
	}

	.spot {
		position: absolute;
		left: 6%;
		bottom: 14%;
		width: 22%;
		height: 17%;
		padding: 0;
		border: 0;
		border-radius: var(--radius-lg);
		background: none;
		pointer-events: auto;
		cursor: pointer;
	}

	.hung {
		left: 49%;
		bottom: 44%;
		width: 14%;
		height: 46%;
	}

	.her {
		left: 50%;
		bottom: 0;
		width: auto;
		height: 92%;
		aspect-ratio: 2 / 5;
		transform: translateX(-50%);
	}

	.spot .chip {
		position: absolute;
		top: 50%;
		left: 50%;
		transform: translate(-50%, -50%);
		background: var(--card-bright);
		opacity: 0;
		transition: opacity 160ms ease;
	}

	.spot:hover .chip,
	.spot:focus-visible .chip {
		opacity: 1;
	}

	.shared .chip {
		display: none;
	}

	aside {
		position: absolute;
		/* In front of the phone dock. */
		z-index: 60;
		inset: auto 0 0;
		height: 54dvh;
	}

	@media (orientation: portrait) {
		.plate {
			width: max(100cqw, 56.25cqh);
			aspect-ratio: 9 / 16;
		}

		.plate .spot {
			left: 4%;
			bottom: 24%;
			width: 34%;
			height: 13%;
		}

		.plate .hung {
			left: 62%;
			bottom: 47%;
			width: 28%;
			height: 28%;
		}

		.backdrop.shared {
			bottom: 54dvh;
		}

		main.shared {
			margin-bottom: 54dvh;
		}
	}

	main {
		position: relative;
		flex: 1;
		display: grid;
		grid-template: minmax(0, 1fr) auto / minmax(0, 1fr);
		width: 100%;
		min-height: 0;
		overflow: hidden;
		padding: 0 var(--gutter);
		/* The desk behind it can be clicked. */
		pointer-events: none;
	}

	.talk,
	.below {
		pointer-events: auto;
	}

	.talk {
		grid-area: 1 / 1;
		z-index: 2;
		justify-self: center;
		align-self: start;
		width: min(400px, 100%);
		padding-top: 12px;
	}

	.teacher {
		position: absolute;
		inset: max(14%, var(--talk) + 10px) auto 0;
		width: min(120vw, 100dvh);
		left: 50%;
		transform: translateX(-50%);
	}

	.teacher :global(button) { pointer-events: auto; }

	.below {
		grid-area: 2 / 1;
		z-index: 2;
		justify-self: center;
		width: min(560px, 100%);
		padding-bottom: calc(12px + var(--scene-dock, 0px));
	}

	/* Beside her on wide screens, so the bubble never crowds her face. */
	@media (orientation: landscape) {
		aside {
			inset: calc(72px + var(--safe-top)) var(--gutter) calc(20px + var(--scene-dock, 0px)) auto;
			width: min(420px, 42vw);
			height: auto;
		}

		.talk {
			justify-self: end;
			align-self: center;
			width: min(360px, 30vw);
		}

		.teacher {
			top: 4%;
			left: 37%;
			width: 68%;
		}

		.below {
			justify-self: end;
			width: min(480px, 42vw);
			padding-bottom: calc(28px + var(--scene-dock, 0px));
		}
	}

	@media (orientation: landscape) and (max-width: 999px) {
		aside {
			inset: 8px 8px 8px auto;
			width: 54%;
		}

		.teacher {
			left: 23%;
			width: 48%;
		}

		.talk, .below {
			width: 54%;
		}

		.talk {
			min-height: 0;
			max-height: 100%;
			overflow-y: auto;
			padding-top: 0;
			border-radius: var(--radius-lg);
		}

		.below {
			padding-bottom: calc(8px + var(--scene-dock, 0px));
		}
	}
</style>
