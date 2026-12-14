<script lang="ts">
	import { wordPopup } from '$lib/wordpopup.svelte';
	import { postJson, ApiError } from '$lib/api';
	import { audioPlayer } from '$lib/audio.svelte';
	import Icon from './Icon.svelte';

	let sheet = $state<HTMLElement | null>(null);
	let adding = $state(false);
	let result = $state<'idle' | 'added' | 'already'>('idle');
	let message = $state<string | null>(null);

	$effect(() => {
		if (wordPopup.open) {
			result = 'idle';
			adding = false;
			message = null;
			queueMicrotask(() => sheet?.focus());
		}
	});

	async function add() {
		const token = wordPopup.token;
		if (!token) return;
		adding = true;
		message = null;
		try {
			const item = token.word_id
				? { word_id: token.word_id }
				: { hanzi: token.text, pinyin: token.pinyin ?? undefined, meanings: token.meanings ?? [] };
			const response = await postJson<{ added: number; items: { added: boolean }[] }>(
				'/api/words/deck',
				{ items: [item], added_from: wordPopup.source }
			);
			result = response.items[0]?.added ? 'added' : 'already';
		} catch (error) {
			message = error instanceof ApiError ? error.message : 'Could not add this word.';
		} finally {
			adding = false;
		}
	}

	async function speak() {
		const token = wordPopup.token;
		if (!token) return;
		message = null;
		try {
			const response = await postJson<{ audio_url: string }>('/api/voice/tts', {
				text: token.text
			});
			const ok = await audioPlayer.play(response.audio_url);
			if (!ok) message = audioPlayer.error ?? 'Audio could not be played.';
		} catch (error) {
			message = error instanceof ApiError ? error.message : 'Voice is not available right now.';
		}
	}
</script>

<svelte:window
	onkeydown={(event) => {
		if (event.key === 'Escape') wordPopup.close();
	}}
/>

{#if wordPopup.open && wordPopup.token}
	<div
		class="backdrop"
		role="presentation"
		onclick={(event) => {
			if (event.target === event.currentTarget) wordPopup.close();
		}}
	></div>
	<dialog
		open
		class="sheet"
		bind:this={sheet}
		tabindex="-1"
		aria-modal="true"
		aria-labelledby="word-sheet-hanzi"
	>
		<button class="close" type="button" aria-label="Close word details" onclick={() => wordPopup.close()}>
			<Icon name="x" size={22} />
		</button>
		<div class="top">
			<div>
				<div class="hanzi cjk-display" id="word-sheet-hanzi">{wordPopup.token.text}</div>
				<div class="pinyin">{wordPopup.token.pinyin || '—'}</div>
			</div>
			<button class="speak" type="button" aria-label="Hear this word" onclick={speak}>
				<Icon name="volume" size={22} />
			</button>
		</div>
		{#if wordPopup.token.meanings?.length}
			<ul class="meanings">
				{#each wordPopup.token.meanings as meaning (meaning)}
					<li>{meaning}</li>
				{/each}
			</ul>
		{:else}
			<p class="muted">No dictionary gloss yet. Add it to your deck and ask laoshi about it.</p>
		{/if}
		<div class="actions">
			{#if wordPopup.token.known}
				<span class="chip chip-known"><Icon name="check" size={15} /> In your deck</span>
			{:else if result === 'added'}
				<span class="chip chip-known"><Icon name="check" size={15} /> Added to your deck</span>
			{:else if result === 'already'}
				<span class="chip">Already in your deck</span>
			{:else}
				<button class="btn btn-primary" type="button" onclick={add} disabled={adding}>
					{adding ? 'Adding…' : 'Add to deck'}
				</button>
			{/if}
		</div>
		{#if message}
			<p class="error-box" role="alert">{message}</p>
		{/if}
	</dialog>
{/if}

<style>
	.backdrop {
		position: fixed;
		inset: 0;
		z-index: 60;
		background: var(--overlay);
	}

	.sheet {
		position: fixed;
		z-index: 61;
		left: 50%;
		bottom: calc(12px + var(--safe-bottom));
		right: auto;
		margin: 0;
		transform: translateX(-50%);
		width: min(480px, calc(100vw - 24px));
		padding: 22px 22px 20px;
		background: var(--card);
		border: 1px solid var(--line);
		border-radius: var(--radius-lg);
		box-shadow: var(--shadow);
		animation: sheet-in 320ms ease both;
	}

	@keyframes sheet-in {
		from {
			opacity: 0;
			transform: translate(-50%, 12px);
		}

		to {
			opacity: 1;
			transform: translate(-50%, 0);
		}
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
		align-items: center;
		gap: 10px;
		margin-top: 18px;
	}

	.error-box {
		margin-top: 12px;
	}
</style>
