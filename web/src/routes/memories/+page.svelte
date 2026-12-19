<script lang="ts">
	import { onMount } from 'svelte';
	import { api, patchJson } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import { shortDate } from '$lib/format';
	import ConfirmDialog from '$lib/components/ConfirmDialog.svelte';
	import Icon from '$lib/components/Icon.svelte';

	interface Memory {
		id: number;
		kind: string;
		content: string;
		status: 'active' | 'pending';
		attribution: 'learner' | 'edited' | 'legacy';
		session_id: string | null;
		source_text: string | null;
		created_at: string;
	}

	const ORIGIN = {
		learner: 'From your own words',
		edited: 'Edited by you',
		legacy: 'From before this version, so check that it is about you'
	};

	let memories = $state.raw<Memory[]>([]);
	let loading = $state(true);
	let error = $state<string | null>(null);
	let editing = $state<{ id: number; content: string } | null>(null);
	let busy = $state(false);
	let clearing = $state(false);

	let name = $derived(appState.me?.character.name ?? 'laoshi');
	let pending = $derived(memories.filter((memory) => memory.status === 'pending'));
	let active = $derived(memories.filter((memory) => memory.status === 'active'));

	async function load() {
		memories = (await api<{ memories: Memory[] }>('/api/memories')).memories;
	}

	async function change(action: () => Promise<unknown>) {
		busy = true;
		error = null;
		try {
			await action();
			await load();
			editing = null;
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'That could not be saved.';
		} finally {
			busy = false;
			loading = false;
			clearing = false;
		}
	}

	const forget = (id: number) => change(() => api(`/api/memories/${id}`, { method: 'DELETE' }));

	onMount(() => void change(async () => {}));
</script>

<svelte:head>
	<title>Memories · laoshi</title>
</svelte:head>

{#snippet row(memory: Memory)}
	<li>
		{#if editing?.id === memory.id}
			<form
				onsubmit={(event) => {
					event.preventDefault();
					const content = editing!.content.trim();
					if (content) void change(() => patchJson(`/api/memories/${memory.id}`, { content }));
				}}
			>
				<textarea
					class="textarea"
					maxlength="2000"
					aria-label="What to remember"
					bind:value={editing.content}
				></textarea>
				<div class="row">
					<button class="btn btn-primary btn-sm" type="submit" disabled={busy}>Save</button>
					<button class="btn btn-quiet btn-sm" type="button" onclick={() => (editing = null)}>
						Cancel
					</button>
				</div>
			</form>
		{:else}
			<div>
				<p>{memory.content}</p>
				{#if memory.source_text}<p class="small source">“{memory.source_text}”</p>{/if}
				<p class="small muted">
					{ORIGIN[memory.attribution]}, {shortDate(memory.created_at)}
					{#if memory.session_id}
						· <a href={`/chat/session/${memory.session_id}`}>open the chat</a>
					{/if}
				</p>
			</div>
			<div class="tools">
				{#if memory.status === 'pending'}
					<button
						class="btn btn-ink btn-sm"
						type="button"
						disabled={busy}
						onclick={() => change(() => patchJson(`/api/memories/${memory.id}`, { approve: true }))}
						>Remember</button
					>
					<button
						class="btn btn-quiet btn-sm"
						type="button"
						disabled={busy}
						onclick={() => forget(memory.id)}>Don't</button
					>
				{:else}
					<button
						class="btn btn-quiet btn-icon"
						type="button"
						aria-label="Edit"
						onclick={() => (editing = { id: memory.id, content: memory.content })}
					>
						<Icon name="pencil" size={19} />
					</button>
					<button
						class="btn btn-quiet btn-icon"
						type="button"
						aria-label="Forget"
						disabled={busy}
						onclick={() => forget(memory.id)}
					>
						<Icon name="trash" size={19} />
					</button>
				{/if}
			</div>
		{/if}
	</li>
{/snippet}

<main class="page memories">
	<header>
		<h1 class="page-title">What {name} remembers</h1>
		<p class="page-sub">
			{name} uses these in every chat. You can correct or remove anything, and
			<a href="/customize">turn memory off</a> completely.
		</p>
	</header>
	{#if error}<p class="error-box" role="alert">{error}</p>{/if}

	{#if loading}
		<div class="skeleton" style="height: 200px"></div>
	{:else if !memories.length && !error}
		<div class="empty-state">
			<strong>Nothing yet</strong>
			<p>Facts you mention about yourself in chats appear here.</p>
		</div>
	{/if}
	{#if pending.length}
		<section>
			<h2 class="section-title">Is it all right to remember this?</h2>
			<p class="muted small">
				These are personal, so {name} does not use them unless you agree.
			</p>
			<ul>
				{#each pending as memory (memory.id)}{@render row(memory)}{/each}
			</ul>
		</section>
	{/if}
	{#if active.length}
		<ul>
			{#each active as memory (memory.id)}{@render row(memory)}{/each}
		</ul>
		<button class="btn btn-danger clear" type="button" onclick={() => (clearing = true)}>
			Forget everything
		</button>
	{/if}
</main>

{#if clearing}
	<ConfirmDialog
		title="Forget everything?"
		message={`${name} will no longer know any of this. Your chats and cards stay.`}
		confirmLabel="Forget everything"
		danger
		{busy}
		onconfirm={() => change(() => api('/api/memories', { method: 'DELETE' }))}
		oncancel={() => (clearing = false)}
	/>
{/if}

<style>
	.memories {
		display: grid;
		gap: 22px;
		max-width: 760px;
	}

	ul {
		margin: 0;
		padding: 0;
		list-style: none;
	}

	li {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 14px;
		padding: 14px 0;
		border-top: 1px solid var(--line);
	}

	.source {
		color: var(--ink-soft);
	}

	.tools {
		display: flex;
		flex: none;
	}

	form {
		display: grid;
		flex: 1;
		gap: 8px;
	}

	.clear {
		justify-self: start;
	}
</style>
