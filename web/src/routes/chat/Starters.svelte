<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { ApiError, postJson } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import { sync } from '$lib/offline/sync.svelte';
	import Icon from '$lib/components/Icon.svelte';

	type Starter = { id: string; subject: string; zh: string; en: string; reply: string };
	type Topic = { subject: string; label: string; hanzi: string; group: string; starts: Starter[] };
	let { browse = false }: { browse?: boolean } = $props();

	let topics = $state.raw<Topic[]>([]);
	let items = $state.raw<Starter[]>([]);
	let hidden = $state<string[]>([]);
	let recent: string[] = [];
	let loading = $state(false);
	let opening = $state('');
	let error = $state('');
	let practice = $state.raw<Starter | null>(null);
	// Keep unsent replies while moving between exercises on this page.
	let drafts = $state<Record<string, string>>({});
	let alive = true;
	const name = $derived(appState.me?.character.name ?? 'Yue');
	const level = $derived(Math.max(1, appState.me?.estimate.level ?? 1, appState.me?.settings.placement_band ?? 0));
	const groups = $derived([...new Set(topics.map((topic) => topic.group))]);

	onMount(() => {
		void load();
		return () => { alive = false; };
	});

	async function load() {
		try {
			const [{ data }, preferences, shown] = await Promise.all([
				sync.read<{ topics: Topic[] }>('/api/starters/catalog'),
				sync.recall<string[]>('starters:hidden'),
				appState.me?.settings.memory_enabled ? sync.recall<string[]>('starters:recent') : undefined
			]);
			if (!alive) return;
			topics = data.topics;
			hidden = preferences ?? [];
			recent = shown ?? [];
			if (!browse) await rotate(false);
		} catch {
			if (browse) error = 'Connect once to download the conversation topics.';
		}
	}

	function toggle(subject: string) {
		hidden = hidden.includes(subject) ? hidden.filter((key) => key !== subject) : [...hidden, subject];
		void sync.remember('starters:hidden', [...hidden]).catch(() => {});
	}

	async function rotate(refresh: boolean) {
		if (loading || opening) return;
		loading = true;
		error = '';
		let next: Starter[];
		try {
			if (!sync.online) throw new Error();
			const data = await postJson<{ items: Starter[] }>('/api/starters/suggest', { hidden, recent, refresh });
			next = data.items;
		} catch {
			next = topics.filter((topic) => !hidden.includes(topic.subject))
				.sort((a, b) => recent.lastIndexOf(a.subject) - recent.lastIndexOf(b.subject))
				.slice(0, 3).map((topic) => topic.starts[Math.min(2, Math.floor((level - 1) / 2))]);
		} finally {
			loading = false;
		}
		if (!alive) return;
		items = next;
		recent = [...recent, ...next.map((q) => q.subject)].slice(-12);
		// Only public subject keys, never generated or personal text.
		void sync.remember('starters:recent', appState.me?.settings.memory_enabled ? recent : []).catch(() => {});
	}

	let dialog = $state<HTMLDialogElement>();
	async function open(item: Starter) {
		if (opening || loading) return;
		opening = item.id;
		error = '';
		try {
			if (!sync.online) throw new Error();
			const session = await postJson<{ id: string }>('/api/starters/open', { id: item.id });
			if (alive) await goto('/chat/session/' + session.id);
		} catch (cause) {
			if (!alive) return;
			if (cause instanceof ApiError && cause.status === 409) {
				error = cause.message;
				return;
			}
			practice = item;
			dialog?.showModal();
		} finally {
			opening = '';
		}
	}
</script>

{#snippet question(item: Starter, showBoth: boolean)}
	<button class="question" type="button" disabled={!!opening || loading} onclick={() => open(item)}>
		<span>
			{#if showBoth || level >= 3}<span lang="zh">{item.zh}</span>{/if}
			{#if showBoth || level < 3}<span class:hint={showBoth}>{item.en}</span>{/if}
		</span>
		{#if opening === item.id}<span class="spinner"></span>{:else}<Icon name="chevron-right" size={16} />{/if}
	</button>
{/snippet}

{#if error}<p role="alert" class="error-box">{error}</p>{/if}
{#if browse}
	<p class="muted small">Pick a question to hear from {name}. Hide a subject to leave it out of suggestions on this device.</p>
	{#each groups as group}
		<section>
			<h2 class="section-title">{group}</h2>
			{#each topics.filter((topic) => topic.group === group) as topic (topic.subject)}
				<details>
					<summary>
						<span lang="zh">{topic.hanzi}</span> {topic.label}
						{#if hidden.includes(topic.subject)}<span class="muted small">Hidden</span>{/if}
					</summary>
					{#each topic.starts as item (item.id)}{@render question(item, true)}{/each}
					<button class="btn btn-quiet btn-sm" type="button" onclick={() => toggle(topic.subject)}>
						{hidden.includes(topic.subject) ? 'Show in suggestions' : 'Hide from suggestions'}
					</button>
				</details>
			{/each}
		</section>
	{/each}
{:else if topics.length}
	<section class="suggestions" aria-label="Conversation starters" aria-busy={loading}>
		<header>
			<a href="/chat/topic?browse">All topics</a>
			<button class="btn btn-quiet btn-sm" disabled={loading || !!opening || !items.length}
				type="button" onclick={() => rotate(true)}>
				<Icon name="revise" size={16} /> {loading ? 'Finding ideas…' : 'More ideas'}
			</button>
		</header>
		{#each items as item (item.id)}{@render question(item, false)}{/each}
		{#if !items.length && !loading}<p class="muted small">All subjects hidden. Restore them in All topics.</p>{/if}
	</section>
{/if}

<dialog bind:this={dialog} aria-labelledby="practice-title">
	{#if practice}
		<h2 id="practice-title" class="section-title">Try a reply</h2>
		<p class="muted small">Live chat is unavailable. Practise here without sending.</p>
		<p lang="zh">{practice.zh}</p>
		<p>{practice.en}</p>
		<textarea class="input" rows="2" aria-label="Your practice reply"
			value={drafts[practice.id] ?? ''}
			oninput={(event) => { if (practice) drafts[practice.id] = event.currentTarget.value; }}></textarea>
		{#key practice.id}
			<details><summary>One possible reply</summary><p lang="zh">{practice.reply}</p></details>
		{/key}
		<button class="btn btn-primary" type="button" onclick={() => dialog?.close()}>Close</button>
	{/if}
</dialog>

<style>
	section { margin-top: 20px; }
	.suggestions { margin-top: 0; border-top: 1px solid var(--line); }
	header, .question {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 8px;
	}
	header { font-size: var(--text-sm); font-weight: 700; }
	.question {
		width: 100%;
		min-height: 44px;
		padding: 8px 0;
		text-align: left;
		line-height: 1.35;
		border: 0;
		border-top: 1px solid var(--line);
		background: none;
	}
	.question:hover:not(:disabled), summary:hover { color: var(--cinnabar-deep); }
	.question > span:first-child { flex: 1; display: grid; gap: 2px; overflow-wrap: anywhere; }
	.suggestions .question { font-size: var(--text-sm); }
	details { border-bottom: 1px solid var(--line); }
	summary { font-weight: 700; min-height: 48px; padding: 12px 0; cursor: pointer; }
	summary span { margin-inline: 8px; color: var(--cinnabar-deep); }
	dialog {
		width: min(440px, calc(100vw - 32px));
		padding: 20px;
		background: var(--card-bright);
		color: var(--ink);
		border: 1px solid var(--line);
		border-radius: var(--radius-lg);
	}
	dialog[open] { display: grid; gap: 10px; }
	dialog::backdrop { background: var(--overlay); }
</style>
