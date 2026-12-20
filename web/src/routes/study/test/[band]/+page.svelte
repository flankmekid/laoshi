<script lang="ts">
	import { onMount } from 'svelte';
	import { page } from '$app/state';
	import { postJson, ApiError } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import { audioPlayer } from '$lib/audio.svelte';
	import type { TestItem, TestResult, TestStart } from '$lib/types';
	import { shortBandLabel } from '$lib/format';
	import Icon from '$lib/components/Icon.svelte';
	import Keepsakes from '$lib/components/Keepsakes.svelte';
	import { targetBand } from '$lib/study';

	let bandNumber = $derived(Number(page.params.band ?? '1'));
	let phase = $state<'loading' | 'quiz' | 'submitting' | 'result' | 'error'>('loading');
	let test = $state<TestStart | null>(null);
	let items = $state<TestItem[]>([]);
	let answers = $state<(number | string | null)[]>([]);
	let index = $state(0);
	let orderPicked = $state<number[]>([]);
	let result = $state<TestResult | null>(null);
	let error = $state<string | null>(null);
	let playing = $state(false);

	let current = $derived(items[index] ?? null);
	let total = $derived(items.length);
	let isLast = $derived(index + 1 >= total);
	let canAdvance = $derived.by(() => {
		if (!current) return false;
		if (current.type === 'word_order') {
			return orderPicked.length === (current.tokens?.length ?? 0);
		}
		return answers[current.index] !== null && answers[current.index] !== undefined;
	});
	let progress = $derived(total ? ((index + (canAdvance ? 1 : 0)) / total) * 100 : 0);
	let resultsByIndex = $derived(
		new Map((result?.items ?? []).map((item) => [item.index, item]))
	);

	const typeLabels: Record<string, string> = {
		meaning: 'Meaning',
		reading: 'Reading',
		listening: 'Listening',
		word_order: 'Word order'
	};

	async function startTest() {
		phase = 'loading';
		error = null;
		result = null;
		test = null;
		items = [];
		answers = [];
		index = 0;
		orderPicked = [];
		try {
			const data = await postJson<TestStart>('/api/tests', {
				band: bandNumber,
				kind: 'band'
			});
			test = data;
			items = data.items;
			answers = new Array(data.items.length).fill(null);
			phase = 'quiz';
		} catch (cause) {
			error = cause instanceof ApiError ? cause.message : 'Could not build the test.';
			phase = 'error';
		}
	}

	function choose(option: number) {
		if (!current) return;
		const next = [...answers];
		next[current.index] = option;
		answers = next;
	}

	function pickToken(tokenIndex: number) {
		if (!current || current.type !== 'word_order') return;
		const tokenCount = current.tokens?.length ?? 0;
		if (orderPicked.length >= tokenCount || orderPicked.includes(tokenIndex)) return;
		orderPicked = [...orderPicked, tokenIndex];
	}

	function undoToken() {
		orderPicked = orderPicked.slice(0, -1);
	}

	function clearTokens() {
		orderPicked = [];
	}

	async function next() {
		if (!current || !canAdvance || phase !== 'quiz') return;
		if (current.type === 'word_order') {
			const joined = orderPicked.map((i) => current?.tokens?.[i] ?? '').join('');
			const nextAnswers = [...answers];
			nextAnswers[current.index] = joined;
			answers = nextAnswers;
		}
		if (isLast) {
			await submit();
			return;
		}
		index += 1;
		orderPicked = [];
	}

	async function submit() {
		if (!test) return;
		phase = 'submitting';
		error = null;
		try {
			const data = await postJson<TestResult>(`/api/tests/${test.id}/submit`, {
				answers
			});
			result = data;
			phase = 'result';
			void appState.load();
		} catch (cause) {
			error = cause instanceof ApiError ? cause.message : 'Could not grade the test.';
			phase = 'quiz';
		}
	}

	async function playListening() {
		if (!current?.audio_url) return;
		playing = true;
		await audioPlayer.unlock();
		await audioPlayer.play(current.audio_url);
		playing = false;
	}

	function chosenText(item: TestItem, answer: number | string | null | undefined): string {
		if (answer === null || answer === undefined) return '—';
		if (typeof answer === 'number') return item.choices?.[answer] ?? '—';
		return answer;
	}

	onMount(() => {
		void startTest();
		return () => audioPlayer.stop();
	});
</script>

<svelte:head>
	<title>HSK {shortBandLabel(bandNumber)} test · laoshi</title>
</svelte:head>

<main class="test-page">
	<header class="test-head">
		<a class="back-link" href="/study"><Icon name="arrow-left" size={18} /> Study</a>
		{#if phase === 'quiz' && current}
			<span class="test-progress-label">Question {index + 1} of {total}</span>
		{/if}
	</header>

	{#if phase === 'loading'}
		<section class="test-card card" aria-busy="true">
			<div class="skeleton" style="height: 18px; width: 34%"></div>
			<div class="skeleton" style="height: 104px; width: 46%; margin: 22px 0"></div>
			<div class="skeleton" style="height: 48px; width: 100%"></div>
			<div class="skeleton" style="height: 48px; width: 100%"></div>
			<div class="skeleton" style="height: 48px; width: 100%"></div>
		</section>
	{:else if phase === 'error'}
		<div class="empty-state">
			<strong>Could not start the test</strong>
			<p>{error}</p>
			<div class="row wrap">
				<button class="btn btn-primary" type="button" onclick={startTest}>Try again</button>
				<a class="btn btn-ghost" href="/study">Back to Study</a>
			</div>
		</div>
	{:else if phase === 'result' && result}
		<section class="result-hero" class:passed={result.passed}>
			<p class="page-kicker">HSK {shortBandLabel(bandNumber)} band test</p>
			<div class="score-line">
				<span class="score">{Math.round(result.score)}<span class="score-unit">%</span></span>
				<div class="score-copy">
					<span class="verdict">{result.passed ? 'Passed' : 'Not yet'}</span>
					<span class="muted small">{result.correct} of {result.total} correct · pass mark 80%</span>
					<span class="muted small">
						{result.passed
							? 'Your level estimate counts this pass. Your known words stay as they were.'
							: 'A failed band test caps the estimate at the band below.'}
					</span>
				</div>
			</div>
			{#if appState.me}
				{@const target = targetBand(appState.me.estimate)}
				<p class="estimate-line">
					HSK estimate after this test: <strong>{appState.me.estimate.label}</strong>
					{#if target}<span class="muted">· HSK {target.label}: {target.known} of {target.total} words known</span>{/if}
				</p>
			{/if}
			{#if result.passed}<Keepsakes after={900} />{/if}
			<div class="result-actions">
				<button class="btn btn-primary" type="button" onclick={startTest}>Take another test</button>
				<a class="btn btn-ghost" href="/study">Back to Study</a>
			</div>
		</section>

		<section class="review-list" aria-label="Answer review">
			<h2 class="section-title">What you answered</h2>
			<ol class="result-items">
				{#each items as item (item.index)}
					{@const outcome = resultsByIndex.get(item.index)}
					{@const chosen = chosenText(item, outcome?.answer)}
					<li class="result-item" class:correct={outcome?.correct}>
						<div class="result-head">
							<span class="result-mark" aria-hidden="true">{outcome?.correct ? '✓' : '✕'}</span>
							<span class="result-type">{typeLabels[item.type] ?? item.type}</span>
							{#if !outcome?.correct}
								<span class="chip">Review</span>
							{/if}
						</div>
						{#if item.type === 'word_order'}
							<p class="result-question">{item.prompt}</p>
							<p class="result-line"><span class="result-label">Sentence</span> {outcome?.expected}</p>
							{#if !outcome?.correct}
								<p class="result-line"><span class="result-label">Yours</span> {chosen}</p>
							{/if}
						{:else}
							<p class="result-question">
								{#if item.type === 'listening'}
									<span class="muted">Audio word</span>
								{:else}
									<span class="cjk-display result-hanzi">{item.prompt}</span>
								{/if}
							</p>
							<p class="result-line"><span class="result-label">Answer</span> {outcome?.expected}</p>
							{#if !outcome?.correct}
								<p class="result-line"><span class="result-label">Yours</span> {chosen}</p>
							{/if}
						{/if}
					</li>
				{/each}
			</ol>
		</section>
	{:else if phase === 'submitting'}
		<section class="test-card card" aria-busy="true">
			<div class="fetching"><span class="spinner"></span><span>Grading your test…</span></div>
		</section>
	{:else if current}
		<section class="test-card card" aria-live="polite">
			<div class="test-top">
				<span class="chip chip-band">{typeLabels[current.type]}</span>
				<span class="test-number">{index + 1} / {total}</span>
			</div>
			<div class="test-progress" aria-hidden="true">
				<span style={`width: ${progress}%`}></span>
			</div>

			{#if current.type === 'listening'}
				<div class="question listening">
					<p class="question-label">Listen and choose the word you hear.</p>
					<button class="listen-big" type="button" onclick={playListening} disabled={playing}>
						<Icon name={playing ? 'clock' : 'volume'} size={30} />
						<span>{playing ? 'Playing…' : 'Play audio'}</span>
					</button>
				</div>
				<div class="options" role="group" aria-label="Answer options">
					{#each current.choices ?? [] as choice, option (option)}
						<button
							class="option"
							class:selected={answers[current.index] === option}
							type="button"
							onclick={() => choose(option)}
							aria-pressed={answers[current.index] === option}
						>
							{choice}
						</button>
					{/each}
				</div>
			{:else if current.type === 'word_order'}
				<div class="question word-order">
					<p class="question-label">Put the words in the right order.</p>
					{#if current.prompt}<p class="translation">{current.prompt}</p>{/if}
					<div class="chosen" aria-label="Your sentence">
						{#each orderPicked as tokenIndex (tokenIndex)}
							<span class="chosen-word">{current.tokens?.[tokenIndex]}</span>
						{/each}
						{#if !orderPicked.length}<span class="placeholder">Tap the words below…</span>{/if}
					</div>
					<div class="order-tools">
						<button class="btn btn-quiet btn-sm" type="button" onclick={undoToken} disabled={!orderPicked.length}>
							Undo
						</button>
						<button class="btn btn-quiet btn-sm" type="button" onclick={clearTokens} disabled={!orderPicked.length}>
							Clear
						</button>
					</div>
					<div class="word-bank" role="group" aria-label="Words to arrange">
						{#each current.tokens ?? [] as token, tokenIndex (tokenIndex)}
							<button
								class="bank-word"
								type="button"
								onclick={() => pickToken(tokenIndex)}
								disabled={orderPicked.includes(tokenIndex)}
								aria-label={`Use ${token}`}
							>
								{token}
							</button>
						{/each}
					</div>
				</div>
			{:else}
				<div class="question">
					<p class="question-label">
						{current.type === 'meaning' ? 'What does this word mean?' : 'How is this word read?'}
					</p>
					<p class="test-hanzi cjk-display">{current.prompt}</p>
				</div>
				<div class="options" role="group" aria-label="Answer options">
					{#each current.choices ?? [] as choice, option (option)}
						<button
							class="option"
							class:selected={answers[current.index] === option}
							type="button"
							onclick={() => choose(option)}
							aria-pressed={answers[current.index] === option}
						>
							{choice}
						</button>
					{/each}
				</div>
			{/if}

			{#if error}
				<p class="error-box test-error" role="alert">{error}</p>
			{/if}

			<div class="test-actions">
				<span class="muted tiny">Pass mark 80% · 20 items</span>
				<button class="btn btn-primary" type="button" onclick={next} disabled={!canAdvance}>
					{isLast ? 'Submit test' : 'Next question'}
					<Icon name="chevron-right" size={18} />
				</button>
			</div>
		</section>
	{/if}
</main>

<style>
	.test-page {
		width: min(780px, 100%);
		margin: 0 auto;
		padding: calc(14px + var(--safe-top)) var(--gutter) calc(40px + var(--safe-bottom));
		display: grid;
		gap: 16px;
		align-content: start;
	}

	.test-head {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 12px;
	}

	.test-head .back-link {
		margin-left: -8px;
	}

	.test-progress-label {
		font-size: var(--text-sm);
		font-weight: 700;
		color: var(--muted);
		font-variant-numeric: tabular-nums;
	}

	.test-card {
		display: grid;
		gap: 16px;
		padding: clamp(20px, 4vw, 36px);
		background: var(--card-bright);
	}

	.test-top {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 10px;
	}

	.test-number {
		font-size: var(--text-xs);
		color: var(--muted);
		font-variant-numeric: tabular-nums;
	}

	.test-progress {
		height: 4px;
		border-radius: 999px;
		background: color-mix(in srgb, var(--ink) 12%, transparent);
		overflow: hidden;
	}

	.test-progress span {
		display: block;
		height: 100%;
		background: var(--cinnabar-fill);
		transition: width 260ms ease;
	}

	.question {
		display: grid;
		gap: 10px;
		justify-items: center;
		padding: 10px 0 6px;
		text-align: center;
	}

	.question-label {
		font-size: var(--text-sm);
		color: var(--muted);
	}

	.test-hanzi {
		font-family: var(--font-cjk-display);
		font-size: clamp(4rem, 14vw, 7rem);
		line-height: 1.05;
		letter-spacing: 0.04em;
	}

	.options {
		display: grid;
		gap: 8px;
	}

	.option {
		min-height: 54px;
		padding: 10px 16px;
		border: 1px solid var(--line-strong);
		border-radius: var(--radius-sm);
		background: var(--card);
		color: var(--ink);
		text-align: left;
		font-size: 1.02rem;
		transition:
			border-color 140ms ease,
			background-color 140ms ease;
	}

	.option:hover {
		border-color: var(--jade);
	}

	.option.selected {
		border-color: var(--jade);
		background: var(--jade-wash);
		box-shadow: inset 0 0 0 1px var(--jade);
		font-weight: 700;
	}

	.listening {
		justify-items: center;
	}

	.listen-big {
		display: inline-flex;
		align-items: center;
		gap: 10px;
		min-height: 64px;
		padding: 0 24px;
		border: 1px solid var(--jade);
		border-radius: var(--radius-lg);
		background: var(--jade);
		color: var(--white);
		font-weight: 700;
	}

	.listen-big:hover:not(:disabled) {
		background: var(--jade-fill-hover);
	}

	.word-order {
		justify-items: stretch;
		text-align: left;
	}

	.translation {
		font-family: var(--font-display);
		font-style: italic;
		font-size: 1.12rem;
		color: var(--ink-soft);
	}

	.chosen {
		display: flex;
		flex-wrap: wrap;
		gap: 6px;
		min-height: 58px;
		padding: 10px;
		border: 1px dashed var(--line-strong);
		border-radius: var(--radius-sm);
		background: color-mix(in srgb, var(--card-bright) 60%, transparent);
		align-items: center;
	}

	.chosen-word {
		padding: 4px 10px;
		border-radius: 6px;
		background: var(--sand-wash);
		font-family: var(--font-cjk);
		font-size: 1.08rem;
	}

	.placeholder {
		color: var(--muted);
		font-size: var(--text-sm);
	}

	.order-tools {
		display: flex;
		gap: 4px;
		margin-top: -6px;
	}

	.word-bank {
		display: flex;
		flex-wrap: wrap;
		gap: 8px;
	}

	.bank-word {
		min-height: 46px;
		padding: 0 14px;
		border: 1px solid var(--line-strong);
		border-radius: var(--radius-sm);
		background: var(--card);
		color: var(--ink);
		font-family: var(--font-cjk);
		font-size: 1.08rem;
	}

	.bank-word:hover:not(:disabled) {
		border-color: var(--cinnabar);
		background: var(--cinnabar-wash);
	}

	.bank-word:disabled {
		opacity: 0.35;
	}

	.test-error {
		margin: 0;
	}

	.test-actions {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 12px;
		flex-wrap: wrap;
		padding-top: 4px;
	}

	.fetching {
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 10px;
		min-height: 320px;
		color: var(--muted);
	}

	.result-hero {
		display: grid;
		gap: 14px;
		padding: clamp(22px, 4vw, 34px);
		border: 1px solid color-mix(in srgb, var(--cinnabar) 32%, transparent);
		border-radius: var(--radius-lg);
		background:
			linear-gradient(150deg, color-mix(in srgb, var(--cinnabar) 9%, transparent), transparent 52%),
			var(--card-bright);
		box-shadow: var(--shadow);
	}

	.result-hero.passed {
		border-color: color-mix(in srgb, var(--jade) 35%, transparent);
		background:
			linear-gradient(150deg, color-mix(in srgb, var(--jade) 11%, transparent), transparent 52%),
			var(--card-bright);
	}

	.score-line {
		display: flex;
		align-items: center;
		gap: clamp(16px, 4vw, 30px);
	}

	.score {
		font-family: var(--font-display);
		font-size: clamp(3.6rem, 11vw, 5.8rem);
		font-weight: 600;
		line-height: 1;
		letter-spacing: -0.04em;
		color: var(--cinnabar);
		font-variant-numeric: tabular-nums;
	}

	.passed .score {
		color: var(--jade-deep);
	}

	.score-unit {
		font-size: 0.42em;
		font-weight: 500;
		margin-left: 2px;
	}

	.score-copy {
		display: grid;
		gap: 3px;
	}

	.verdict {
		font-family: var(--font-display);
		font-size: 1.7rem;
		font-weight: 600;
		line-height: 1.1;
	}

	.estimate-line {
		padding-top: 10px;
		border-top: 1px solid var(--line);
		font-size: var(--text-sm);
	}

	.result-actions {
		display: flex;
		flex-wrap: wrap;
		gap: 10px;
	}

	.review-list {
		display: grid;
		gap: 12px;
		margin-top: 8px;
	}

	.result-items {
		display: grid;
		gap: 8px;
		margin: 0;
		padding: 0;
		list-style: none;
	}

	.result-item {
		display: grid;
		gap: 6px;
		padding: 12px 14px;
		border: 1px solid var(--line);
		border-left: 3px solid var(--cinnabar);
		border-radius: var(--radius-sm);
		background: color-mix(in srgb, var(--card) 70%, transparent);
	}

	.result-item.correct {
		border-left-color: var(--jade);
	}

	.result-head {
		display: flex;
		align-items: center;
		gap: 8px;
		font-size: var(--text-xs);
		color: var(--muted);
	}

	.result-mark {
		display: grid;
		place-items: center;
		width: 22px;
		height: 22px;
		border-radius: 50%;
		background: var(--cinnabar-fill);
		color: var(--white);
		font-size: 0.7rem;
	}

	.result-item.correct .result-mark {
		background: var(--jade);
	}

	.result-type {
		font-weight: 700;
		color: var(--ink-soft);
	}

	.result-question {
		font-size: var(--text-sm);
	}

	.result-hanzi {
		font-family: var(--font-cjk-display);
		font-size: 1.6rem;
	}

	.result-line {
		font-size: var(--text-sm);
		color: var(--ink-soft);
	}

	.result-label {
		display: inline-block;
		min-width: 62px;
		font-size: 0.66rem;
		font-weight: 700;
		text-transform: uppercase;
		letter-spacing: 0.06em;
		color: var(--muted);
	}

	@media (max-width: 560px) {
		.test-card {
			padding: 18px 14px;
		}

		.test-actions {
			flex-direction: column-reverse;
			align-items: stretch;
		}

		.test-actions .btn {
			width: 100%;
		}

		.score-line {
			align-items: flex-start;
		}
	}
</style>
