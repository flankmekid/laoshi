<script lang="ts">
	import { goto } from '$app/navigation';
	import { postJson } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import type { Step } from '$lib/lesson';
	import { sync } from '$lib/offline/sync.svelte';
	import Lines from '$lib/components/Lines.svelte';

	let {
		lessonId,
		step,
		onfinish
	}: { lessonId: string; step: Extract<Step, { kind: 'roleplay' }>; onfinish: (right: boolean) => void } = $props();

	let turn = $state(0);
	/** The reply picked in each exchange. */
	let picked = $state<number[]>([]);
	let slips = 0;
	let starting = $state(false);
	let error = $state<string | null>(null);

	let current = $derived(step.exchanges[turn]);
	let reply = $derived(current?.replies[picked[turn]]);

	function pick(index: number) {
		picked[turn] = index;
		if (!current.replies[index].good) slips += 1;
		else if (turn === step.exchanges.length - 1) onfinish(slips === 0);
	}

	async function withTeacher() {
		starting = true;
		error = null;
		try {
			const { session } = await postJson<{ session: { id: string } }>('/api/chats/roleplay', {
				lesson_id: lessonId,
				topic: step.topic,
				category: step.category
			});
			await goto(`/chat/session/${session.id}`);
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'The scene could not start.';
			starting = false;
		}
	}
</script>

<div class="scene">
	<p>{step.setting}</p>
	{#each step.exchanges.slice(0, turn + 1) as exchange, index (index)}
		<div class="them"><Lines lines={[exchange.them]} /></div>
		{#if picked[index] !== undefined}
			<div class="you"><Lines lines={[exchange.replies[picked[index]]]} /></div>
		{/if}
	{/each}

	{#if current && !reply}
		<div class="replies">
			<p class="small muted">What do you say?</p>
			{#each current.replies as option, index (index)}
				<button type="button" lang="zh" onclick={() => pick(index)}>{option.zh}</button>
			{/each}
		</div>
	{:else if reply && !reply.good}
		<div role="status">
			<p>{reply.why}</p>
			<button class="btn btn-ghost btn-sm" type="button" onclick={() => (picked = picked.slice(0, turn))}>
				Try another answer
			</button>
		</div>
	{:else if turn < step.exchanges.length - 1}
		<button class="btn btn-primary" type="button" onclick={() => (turn += 1)}>Continue</button>
	{:else}
		<div class="live">
			<p>You got through it. You can also play this scene freely.</p>
			<button
				class="btn btn-ink"
				type="button"
				disabled={starting || !sync.online}
				onclick={withTeacher}
			>
				{starting ? 'Setting the scene' : `Play it with ${appState.me?.character.name ?? 'your teacher'}`}
			</button>
			{#if !sync.online}<p class="small muted">This needs a connection.</p>{/if}
			{#if error}<p class="error-box" role="alert">{error}</p>{/if}
		</div>
	{/if}
</div>

<style>
	.scene,
	.replies,
	.live {
		display: grid;
		gap: 12px;
		justify-items: start;
	}

	.them,
	.you {
		max-width: 88%;
		padding: 12px 16px;
		border-radius: var(--radius-lg);
		background: var(--card-bright);
		border: 1px solid var(--line);
	}

	.you {
		justify-self: end;
		background: var(--jade-wash);
	}

	.replies {
		justify-items: stretch;
		width: 100%;
	}

	.replies button {
		min-height: 54px;
		padding: 8px 16px;
		border: 1px solid var(--line-strong);
		border-radius: var(--radius-sm);
		background: var(--card);
		text-align: left;
		font-family: var(--font-cjk);
		font-size: 1.25rem;
	}
</style>
