<script lang="ts">
	import type { Snippet } from 'svelte';
	import type { Activity } from '$lib/yue/pose';
	import Room from './Room.svelte';
	import Teacher from './Teacher.svelte';

	let {
		activity = 'resting',
		talk,
		below
	}: {
		activity?: Activity;
		/** Speech bubble. It stays clear of her face. */
		talk?: Snippet;
		/** Controls at the bottom edge, in front of her. */
		below?: Snippet;
	} = $props();
	let talkHeight = $state(0);
</script>

<Room />
<main>
	<div class="talk" bind:clientHeight={talkHeight}>{@render talk?.()}</div>
	<div class="teacher" style:--talk={talkHeight + 'px'}><Teacher {activity} /></div>
	<div class="below">{@render below?.()}</div>
</main>

<style>
	main {
		position: relative;
		flex: 1;
		display: grid;
		grid-template: minmax(0, 1fr) auto / minmax(0, 1fr);
		width: 100%;
		min-height: 0;
		overflow: hidden;
		padding: 0 var(--gutter);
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
		pointer-events: none;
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
