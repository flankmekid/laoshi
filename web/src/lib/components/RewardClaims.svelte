<script lang="ts">
	import { Tween } from 'svelte/motion';
	import { postJson } from '$lib/api';
	import { audioPlayer } from '$lib/audio.svelte';
	import { sync } from '$lib/offline/sync.svelte';
	import type { Quest } from '$lib/types';
	import Icon from './Icon.svelte';

	let { items, onrefresh }: { items: Quest[]; onrefresh: () => Promise<void> } = $props();
	let sheet: HTMLDialogElement;
	let pending = $state<string | null>(null);
	let receipt = $state<{ coins: number; xp: number; total: number } | null>(null);
	let notice = $state('');
	const balance = new Tween(0, { duration: 900 });
	let error = $state('');
	let paid = $state<string[]>([]);
	let ready = $derived(items.filter((q) => q.done && q.claimed === false && !paid.includes(q.id)));

	function celebrate(claimed: string[], total: number) {
		const won = items.filter((item) => claimed.includes(item.id));
		const coins = won.reduce((sum, item) => sum + item.coins, 0);
		receipt = { coins, xp: won.reduce((sum, item) => sum + item.xp, 0), total };
		const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
		void balance.set(total - coins, { duration: 0 });
		void balance.set(total, still ? { duration: 0 } : undefined);
		audioPlayer.cue(coins ? 'coins' : 'finish');
	}

	async function claim(target: string) {
		if (!sync.online || pending) return;
		pending = target;
		error = '';
		notice = '';
		try {
			const result = await postJson<{ claimed: string[]; coins: number }>(
				`/api/achievements/${target}/claim`
			);
			if (result.claimed.length) celebrate(result.claimed, result.coins);
			else notice = 'No new rewards to collect.';
			paid = [...paid, ...result.claimed];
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
		onclick={() => { error = ''; notice = ''; receipt = null; sheet.showModal(); }}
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
	{#if receipt}
		{#key receipt}
			<div class="won">
				<div class="burst" aria-hidden="true">
					{#each Array(12) as _, i}
						<i style:--angle={`${i * 30}deg`} style:--reach={`${72 + (i % 3) * 24}px`}></i>
					{/each}
					<span class="medal"><Icon name="coin" size={44} /></span>
				</div>
				<strong class="amount">+{receipt.coins} coins</strong>
				{#if receipt.xp}<span class="small">+{receipt.xp} XP</span>{/if}
				<span class="muted total" aria-hidden="true">{Math.round(balance.current)} coins</span>
			</div>
		{/key}
	{/if}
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
	<p role="status" class:sr-only={!!receipt}>
		{receipt ? `Reward collected. You now have ${receipt.total} coins.` : notice}
	</p>
	<a href="/progress#achievements" onclick={() => sheet.close()}>See all achievements</a>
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
	.won {
		display: grid;
		justify-items: center;
		padding: 34px 0 22px;
	}
	.burst {
		position: relative;
		display: grid;
		place-items: center;
		margin-bottom: 18px;
	}
	.burst i {
		position: absolute;
		width: 15px;
		height: 15px;
		border-radius: 50%;
		background: var(--amber);
		opacity: 0;
		animation: scatter 800ms cubic-bezier(0.15, 0.7, 0.3, 1) both;
	}
	.burst i:nth-child(3n) { background: var(--cinnabar); }
	.medal {
		display: grid;
		place-items: center;
		width: 76px;
		height: 76px;
		border-radius: 50%;
		background: var(--amber);
		color: #3b2a12;
		animation: land 620ms cubic-bezier(0.2, 1.5, 0.4, 1) both;
	}
	.amount {
		font-family: var(--font-display);
		font-size: var(--text-2xl);
		line-height: 1.2;
	}
	.total { font-variant-numeric: tabular-nums; }
	@keyframes land {
		from { transform: translateY(-40px) rotateY(540deg) scale(0.3); opacity: 0; }
	}
	@keyframes scatter {
		0% { transform: rotate(var(--angle)) translateX(20px) scale(1); opacity: 0; }
		20%, 60% { opacity: 1; }
		100% { transform: rotate(var(--angle)) translateX(var(--reach)) scale(0.4); opacity: 0; }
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
