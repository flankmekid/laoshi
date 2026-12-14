<script lang="ts">
	import { postJson, ApiError } from '$lib/api';
	import type { Token } from '$lib/types';
	import Icon from '$lib/components/Icon.svelte';
	import TokenText from '$lib/components/TokenText.svelte';

	let topic = $state('my day');
	let length = $state<'short' | 'medium'>('short');
	let generating = $state(false);
	let error = $state<string | null>(null);
	let result = $state<{
		session_id: string;
		title: string;
		text: string;
		tokens: Token[];
	} | null>(null);

	async function generate(event?: SubmitEvent) {
		event?.preventDefault();
		if (generating || !topic.trim()) return;
		generating = true;
		error = null;
		try {
			result = await postJson('/api/reader', { topic: topic.trim(), length });
		} catch (cause) {
			error = cause instanceof ApiError ? cause.message : 'Could not write that text.';
		} finally {
			generating = false;
		}
	}

	function useTopic(value: string) {
		topic = value;
	}
</script>

<svelte:head>
	<title>Graded reader · laoshi</title>
</svelte:head>

<main class="page reader-page">
	<a class="back-link" href="/study"><Icon name="arrow-left" size={18} /> Study</a>
	<header class="page-head">
		<div>
			<p class="page-kicker">Read at your level</p>
			<h1 class="page-title">A few lines, built from words you know.</h1>
			<p class="page-sub">
				Laoshi writes a short text with the same code-switching rules as your chat. Known
				words appear in hanzi; new words are marked. Tap any hanzi to see it.
			</p>
		</div>
	</header>

	<form class="reader-form card" onsubmit={generate}>
		<div class="field">
			<label for="reader-topic">Topic</label>
			<input
				id="reader-topic"
				class="input"
				bind:value={topic}
				maxlength="160"
				placeholder="food, my weekend, buying a train ticket…"
			/>
		</div>
		<div class="form-row">
			<div class="field">
				<span class="label" id="length-label">Length</span>
				<div class="length-options" role="group" aria-labelledby="length-label">
					<button
						type="button"
						class="length-btn"
						class:active={length === 'short'}
						aria-pressed={length === 'short'}
						onclick={() => (length = 'short')}
					>
						Short
					</button>
					<button
						type="button"
						class="length-btn"
						class:active={length === 'medium'}
						aria-pressed={length === 'medium'}
						onclick={() => (length = 'medium')}
					>
						Medium
					</button>
				</div>
			</div>
			<button class="btn btn-primary" type="submit" disabled={generating || !topic.trim()}>
				{generating ? 'Writing…' : 'Write a text'}
				{#if !generating}<Icon name="book" size={18} />{/if}
			</button>
		</div>
		<div class="quick-topics" aria-label="Topic suggestions">
			<button type="button" class="quick-topic" onclick={() => useTopic('my day')}>my day</button>
			<button type="button" class="quick-topic" onclick={() => useTopic('ordering food')}>ordering food</button>
			<button type="button" class="quick-topic" onclick={() => useTopic('taking the train')}>taking the train</button>
			<button type="button" class="quick-topic" onclick={() => useTopic('my weekend')}>my weekend</button>
		</div>
		{#if error}
			<p class="error-box" role="alert">{error}</p>
		{/if}
	</form>

	{#if generating && !result}
		<section class="reader-card card" aria-busy="true">
			<div class="skeleton" style="height: 30px; width: 32%"></div>
			<div class="skeleton" style="height: 18px; width: 96%; margin-top: 20px"></div>
			<div class="skeleton" style="height: 18px; width: 88%; margin-top: 10px"></div>
			<div class="skeleton" style="height: 18px; width: 64%; margin-top: 10px"></div>
		</section>
	{:else if result}
		<article class="reader-card card rise-in" aria-live="polite">
			<header class="reader-head">
				<div>
					<p class="reader-kicker">读一读</p>
					<h2 class="reader-title">{result.title || 'A short reading'}</h2>
				</div>
				<span class="chip">{topic}</span>
			</header>
			<div class="reader-text">
				<TokenText tokens={result.tokens} source="reader" />
			</div>
			<p class="reader-hint muted tiny">
				Sand-coloured words are new. Tap a hanzi to hear it, see the pinyin and meaning, and add
				it to your deck.
			</p>
		</article>
	{/if}
</main>

<style>
	.reader-page {
		max-width: 860px;
		display: grid;
		align-content: start;
		gap: 14px;
	}

	.reader-form {
		display: grid;
		gap: 14px;
		padding: 20px;
	}

	.form-row {
		display: flex;
		align-items: flex-end;
		justify-content: space-between;
		gap: 16px;
		flex-wrap: wrap;
	}

	.length-options {
		display: inline-flex;
		border: 1px solid var(--line-strong);
		border-radius: var(--radius-sm);
		overflow: hidden;
	}

	.length-btn {
		min-height: 46px;
		padding: 0 18px;
		border: 0;
		background: var(--card-bright);
		color: var(--ink-soft);
		font-weight: 700;
		font-size: var(--text-sm);
	}

	.length-btn + .length-btn {
		border-left: 1px solid var(--line);
	}

	.length-btn.active {
		background: var(--solid);
		color: var(--on-solid);
	}

	.quick-topics {
		display: flex;
		flex-wrap: wrap;
		gap: 8px;
	}

	.quick-topic {
		min-height: 44px;
		padding: 0 12px;
		border: 1px dashed var(--line-strong);
		border-radius: 999px;
		background: transparent;
		color: var(--muted);
		font-size: var(--text-xs);
		font-weight: 600;
	}

	.quick-topic:hover {
		border-style: solid;
		color: var(--ink);
		background: var(--card-bright);
	}

	.reader-card {
		display: grid;
		gap: 16px;
		padding: clamp(22px, 4vw, 38px);
		background: var(--card-bright);
	}

	.reader-head {
		display: flex;
		align-items: flex-start;
		justify-content: space-between;
		gap: 14px;
		padding-bottom: 14px;
		border-bottom: 1px solid var(--line);
	}

	.reader-kicker {
		font-family: var(--font-cjk-display);
		font-size: 1rem;
		letter-spacing: 0.1em;
		color: var(--cinnabar);
	}

	.reader-title {
		font-family: var(--font-display);
		font-size: clamp(1.5rem, 3vw, 2rem);
		font-weight: 600;
		line-height: 1.15;
	}

	.reader-text {
		font-size: 1.2rem;
		line-height: 1.9;
	}

	.reader-hint {
		padding-top: 12px;
		border-top: 1px solid var(--line);
	}

	@media (max-width: 560px) {
		.reader-form {
			padding: 16px;
		}

		.form-row {
			flex-direction: column;
			align-items: stretch;
		}

		.form-row .btn {
			width: 100%;
		}

		.reader-text {
			font-size: 1.08rem;
		}
	}
</style>
