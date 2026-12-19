<script lang="ts">
	import { appState } from '$lib/app.svelte';
	import { formatInterval } from '$lib/format';
	import { label } from '$lib/labels';

	let {
		intervals = {},
		disabled = false,
		onrate
	}: {
		intervals?: Record<string, number>;
		disabled?: boolean;
		onrate: (rating: number) => void;
	} = $props();

	const RATINGS = [
		{ value: 1, key: 'again' },
		{ value: 2, key: 'hard' },
		{ value: 3, key: 'good' },
		{ value: 4, key: 'easy' }
	] as const;

	let immersion = $derived(appState.me?.settings.ui_immersion);

	function onkeydown(event: KeyboardEvent) {
		if (disabled || event.repeat || event.ctrlKey || event.metaKey || event.altKey) return;
		if ((event.target as HTMLElement).closest('input, textarea, select, dialog')) return;
		if (['1', '2', '3', '4'].includes(event.key)) {
			event.preventDefault();
			onrate(Number(event.key));
		}
	}
</script>

<svelte:window {onkeydown} />

<div class="ratings" role="group" aria-label="How well did you know it?">
	{#each RATINGS as rating (rating.value)}
		{@const text = label(rating.key, immersion)}
		<button
			class="rating {rating.key}"
			type="button"
			{disabled}
			onclick={() => onrate(rating.value)}
		>
			<span class="name">{text.main}</span>
			<small>{formatInterval(intervals[String(rating.value)]) || text.small}</small>
			<kbd>{rating.value}</kbd>
		</button>
	{/each}
</div>

<style>
	.ratings {
		display: grid;
		grid-template-columns: repeat(4, minmax(0, 1fr));
		gap: 8px;
	}

	.rating {
		display: grid;
		gap: 1px;
		justify-items: center;
		align-content: center;
		min-height: 64px;
		padding: 8px 4px;
		border-radius: var(--radius-sm);
		border: 1px solid var(--line-strong);
		background: var(--card);
		font-weight: 700;
	}

	.name {
		font-size: 1.05rem;
	}

	small {
		font-size: 0.75rem;
		font-weight: 600;
		opacity: 0.85;
	}

	.again {
		border-color: var(--cinnabar);
		color: var(--cinnabar-deep);
	}

	.hard:hover:not(:disabled),
	.again:hover:not(:disabled) {
		background: var(--cinnabar-wash);
	}

	.good {
		background: var(--jade-fill);
		border-color: var(--jade-fill);
		color: var(--white);
	}

	.good:hover:not(:disabled) {
		background: var(--jade-fill-hover);
	}

	.easy {
		background: var(--solid);
		border-color: var(--solid);
		color: var(--on-solid);
	}

	.easy:hover:not(:disabled) {
		background: var(--solid-hover);
	}

	kbd {
		display: none;
	}

	@media (hover: hover) and (min-width: 760px) {
		kbd {
			display: inline-block;
			margin-top: 3px;
			padding: 0 5px;
			border: 1px solid currentColor;
			border-radius: 4px;
			font: 600 0.65rem/1.5 var(--font-body);
			opacity: 0.7;
		}
	}
</style>
