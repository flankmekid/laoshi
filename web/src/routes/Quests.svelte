<script lang="ts">
	import { onMount } from 'svelte';
	import type { Progress, Quest } from '$lib/types';
	import Icon from '$lib/components/Icon.svelte';
	import RewardClaims from '$lib/components/RewardClaims.svelte';

	let { progress, onshop, onrefresh }: {
		progress: Progress;
		onshop: () => void;
		onrefresh: () => Promise<void>;
	} = $props();

	/** Where each quest is done. */
	const PLACES: Record<string, string> = {
		cards: '/revise',
		ink: '/ink',
		talk: '/chat',
		reuse: '/revise',
		retry: '/revise',
		days: '/learn',
		skills: '/revise',
		lesson: '/learn',
		subjects: '/chat'
	};

	let open = $state(false);
	let done = $derived(progress.daily.filter((quest) => quest.done).length);

	onMount(() => {
		open = matchMedia('(min-width: 1000px) and (min-height: 800px)').matches;
	});
</script>

{#snippet list(title: string, quests: Quest[])}
	<h3 class="small muted">{title}</h3>
	<ul>
		{#each quests as quest (quest.id)}
			<li>
				<a href={PLACES[quest.id]} class:done={quest.done}>
					<span>{quest.title}</span>
					<span class="small number">
						{#if quest.done}<Icon name="check" size={16} />{:else}{quest.progress} / {quest.goal}{/if}
					</span>
					<span class="small muted number">+{quest.coins}<span class="sr-only"> coins</span></span>
				</a>
			</li>
		{/each}
	</ul>
{/snippet}

<div class="row">
	<button class="btn coins" type="button" onclick={onshop}>
		<Icon name="coin" size={18} /> {progress.coins}<span class="sr-only"> coins.</span> Shop
	</button>
	<RewardClaims items={progress.achievements} {onrefresh} />
</div>
<details bind:open>
	<summary>
		<strong>Today’s quests</strong>
		<progress max={progress.daily.length} value={done} aria-label="Quests done today"></progress>
		<span class="small number">{done} / {progress.daily.length}</span>
	</summary>
	<div class="lists">
		{@render list('Today', progress.daily)}
		{@render list('This week', progress.weekly)}
	</div>
</details>

<style>
	.row {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 8px;
		margin-bottom: 8px;
	}

	.row > :global(.rewards) {
		margin: 0;
	}

	.coins {
		min-height: 44px;
		padding: 6px 14px;
		border: 1px solid var(--line);
		border-radius: 24px;
		background: var(--card-bright);
		color: var(--ink);
		font-size: var(--text-sm);
		box-shadow: var(--shadow);
	}

	details {
		margin-bottom: 8px;
		border: 1px solid var(--line);
		border-radius: var(--radius-sm);
		background: var(--card-bright);
		box-shadow: var(--shadow);
		font-size: var(--text-sm);
	}

	summary {
		display: flex;
		align-items: center;
		gap: 12px;
		min-height: 44px;
		padding: 0 14px;
		cursor: pointer;
		list-style: none;
	}

	summary::-webkit-details-marker {
		display: none;
	}

	summary strong {
		flex: none;
	}

	.lists {
		max-height: min(300px, 36dvh);
		overflow-y: auto;
		overscroll-behavior: contain;
		padding: 0 14px 8px;
	}

	/* Leaves room for the next step and the dock on a phone held sideways. */
	@media (orientation: landscape) and (max-height: 500px) {
		.row:has(+ details[open]) {
			display: none;
		}

		.lists {
			max-height: calc(100dvh - 270px);
		}
	}

	h3 {
		margin: 8px 0 0;
	}

	ul {
		margin: 0;
		padding: 0;
		list-style: none;
	}

	a {
		display: grid;
		grid-template-columns: minmax(0, 1fr) auto 3.5ch;
		align-items: center;
		gap: 12px;
		min-height: 44px;
		border-top: 1px solid var(--line);
		text-decoration: none;
	}

	a:hover span:first-child {
		text-decoration: underline;
	}

	.done {
		color: var(--jade-deep);
	}

	.number {
		font-variant-numeric: tabular-nums;
		text-align: right;
		white-space: nowrap;
	}
</style>
