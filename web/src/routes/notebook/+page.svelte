<script lang="ts">
	import { api, patchJson } from '$lib/api';
	import { sync } from '$lib/offline/sync.svelte';
	import type { NoteKind } from '$lib/offline/events';
	import { hanziIn } from '$lib/ink/strokes';
	import { wordPopup } from '$lib/wordpopup.svelte';
	import ConfirmDialog from '$lib/components/ConfirmDialog.svelte';
	import Icon from '$lib/components/Icon.svelte';
	import SpeakButton from '$lib/components/SpeakButton.svelte';

	interface Entry {
		id: string;
		kind: NoteKind;
		title: string;
		body: string;
		word_id: number | null;
		data: { pinyin?: string; context?: string; reading?: string };
		created_at: string;
	}

	const KINDS: { kind: NoteKind; name: string }[] = [
		{ kind: 'word', name: 'Words' },
		{ kind: 'sentence', name: 'Sentences' },
		{ kind: 'song', name: 'Songs' },
		{ kind: 'reading', name: 'Texts' },
		{ kind: 'note', name: 'Notes' }
	];
	const TITLES: Partial<Record<NoteKind, string>> = {
		sentence: 'Sentence',
		song: 'Song title and singer',
		note: 'Title'
	};
	const BODIES: Partial<Record<NoteKind, string>> = {
		sentence: 'What it means, or where you found it',
		song: 'Lines you want to learn',
		note: 'Note'
	};

	let kind = $state<NoteKind | null>(null);
	let query = $state('');
	let entries = $state<Entry[]>([]);
	let loading = $state(true);
	let error = $state<string | null>(null);
	let saved = $state(false);
	let version = $state(0);
	/** The entry being written. Without an id it is new. */
	let draft = $state<{ id?: string; kind: NoteKind; title: string; body: string } | null>(null);
	let saving = $state(false);
	let removing = $state<Entry | null>(null);

	$effect(() => {
		const parameters = new URLSearchParams();
		if (kind) parameters.set('kind', kind);
		if (query.trim()) parameters.set('q', query.trim());
		version;
		let stale = false;
		const timer = setTimeout(
			async () => {
				try {
					const path = parameters.size ? `/api/notebook?${parameters}` : '/api/notebook';
					const answer = await sync.read<{ entries: Entry[] }>(path);
					if (stale) return;
					entries = answer.data.entries;
					saved = answer.saved;
					error = null;
				} catch (cause) {
					if (!stale) error = cause instanceof Error ? cause.message : 'Your Notebook did not load.';
				} finally {
					if (!stale) loading = false;
				}
			},
			query ? 250 : 0
		);
		return () => {
			stale = true;
			clearTimeout(timer);
		};
	});

	async function save(event: SubmitEvent) {
		event.preventDefault();
		if (!draft?.title.trim() || saving) return;
		saving = true;
		error = null;
		const { id, ...entry } = $state.snapshot(draft);
		try {
			if (id) await patchJson(`/api/notebook/${id}`, { title: entry.title, body: entry.body });
			else await sync.record({ notebook: entry });
			draft = null;
			version += 1;
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'That could not be saved.';
		} finally {
			saving = false;
		}
	}

	async function remove() {
		if (!removing) return;
		saving = true;
		try {
			await api(`/api/notebook/${removing.id}`, { method: 'DELETE' });
			entries = entries.filter((entry) => entry.id !== removing?.id);
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'That could not be deleted.';
		} finally {
			removing = null;
			saving = false;
		}
	}

	function openWord(entry: Entry) {
		wordPopup.show({
			text: entry.title,
			lang: 'zh',
			word_id: entry.word_id,
			pinyin: entry.data.pinyin,
			meanings: entry.body ? entry.body.split('; ') : []
		});
	}
</script>

<svelte:head>
	<title>Notebook · laoshi</title>
</svelte:head>

<main class="page notebook">
	<header>
		<h1 class="page-title">Notebook</h1>
		<button
			class="btn btn-primary"
			type="button"
			onclick={() => (draft = { kind: kind && TITLES[kind] ? kind : 'note', title: '', body: '' })}
		>
			<Icon name="plus" size={19} /> Write
		</button>
	</header>

	<div class="filters">
		<div class="kinds" role="group" aria-label="Show">
			<button type="button" aria-pressed={kind === null} onclick={() => (kind = null)}>All</button>
			{#each KINDS as item (item.kind)}
				<button
					type="button"
					aria-pressed={kind === item.kind}
					onclick={() => (kind = item.kind)}>{item.name}</button
				>
			{/each}
		</div>
		<input
			class="input"
			type="search"
			placeholder="Search"
			aria-label="Search the Notebook"
			bind:value={query}
		/>
	</div>

	{#if draft}
		<form class="panel" onsubmit={save}>
			{#if !draft.id}
				<label class="sr-only" for="draft-kind">Kind</label>
				<select id="draft-kind" class="select" bind:value={draft.kind}>
					{#each KINDS.filter((item) => TITLES[item.kind]) as item (item.kind)}
						<option value={item.kind}>{item.name}</option>
					{/each}
				</select>
			{/if}
			<input
				class="input"
				maxlength="200"
				required
				aria-label={TITLES[draft.kind] ?? 'Title'}
				placeholder={TITLES[draft.kind] ?? 'Title'}
				bind:value={draft.title}
			/>
			<textarea
				class="textarea"
				maxlength="20000"
				aria-label={BODIES[draft.kind] ?? 'Note'}
				placeholder={BODIES[draft.kind] ?? 'Note'}
				bind:value={draft.body}
			></textarea>
			<div class="row">
				<button class="btn btn-primary" type="submit" disabled={saving}>Save</button>
				<button class="btn btn-quiet" type="button" onclick={() => (draft = null)}>Cancel</button>
			</div>
		</form>
	{/if}

	{#if error}<p class="error-box" role="alert">{error}</p>{/if}
	{#if saved}<p class="muted small">Showing what was saved on this device.</p>{/if}

	{#if loading}
		<div class="skeleton" style="height: 220px"></div>
	{:else if !entries.length && !error}
		<div class="empty-state">
			<strong>{query || kind ? 'Nothing here' : 'An empty page'}</strong>
			<p>Save words and sentences from chats and texts, or write your own.</p>
		</div>
	{:else}
		<ul>
			{#each entries as entry (entry.id)}
				<li>
					<div class="entry">
						{#if entry.kind === 'word'}
							<button class="title link" type="button" lang="zh" onclick={() => openWord(entry)}>
								{entry.title}
							</button>
						{:else if entry.kind === 'reading' && entry.data.reading}
							<a class="title" lang="zh" href={`/learn/read/${entry.data.reading}`}>{entry.title}</a>
						{:else}
							<strong class="title" lang={hanziIn(entry.title).length ? 'zh' : undefined}>
								{entry.title}
							</strong>
						{/if}
						{#if entry.data.pinyin}<span>{entry.data.pinyin}</span>{/if}
						{#if entry.body}<p class="body">{entry.body}</p>{/if}
						{#if entry.data.context}
							<p class="muted cjk" lang="zh">{entry.data.context}</p>
						{/if}
					</div>
					<div class="tools">
						{#if hanziIn(entry.title).length}
							<SpeakButton text={entry.title} name={`Hear ${entry.title}`} />
							<a
								class="btn btn-quiet btn-icon"
								href={`/ink?text=${encodeURIComponent(entry.title.slice(0, 40))}`}
								aria-label={`Write ${entry.title}`}><Icon name="brush" size={19} /></a
							>
						{/if}
						{#if entry.kind !== 'word' && entry.kind !== 'reading'}
							{#if hanziIn(entry.title + entry.body).length}
								<a
									class="btn btn-quiet btn-icon"
									href={`/learn/sentence?text=${encodeURIComponent((entry.kind === 'sentence' ? entry.title : entry.body).slice(0, 500))}`}
									aria-label="Split into words"><Icon name="search" size={19} /></a
								>
							{/if}
							<button
								class="btn btn-quiet btn-icon"
								type="button"
								aria-label="Edit"
								onclick={() => {
									const { id, kind, title, body } = entry;
									draft = { id, kind, title, body };
									scrollTo({ top: 0 });
								}}><Icon name="note" size={19} /></button
							>
						{/if}
						<button
							class="btn btn-quiet btn-icon"
							type="button"
							aria-label="Delete"
							onclick={() => (removing = entry)}><Icon name="trash" size={19} /></button
						>
					</div>
				</li>
			{/each}
		</ul>
	{/if}
</main>

{#if removing}
	<ConfirmDialog
		title="Delete this entry?"
		message={removing.title}
		confirmLabel="Delete"
		danger
		busy={saving}
		onconfirm={remove}
		oncancel={() => (removing = null)}
	/>
{/if}

<style>
	.notebook {
		display: grid;
		grid-template-columns: minmax(0, 1fr);
		gap: 18px;
		max-width: 820px;
	}

	header {
		display: flex;
		flex-wrap: wrap;
		gap: 8px;
		align-items: center;
		justify-content: space-between;
	}

	.filters {
		display: grid;
		grid-template-columns: minmax(0, 1fr);
		gap: 10px;
	}

	.kinds {
		display: flex;
		flex-wrap: wrap;
		gap: 4px;
	}

	.kinds button {
		flex: none;
		min-height: 44px;
		padding: 0 14px;
		border: 0;
		border-bottom: 2px solid transparent;
		background: none;
		color: var(--muted);
		font-weight: 600;
	}

	.kinds button[aria-pressed='true'] {
		border-color: var(--cinnabar);
		color: var(--ink);
	}

	@media (max-width: 520px) {
		.notebook {
			gap: 12px;
		}

		.kinds {
			display: grid;
			grid-template-columns: repeat(3, minmax(0, 1fr));
			gap: 0 4px;
		}

		.kinds button {
			padding: 0;
			font-size: var(--text-sm);
		}

		.kinds button[aria-pressed='true'] {
			background: color-mix(in srgb, var(--cinnabar) 8%, transparent);
			border-radius: var(--radius-sm) var(--radius-sm) 0 0;
		}
	}

	form {
		display: grid;
		gap: 12px;
	}

	ul {
		margin: 0;
		padding: 0;
		list-style: none;
	}

	li {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		justify-content: space-between;
		gap: 6px 16px;
		padding: 14px 0;
		border-top: 1px solid var(--line);
	}

	.entry {
		flex: 1 1 260px;
		min-width: 0;
	}

	.title {
		margin-right: 8px;
		font-size: 1.2rem;
		font-weight: 600;
	}

	.title:lang(zh) {
		font-family: var(--font-cjk);
		font-size: 1.4rem;
	}

	.link {
		min-height: 44px;
		padding: 0;
		border: 0;
		background: none;
	}

	.link:hover {
		text-decoration: underline;
	}

	.body {
		white-space: pre-line;
		overflow-wrap: anywhere;
	}

	.tools {
		display: flex;
		margin-left: auto;
	}
</style>
