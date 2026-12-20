<script lang="ts">
	import { postJson } from '$lib/api';
	import { sync } from '$lib/offline/sync.svelte';
	import type { Quest } from '$lib/types';
	import Icon from './Icon.svelte';

	let { items, onrefresh }: { items: Quest[]; onrefresh: () => Promise<void> } = $props();
	let sheet: HTMLDialogElement;
	let pending = $state<string | null>(null);
	let receipt = $state('');
	let error = $state('');
	let paid = $state<string[]>([]);
	let ready = $derived(items.filter((q) => q.done && q.claimed === false && !paid.includes(q.id)));

	async function claim(target: string) {
		if (!sync.online || pending) return;
		pending = target;
		error = '';
		try {
			const result = await postJson<{ claimed: string[]; coins: number }>(
				`/api/achievements/${target}/claim`
			);
			paid = [...paid, ...result.claimed];
			receipt = result.claimed.length
				? `Reward collected. You now have ${result.coins} coins.`
				: 'No new rewards to collect.';
			await onrefresh();
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'Could not collect this reward. Try again.';
		} finally {
			pending = null;
		}
	}
</script>

{#if ready.length}
	<button
		class="btn rewards"
		type="button"
		aria-haspopup="dialog"
		onclick={() => { error = ''; receipt = ''; sheet.showModal(); }}
	>
		<Icon name="coin" size={18} />
		{ready.length} {ready.length === 1 ? 'reward' : 'rewards'} ready
	</button>
{/if}

<dialog bind:this={sheet} aria-label="Achievement rewards">
	<header>
		<h2 class="section-title">Achievements</h2>
		<button class="btn btn-quiet btn-icon" type="button" aria-label="Close" onclick={() => sheet.close()}>
			<Icon name="x" size={20} />
		</button>
	</header>
	{#each ready as quest (quest.id)}
		<div class="reward">
			<div>
				<strong>{quest.title}</strong>
				<p class="small muted">{quest.xp} XP · {quest.coins} coins</p>
			</div>
			<button
				class="btn btn-ghost btn-sm"
				type="button"
				aria-label={`Claim ${quest.title}`}
				disabled={!!pending || !sync.online}
				onclick={() => claim(quest.id)}
			>{pending === quest.id ? 'Claiming…' : 'Claim'}</button>
		</div>
	{/each}
	{#if ready.length > 1}
		<button class="btn btn-primary" type="button" disabled={!!pending || !sync.online}
			onclick={() => claim('all')}>{pending === 'all' ? 'Claiming…' : 'Claim all'}</button>
	{/if}
	{#if !sync.online}<p class="small muted">Connect to collect your rewards.</p>{/if}
	{#if error}<p class="error-box" role="alert">{error}</p>{/if}
	<p role="status">{receipt}</p>
	<a href="/progress#achievements" onclick={() => sheet.close()}>See all achievements and shop</a>
</dialog>

<style>
	.rewards {
		display: flex;
		width: fit-content;
		margin: 0 0 8px auto;
		min-height: 44px;
		padding: 6px 14px;
		border: 1px solid var(--line);
		border-radius: 24px;
		background: var(--card-bright);
		color: var(--jade-deep);
		font-size: var(--text-sm);
		box-shadow: var(--shadow);
	}
	dialog {
		color: var(--ink);
		background: var(--card-bright);
		width: min(440px, calc(100% - 24px));
		max-height: 82dvh;
		margin: auto;
		padding: 16px 20px 24px;
		border: 1px solid var(--line);
		border-radius: var(--radius-lg);
		overscroll-behavior: contain;
	}
	dialog::backdrop { background: rgb(20 16 12 / 50%); }
	header, .reward {
		display: flex;
		justify-content: space-between;
		align-items: center;
		gap: 12px;
	}
	.reward { padding: 14px 0; border-top: 1px solid var(--line); }
	.btn-primary { width: 100%; }
	[role="status"]:not(:empty), a { display: block; margin-top: 12px; }
	@media (max-width: 560px) {
		dialog {
			margin-bottom: 0;
			width: 100%;
			max-width: 100%;
			border-radius: var(--radius-lg) var(--radius-lg) 0 0;
			padding-bottom: calc(20px + env(safe-area-inset-bottom));
		}
	}
</style>
