<script lang="ts">
	import { api, postJson, ApiError } from '$lib/api';
	import type { ExtractedWord } from '$lib/types';
	import Icon from '$lib/components/Icon.svelte';

	let file = $state<File | null>(null);
	let processing = $state(false);
	let adding = $state(false);
	let extractingError = $state<string | null>(null);
	let addingError = $state<string | null>(null);
	let addMessage = $state<string | null>(null);
	let result = $state<{ pages_processed: number; words: ExtractedWord[] } | null>(null);
	let selected = $state<Set<number>>(new Set());

	let allSelected = $derived(
		result ? result.words.length > 0 && selected.size === result.words.length : false
	);

	function chooseFile(event: Event) {
		const input = event.currentTarget as HTMLInputElement;
		const chosen = input.files?.[0] ?? null;
		result = null;
		selected = new Set();
		addingError = null;
		addMessage = null;
		extractingError = null;
		if (chosen && chosen.size > 20 * 1024 * 1024) {
			file = null;
			extractingError = 'That PDF is larger than 20 MB.';
			input.value = '';
			return;
		}
		file = chosen;
	}

	async function extract() {
		if (!file || processing) return;
		processing = true;
		extractingError = null;
		addingError = null;
		addMessage = null;
		result = null;
		selected = new Set();
		try {
			const form = new FormData();
			form.append('file', file);
			const data = await api<{ pages_processed: number; words: ExtractedWord[] }>(
				'/api/pdf/extract',
				{ method: 'POST', body: form }
			);
			result = data;
			selected = new Set(data.words.map((_, index) => index));
		} catch (cause) {
			extractingError =
				cause instanceof ApiError ? cause.message : 'Could not read that PDF.';
		} finally {
			processing = false;
		}
	}

	function toggle(index: number, checked: boolean) {
		const next = new Set(selected);
		if (checked) next.add(index);
		else next.delete(index);
		selected = next;
	}

	function toggleAll() {
		if (!result) return;
		if (allSelected) selected = new Set();
		else selected = new Set(result.words.map((_, index) => index));
	}

	async function addSelected() {
		if (!result || !selected.size || adding) return;
		adding = true;
		addingError = null;
		addMessage = null;
		const items = [...selected]
			.sort((a, b) => a - b)
			.map((index) => {
				const word = result!.words[index];
				if (word.word_id) return { word_id: word.word_id };
				const meanings =
					word.meanings?.length ? word.meanings : word.english ? [word.english] : [];
				return { hanzi: word.hanzi, pinyin: word.pinyin, meanings };
			});
		try {
			const response = await postJson<{ added: number }>('/api/words/deck', {
				items,
				added_from: 'pdf'
			});
			addMessage = `Added ${response.added} word${response.added === 1 ? '' : 's'} to your deck.`;
		} catch (cause) {
			addingError = cause instanceof ApiError ? cause.message : 'Could not add those words.';
		} finally {
			adding = false;
		}
	}
</script>

<svelte:head>
	<title>Import a PDF · laoshi</title>
</svelte:head>

<main class="page import-page">
	<a class="back-link" href="/study"><Icon name="arrow-left" size={18} /> Study</a>
	<header class="page-head">
		<div>
			<p class="page-kicker">From your desk</p>
			<h1 class="page-title">Turn a textbook page into cards.</h1>
			<p class="page-sub">
				Upload a PDF page. Qwen vision reads the page and returns the useful Mandarin words,
				their pinyin and short glosses. Pick the ones you want, then add them to your deck.
			</p>
		</div>
	</header>

	<section class="import-card card">
		<label class="dropzone" for="pdf-file">
			<span class="drop-icon"><Icon name="upload" size={28} /></span>
			<span class="drop-title">{file ? file.name : 'Choose a PDF page'}</span>
			<span class="drop-hint">
				{file
					? `${(file.size / 1024 / 1024).toFixed(2)} MB · tap to choose a different file`
					: 'Up to 3 pages per upload · maximum 20 MB'}
			</span>
			<input
				id="pdf-file"
				class="sr-only"
				type="file"
				accept="application/pdf,.pdf"
				onchange={chooseFile}
				disabled={processing}
			/>
		</label>

		<div class="import-actions">
			<button class="btn btn-primary" type="button" onclick={extract} disabled={!file || processing}>
				{processing ? 'Reading the page…' : 'Extract words'}
				{#if !processing}<Icon name="spark" size={18} />{/if}
			</button>
			<p class="muted tiny">
				Only the page image goes to Qwen. Your other study data stays in your Supabase project.
			</p>
		</div>

		{#if processing}
			<div class="extracting" aria-busy="true">
				<span class="spinner"></span>
				<span>Rendering the page and reading the vocabulary…</span>
			</div>
		{/if}

		{#if extractingError}
			<p class="error-box" role="alert">{extractingError}</p>
		{/if}
	</section>

	{#if result}
		<section class="extracted" aria-label="Extracted words">
			<div class="extracted-head">
				<div>
					<h2 class="section-title">Words on the page</h2>
					<p class="muted tiny">
						{result.words.length} word{result.words.length === 1 ? '' : 's'} from
						{result.pages_processed} page{result.pages_processed === 1 ? '' : 's'}. Tap the
						checkbox to include a word.
					</p>
				</div>
				<div class="extracted-tools">
					<label class="check-all">
						<input type="checkbox" checked={allSelected} onchange={toggleAll} />
						Select all
					</label>
					<button
						class="btn btn-primary btn-sm"
						type="button"
						onclick={addSelected}
						disabled={adding || !selected.size}
					>
						{adding ? 'Adding…' : `Add selected (${selected.size})`}
					</button>
				</div>
			</div>

			{#if addMessage}
				<p class="added" role="status">{addMessage}</p>
			{/if}
			{#if addingError}
				<p class="error-box" role="alert">{addingError}</p>
			{/if}

			{#if result.words.length}
				<ul class="extracted-list">
					{#each result.words as word, index (word.hanzi)}
						<li class="extracted-item">
							<label class="extracted-check">
								<input
									type="checkbox"
									checked={selected.has(index)}
									onchange={(event) => toggle(index, event.currentTarget.checked)}
								/>
								<span class="sr-only">Include {word.hanzi}</span>
							</label>
							<span class="extracted-hanzi cjk-display">{word.hanzi}</span>
							<span class="extracted-copy">
								<span class="extracted-pinyin">{word.pinyin || '—'}</span>
								<span class="extracted-gloss">{word.english || '—'}</span>
							</span>
							<span class="chip">{word.in_dictionary ? 'Dictionary' : 'New word'}</span>
						</li>
					{/each}
				</ul>
			{:else}
				<div class="empty-state">
					<strong>No words found on those pages.</strong>
					<p>Try a clearer scan, a single page, or a page with less handwriting.</p>
				</div>
			{/if}
		</section>
	{/if}
</main>

<style>
	.import-page {
		max-width: 860px;
		display: grid;
		align-content: start;
		gap: 16px;
	}

	.import-card {
		display: grid;
		gap: 14px;
		padding: 20px;
	}

	.dropzone {
		display: grid;
		justify-items: center;
		gap: 6px;
		padding: 30px 18px;
		border: 1px dashed var(--line-strong);
		border-radius: var(--radius-lg);
		background: color-mix(in srgb, var(--card-bright) 55%, transparent);
		text-align: center;
		cursor: pointer;
		transition:
			border-color 140ms ease,
			background-color 140ms ease;
	}

	.dropzone:hover,
	.dropzone:focus-within {
		border-color: var(--cinnabar);
		background: var(--card-bright);
	}

	.drop-icon {
		display: grid;
		place-items: center;
		width: 54px;
		height: 54px;
		border-radius: 50%;
		background: var(--paper);
		color: var(--cinnabar-deep);
	}

	.drop-title {
		font-family: var(--font-display);
		font-size: 1.3rem;
		font-weight: 600;
		overflow-wrap: anywhere;
	}

	.drop-hint {
		font-size: var(--text-xs);
		color: var(--muted);
	}

	.import-actions {
		display: flex;
		align-items: center;
		gap: 14px;
		flex-wrap: wrap;
	}

	.import-actions .tiny {
		flex: 1 1 220px;
		max-width: 52ch;
	}

	.extracting {
		display: flex;
		align-items: center;
		gap: 10px;
		font-size: var(--text-sm);
		color: var(--muted);
	}

	.extracted {
		display: grid;
		gap: 12px;
		margin-top: 6px;
	}

	.extracted-head {
		display: flex;
		align-items: flex-end;
		justify-content: space-between;
		gap: 14px;
		flex-wrap: wrap;
	}

	.extracted-tools {
		display: flex;
		align-items: center;
		gap: 12px;
		flex-wrap: wrap;
	}

	.check-all {
		display: inline-flex;
		align-items: center;
		gap: 8px;
		min-height: 44px;
		font-size: var(--text-sm);
		font-weight: 600;
		color: var(--ink-soft);
	}

	.check-all input,
	.extracted-check input {
		width: 20px;
		height: 20px;
		accent-color: var(--jade);
	}

	.added {
		padding: 10px 14px;
		border-radius: var(--radius-sm);
		background: var(--jade-wash);
		color: var(--jade-deep);
		font-size: var(--text-sm);
		font-weight: 700;
	}

	.extracted-list {
		display: grid;
		gap: 8px;
		margin: 0;
		padding: 0;
		list-style: none;
	}

	.extracted-item {
		display: grid;
		grid-template-columns: 36px auto minmax(0, 1fr) auto;
		align-items: center;
		gap: 12px;
		min-height: 70px;
		padding: 10px 12px;
		border: 1px solid var(--line);
		border-radius: var(--radius-sm);
		background: color-mix(in srgb, var(--card) 70%, transparent);
	}

	.extracted-check {
		display: grid;
		place-items: center;
		width: 36px;
		height: 44px;
		cursor: pointer;
	}

	.extracted-hanzi {
		font-family: var(--font-cjk-display);
		font-size: 1.7rem;
		line-height: 1.1;
		white-space: nowrap;
	}

	.extracted-copy {
		display: grid;
		gap: 2px;
		min-width: 0;
	}

	.extracted-pinyin {
		font-family: var(--font-display);
		font-style: italic;
		color: var(--cinnabar-deep);
	}

	.extracted-gloss {
		font-size: var(--text-xs);
		color: var(--muted);
	}

	@media (max-width: 560px) {
		.extracted-item {
			grid-template-columns: 30px auto minmax(0, 1fr);
		}

		.extracted-item .chip {
			grid-column: 2 / -1;
			justify-self: start;
		}
	}
</style>
