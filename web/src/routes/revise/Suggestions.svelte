<script lang="ts">
	import { onMount } from 'svelte';
	import { api, postJson } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import { written } from '$lib/script';
	import type { Suggestion } from '$lib/types';

	let items = $state<Suggestion[]>([]);
	let busy = $state<number | null>(null);
	let error = $state<string | null>(null);

	const STATUS = { approve: 'approved', skip: 'skipped', undo: 'suggested' } as const;

	async function decide(item: Suggestion, action: keyof typeof STATUS) {
		busy = item.id;
		error = null;
		try {
			await postJson(`/api/suggestions/${item.id}`, { action });
			item.status = STATUS[action];
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'That could not be saved.';
		} finally {
			busy = null;
		}
	}

	onMount(async () => {
		try {
			items = (await api<{ items: Suggestion[] }>('/api/suggestions')).items;
		} catch {
			// Suggestions need a connection. Without one this section stays out of the way.
		}
	});
</script>

{#if items.length}
	<section>
		<h2 class="section-title">New words from your chats</h2>
		<ul>
			{#each items as item (item.id)}
				<li class:settled={item.status !== 'suggested'}>
					<div class="word">
						<strong lang="zh" class="cjk">{written(item.word, appState.me?.settings.script)}</strong>
						<span>{item.word.pinyin}</span>
						<span class="muted">{item.word.meanings.slice(0, 2).join('; ')}</span>
						{#if item.context}<span class="context cjk" lang="zh">{item.context}</span>{/if}
					</div>
					<div class="choices">
						{#if item.status === 'suggested'}
							<button
								class="btn btn-ink btn-sm"
								type="button"
								disabled={busy === item.id}
								onclick={() => decide(item, 'approve')}>Learn</button
							>
							<button
								class="btn btn-quiet btn-sm"
								type="button"
								disabled={busy === item.id}
								onclick={() => decide(item, 'skip')}>Skip</button
							>
						{:else}
							<span class="small">{item.status === 'approved' ? 'Added' : 'Skipped'}</span>
							<button
								class="btn btn-quiet btn-sm"
								type="button"
								disabled={busy === item.id}
								onclick={() => decide(item, 'undo')}>Undo</button
							>
						{/if}
					</div>
				</li>
			{/each}
		</ul>
		{#if error}<p class="error-box" role="alert">{error}</p>{/if}
	</section>
{/if}

<style>
	ul {
		margin: 8px 0 0;
		padding: 0;
		list-style: none;
	}

	li {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		justify-content: space-between;
		gap: 8px 16px;
		padding: 12px 0;
		border-top: 1px solid var(--line);
	}

	.word {
		display: flex;
		flex: 1 1 220px;
		flex-wrap: wrap;
		align-items: baseline;
		gap: 2px 10px;
	}

	.word strong {
		font-size: 1.5rem;
	}

	.context {
		flex-basis: 100%;
		color: var(--ink-soft);
	}

	.settled .word {
		opacity: 0.6;
	}

	.choices {
		display: flex;
		align-items: center;
		gap: 6px;
	}
</style>
