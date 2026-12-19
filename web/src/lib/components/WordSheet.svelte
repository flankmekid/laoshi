<script lang="ts">
	import { appear } from '$lib/enter';
	import { goto, pushState } from '$app/navigation';
	import { page } from '$app/state';
	import { api } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import { audioPlayer } from '$lib/audio.svelte';
	import { hanziIn } from '$lib/ink/strokes';
	import { sync } from '$lib/offline/sync.svelte';
	import { writtenToken } from '$lib/script';
	import { wordPopup } from '$lib/wordpopup.svelte';
	import Icon from './Icon.svelte';

	interface Forms {
		hanzi: string;
		traditional: string | null;
		pinyin: string;
		jyutping: string | null;
	}

	let dialog = $state<HTMLDialogElement | null>(null);
	let deck = $state<'no' | 'saving' | 'yes'>('no');
	let noted = $state(false);
	let forms = $state<Forms | null>(null);
	let message = $state<string | null>(null);

	let token = $derived(wordPopup.token);
	let inDeck = $derived(token?.known || deck === 'yes');

	$effect(() => {
		if (!dialog) return;
		if (wordPopup.open && !dialog.open) {
			deck = 'no';
			noted = false;
			forms = null;
			message = null;
			dialog.showModal();
			appear(dialog, 16);
		} else if (!wordPopup.open && dialog.open) {
			dialog.close();
		}
	});

	async function addToDeck() {
		if (!token) return;
		deck = 'saving';
		const item = token.word_id
			? { word_id: token.word_id }
			: { hanzi: token.text, pinyin: token.pinyin ?? undefined, meanings: token.meanings };
		const result = await sync.record({
			deck: { items: [item], added_from: wordPopup.source }
		});
		if (result?.status === 'rejected') {
			deck = 'no';
			message = result.detail ?? 'This word could not be added.';
		} else {
			deck = 'yes';
		}
	}

	async function addToNotebook() {
		if (!token) return;
		noted = true;
		await sync.record({
			notebook: {
				kind: 'word',
				title: token.text,
				body: (token.meanings ?? []).join('; '),
				word_id: token.word_id,
				session_id: wordPopup.place.sessionId,
				data: { pinyin: token.pinyin, context: wordPopup.place.sentence }
			}
		});
	}

	async function speak() {
		if (!token) return;
		message = null;
		await audioPlayer.unlock();
		if (!(await audioPlayer.say(token.text))) message = audioPlayer.error;
	}

	async function compare() {
		if (!token?.word_id) return;
		try {
			forms = await api<Forms>(`/api/words/${token.word_id}/forms`);
		} catch (error) {
			message = error instanceof Error ? error.message : 'The other forms could not be loaded.';
		}
	}

	function practice() {
		if (!token) return;
		const text = token.text;
		wordPopup.close();
		if (page.url.pathname.startsWith('/learn/')) {
			pushState('', { ...page.state, practiceText: text });
			return;
		}
		void goto(`/ink?text=${encodeURIComponent(text)}`);
	}
</script>

<dialog
	bind:this={dialog}
	class="sheet"
	aria-labelledby="word-sheet-hanzi"
	onclose={() => wordPopup.close()}
	onclick={(event) => {
		if (event.target === dialog) wordPopup.close();
	}}
>
	{#if token}
		<div class="body">
			<button class="close" type="button" aria-label="Close" onclick={() => wordPopup.close()}>
				<Icon name="x" size={22} />
			</button>
			<div class="top">
				<div>
					<div class="hanzi cjk-display" lang="zh" id="word-sheet-hanzi">
						{writtenToken(token, appState.me?.settings.script)}
					</div>
					<div class="pinyin">{token.pinyin ?? ''}</div>
				</div>
				<button class="speak" type="button" aria-label="Hear this word" onclick={speak}>
					<Icon name="volume" size={22} />
				</button>
			</div>
			{#if token.meanings?.length}
				<ul class="meanings">
					{#each token.meanings as meaning, index (index)}<li>{meaning}</li>{/each}
				</ul>
			{:else}
				<p class="muted">This word is not in the dictionary yet.</p>
			{/if}
			{#if forms}
				<dl class="forms">
					<div><dt>Simplified</dt><dd lang="zh-Hans">{forms.hanzi}</dd></div>
					<div><dt>Traditional</dt><dd lang="zh-Hant">{forms.traditional ?? forms.hanzi}</dd></div>
					<div><dt>Mandarin</dt><dd>{forms.pinyin}</dd></div>
					<div><dt>Cantonese</dt><dd>{forms.jyutping ?? 'No reading listed'}</dd></div>
				</dl>
			{/if}
			<div class="actions">
				{#if inDeck}
					<span class="chip chip-known"><Icon name="check" size={15} /> In your deck</span>
				{:else}
					<button
						class="btn btn-primary"
						type="button"
						onclick={addToDeck}
						disabled={deck === 'saving'}>Add to deck</button
					>
				{/if}
				<button class="btn btn-ghost" type="button" onclick={addToNotebook} disabled={noted}>
					{noted ? 'In your Notebook' : 'Save to Notebook'}
				</button>
				{#if hanziIn(token.text).length}
					<button class="btn btn-quiet" type="button" onclick={practice}>
						<Icon name="brush" size={18} /> Write it
					</button>
				{/if}
				{#if token.word_id && !forms}
					<button class="btn btn-quiet" type="button" onclick={compare}>
						Traditional and Cantonese
					</button>
				{/if}
			</div>
			{#if message}<p class="error-box" role="alert">{message}</p>{/if}
		</div>
	{/if}
</dialog>

<style>
	.sheet {
		width: min(480px, calc(100vw - 24px));
		max-height: calc(100dvh - 24px);
		margin: auto auto calc(12px + var(--safe-bottom));
		padding: 0;
		border: 1px solid var(--line);
		border-radius: var(--radius-lg);
		background: var(--card);
		color: var(--ink);
		box-shadow: var(--shadow);
	}

	.sheet::backdrop {
		background: var(--overlay);
	}

	.body {
		position: relative;
		padding: 22px;
	}

	.forms {
		display: grid;
		grid-template-columns: repeat(2, minmax(0, 1fr));
		gap: 10px 16px;
		margin: 16px 0 0;
		padding: 14px 0 0;
		border-top: 1px solid var(--line);
	}

	.forms dt {
		font-size: var(--text-xs);
		color: var(--muted);
	}

	.forms dd {
		margin: 0;
		font-size: 1.2rem;
	}

	.close {
		position: absolute;
		top: 10px;
		right: 10px;
		display: grid;
		place-items: center;
		width: 44px;
		height: 44px;
		border: 0;
		border-radius: 50%;
		background: transparent;
		color: var(--ink-soft);
	}

	.close:hover {
		background: color-mix(in srgb, var(--ink) 7%, transparent);
	}

	.top {
		display: flex;
		align-items: flex-start;
		justify-content: space-between;
		gap: 16px;
		padding-right: 44px;
	}

	.hanzi {
		font-size: 2.5rem;
		line-height: 1.1;
		font-weight: 600;
	}

	.pinyin {
		margin-top: 4px;
		font-family: var(--font-display);
		font-size: 1.15rem;
		font-style: italic;
		color: var(--cinnabar-deep);
	}

	.speak {
		display: grid;
		place-items: center;
		width: 48px;
		height: 48px;
		flex: 0 0 auto;
		border-radius: 50%;
		border: 1px solid var(--line-strong);
		background: var(--card-bright);
		color: var(--jade-deep);
	}

	.speak:hover {
		background: var(--jade-wash);
	}

	.meanings {
		margin: 16px 0 0;
		padding-left: 20px;
		display: grid;
		gap: 4px;
		font-size: 1.05rem;
	}

	.meanings li::marker {
		color: var(--cinnabar);
	}

	.actions {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 10px;
		margin-top: 18px;
	}

	.error-box {
		margin-top: 12px;
	}
</style>
