<script lang="ts">
	import { onMount } from 'svelte';
	import { api, postJson, ApiError } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import { audioPlayer } from '$lib/audio.svelte';
	import type { QueueItem } from '$lib/types';
	import { bandName, formatCountdown, formatInterval } from '$lib/format';
	import Icon from '$lib/components/Icon.svelte';

	interface QueueCounts {
		due_total: number;
		due_returned: number;
		new_on_deck: number;
		new_returned: number;
		remaining_new: number;
		new_per_day: number;
	}
	interface QueueResponse {
		due: QueueItem[];
		new: QueueItem[];
		counts: QueueCounts;
		learning_later: LearningLater;
		server_time: string;
	}
	interface LearningLater {
		count: number;
		next_due: string | null;
		next_in_seconds: number | null;
	}
	interface AnswerResponse {
		state: number;
		due: string;
		server_time?: string;
	}

	const ratings = [
		{ value: 1, label: 'Again', hint: 'Forgot', key: '1', cls: 'again', stat: 'again' },
		{ value: 2, label: 'Hard', hint: 'Tough', key: '2', cls: 'hard', stat: 'hard' },
		{ value: 3, label: 'Good', hint: 'Fine', key: '3', cls: 'good', stat: 'good' },
		{ value: 4, label: 'Easy', hint: 'Simple', key: '4', cls: 'easy', stat: 'easy' }
	] as const;

	let phase = $state<'loading' | 'cards' | 'fetching' | 'done' | 'error'>('loading');
	let error = $state<string | null>(null);
	let cards = $state<QueueItem[]>([]);
	let index = $state(0);
	let counts = $state<QueueCounts | null>(null);
	let revealed = $state(false);
	let answering = $state(false);
	let shownAt = Date.now();
	let stats = $state({ again: 0, hard: 0, good: 0, easy: 0 });
	let speaking = $state<string | null>(null);
	let audioError = $state<string | null>(null);
	let learningLater = $state<LearningLater>({
		count: 0,
		next_due: null,
		next_in_seconds: null
	});
	let laterDeadline = $state<number | null>(null);
	let gradedLaterCount = $state(0);
	let clock = $state(Date.now());

	let current = $derived(index < cards.length ? cards[index] : null);
	let remaining = $derived(Math.max(0, cards.length - index));
	let answeredTotal = $derived(stats.again + stats.hard + stats.good + stats.easy);
	let autoplayWord = $derived(appState.me?.settings.autoplay_word_on_reveal !== false);
	let laterCount = $derived(learningLater.count + gradedLaterCount);
	let laterSeconds = $derived(
		laterDeadline !== null && laterCount > 0
			? Math.max(0, Math.ceil((laterDeadline - clock) / 1000))
			: null
	);
	let ratingButtons = $derived(
		ratings.map((rating) => ({
			...rating,
			interval: formatInterval(current?.intervals?.[String(rating.value)])
		}))
	);

	function applyQueue(data: QueueResponse) {
		cards = [...data.due, ...data.new];
		index = 0;
		counts = data.counts;
		error = null;
		learningLater = data.learning_later ?? {
			count: 0,
			next_due: null,
			next_in_seconds: null
		};
		gradedLaterCount = 0;
		const nextSeconds =
			learningLater.next_in_seconds ??
			(learningLater.next_due
				? (Date.parse(learningLater.next_due) - Date.now()) / 1000
				: null);
		laterDeadline =
			learningLater.count > 0 && nextSeconds !== null && Number.isFinite(nextSeconds)
				? Date.now() + Math.max(0, nextSeconds) * 1000
				: null;
		revealed = false;
		shownAt = Date.now();
		if (cards.length) {
			phase = 'cards';
		} else {
			phase = 'done';
			void appState.load();
		}
	}

	async function loadInitial() {
		phase = 'loading';
		error = null;
		try {
			const data = await api<QueueResponse>('/api/review/queue');
			applyQueue(data);
		} catch (cause) {
			error = cause instanceof ApiError ? cause.message : 'Could not load your review queue.';
			phase = 'error';
		}
	}

	async function fetchMore() {
		phase = 'fetching';
		revealed = false;
		try {
			const data = await api<QueueResponse>('/api/review/queue');
			applyQueue(data);
		} catch (cause) {
			error = cause instanceof ApiError ? cause.message : 'Could not load more cards.';
			phase = 'error';
		}
	}

	async function rate(rating: number) {
		const card = current;
		if (!card || answering) return;
		answering = true;
		error = null;
		try {
			const saved = await postJson<AnswerResponse>('/api/review/answer', {
				user_word_id: card.user_word_id,
				rating,
				duration_ms: Math.min(3_600_000, Date.now() - shownAt)
			});
			// The card was just graded into a short learning step still ahead.
			// Count it with the server's due-later cards until the queue reloads.
			if (saved.state === 1 || saved.state === 3) {
				const due = Date.parse(saved.due);
				const at = saved.server_time ? Date.parse(saved.server_time) : Date.now();
				if (Number.isFinite(due) && due > at) {
					gradedLaterCount += 1;
				}
			}
			const label = ratings.find((item) => item.value === rating)?.stat;
			if (label) stats[label] += 1;
			index += 1;
			revealed = false;
			shownAt = Date.now();
			// Keep the HSK bar current as cards are rated; the home screen uses
			// this same app state, so it reflects the session without a reload.
			void appState.load();
			if (index >= cards.length) await fetchMore();
		} catch (cause) {
			error = cause instanceof ApiError ? cause.message : 'Could not save that answer. Try again.';
		} finally {
			answering = false;
		}
	}

	function reveal() {
		if (phase === 'cards' && current && !revealed) {
			revealed = true;
			if (autoplayWord) void speak(current.word.hanzi, 'word');
		}
	}

	async function speak(text: string, tag: string) {
		const spoken = text.trim();
		if (!spoken || speaking) return;
		speaking = tag;
		audioError = null;
		try {
			await audioPlayer.unlock();
			const result = await postJson<{ audio_url: string }>('/api/voice/tts', { text: spoken });
			const ok = await audioPlayer.play(result.audio_url);
			if (!ok) audioError = audioPlayer.error ?? 'Audio could not be played.';
		} catch (cause) {
			audioError =
				cause instanceof ApiError ? cause.message : 'Voice is not available right now.';
		} finally {
			speaking = null;
		}
	}

	function onKeydown(event: KeyboardEvent) {
		const target = event.target as HTMLElement | null;
		if (target && ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName)) return;
		if (phase !== 'cards' || !current) return;
		if (!revealed && (event.code === 'Space' || event.key === ' ')) {
			event.preventDefault();
			reveal();
		} else if (revealed && ['1', '2', '3', '4'].includes(event.key)) {
			event.preventDefault();
			void rate(Number(event.key));
		}
	}

	onMount(() => {
		void loadInitial();
		window.addEventListener('keydown', onKeydown);
		const ticker = window.setInterval(() => {
			clock = Date.now();
			if (
				phase === 'done' &&
				laterDeadline !== null &&
				Date.now() >= laterDeadline &&
				laterCount > 0
			) {
				laterDeadline = null;
				void loadInitial();
			}
		}, 1000);
		return () => {
			window.clearInterval(ticker);
			window.removeEventListener('keydown', onKeydown);
			audioPlayer.stop();
		};
	});
</script>

<svelte:head>
	<title>Revise · laoshi</title>
</svelte:head>

<main class="page revise">
	<header class="page-head">
		<div>
			<p class="page-kicker">Fast mode</p>
			<h1 class="page-title">Revise</h1>
			<p class="page-sub">
				Plain FSRS, no detours. Due cards first, then today's new words. Space reveals; 1–4
				grades.
			</p>
		</div>
		{#if counts}
			<div class="counts" aria-label="Queue counts">
				<span class="count"><strong>{remaining}</strong> in queue</span>
				<span class="count"><strong>{counts.remaining_new}</strong> new left today</span>
				{#if laterCount > 0}
					<span class="count count-later" title="Learning cards coming back later">
						<strong>{laterCount}</strong> due later
					</span>
				{/if}
			</div>
		{/if}
	</header>

	{#if phase === 'loading'}
		<section class="review-card card" aria-busy="true">
			<div class="skeleton skeleton-chip"></div>
			<div class="skeleton skeleton-word"></div>
			<div class="skeleton skeleton-line"></div>
		</section>
	{:else if phase === 'error'}
		<div class="empty-state">
			<strong>Could not load your cards</strong>
			<p>{error}</p>
			<button class="btn btn-primary" type="button" onclick={loadInitial}>Try again</button>
		</div>
	{:else if phase === 'fetching'}
		<section class="review-card card" aria-busy="true">
			<div class="fetching"><span class="spinner"></span><span>Checking for more cards…</span></div>
		</section>
	{:else if phase === 'done'}
		<section class="empty-state done">
			<span class="done-mark" aria-hidden="true">✓</span>
			<strong>{answeredTotal > 0 || laterCount > 0 ? 'All caught up.' : 'Nothing is due right now.'}</strong>
			{#if laterCount > 0}
				<p class="later-note">
					{laterCount}
					{laterCount === 1 ? 'card comes' : 'cards come'} back in
					<span class="countdown">{formatCountdown(laterSeconds ?? 0)}</span>.
				</p>
			{/if}
			{#if answeredTotal > 0}
				<p>
					You answered {answeredTotal} card{answeredTotal === 1 ? '' : 's'} in this sitting.
					{#if laterCount === 0}The next reviews will appear when their intervals end.{/if}
				</p>
			{:else if laterCount === 0}
				<p>
					Your next reviews will appear here at their due times. You can browse words or start a
					chat in the meantime.
				</p>
			{/if}
			{#if answeredTotal > 0}
				<div class="stats" aria-label="Session summary">
					<span><strong>{stats.again}</strong> Again</span>
					<span><strong>{stats.hard}</strong> Hard</span>
					<span><strong>{stats.good}</strong> Good</span>
					<span><strong>{stats.easy}</strong> Easy</span>
				</div>
			{/if}
			<div class="row wrap done-actions">
				<a class="btn btn-primary" href="/">Back home</a>
				<a class="btn btn-ghost" href="/study">Browse words</a>
			</div>
		</section>
	{:else if current}
		<section class="review-card card" aria-live="polite">
			<div class="card-top">
				<span class="chip chip-band">{bandName(current.word.hsk_band)}</span>
				<span class="chip">{current.reps > 0 ? 'Review' : 'New'}</span>
				<span class="card-pos" aria-label={`${index + 1} of ${cards.length}`}>
					{index + 1} / {cards.length}
				</span>
			</div>

			<div class="face">
				<div class="word-line">
					<span class="hanzi cjk-display">{current.word.hanzi}</span>
					<button
						class="speak-btn"
						type="button"
						onclick={() => speak(current.word.hanzi, 'word')}
						disabled={speaking !== null}
						aria-label={`Play the word ${current.word.hanzi}`}
					>
						<Icon name={speaking === 'word' ? 'clock' : 'volume'} size={18} />
					</button>
				</div>
				{#if !revealed}
					<button
						class="face-cover"
						type="button"
						aria-label="Show the answer"
						onclick={reveal}
					></button>
				{/if}
			</div>

			{#if revealed}
				<div class="answer rise-in">
					<p class="pinyin">{current.word.pinyin}</p>
					<ul class="meanings">
						{#each current.word.meanings as meaning (meaning)}
							<li>{meaning}</li>
						{/each}
					</ul>
					{#if current.word.example_zh}
						<blockquote>
							<div class="example-row">
								<span class="cjk example-zh">{current.word.example_zh}</span>
								<button
									class="speak-btn"
									type="button"
									onclick={() => speak(current.word.example_zh ?? '', 'example')}
									disabled={speaking !== null}
									aria-label="Play the example sentence"
								>
									<Icon name={speaking === 'example' ? 'clock' : 'volume'} size={17} />
								</button>
							</div>
							{#if current.word.example_en}<span class="example-en">{current.word.example_en}</span>{/if}
						</blockquote>
					{/if}
				</div>
			{:else}
				<p class="prompt">Say the meaning out loud, then reveal.</p>
			{/if}

			{#if error}
				<p class="error-box card-error" role="alert">{error}</p>
			{/if}
			{#if audioError}
				<p class="error-box card-error" role="alert">{audioError}</p>
			{/if}

			<div class="actions">
				{#if !revealed}
					<button class="btn btn-primary btn-block" type="button" onclick={reveal}>
						Show answer <kbd>space</kbd>
					</button>
				{:else}
					<div class="ratings">
						{#each ratingButtons as rating (rating.value)}
							<button
								class="rating {rating.cls}"
								type="button"
								onclick={() => rate(rating.value)}
								disabled={answering}
							>
								<span class="rating-label">
									{rating.label}{rating.interval ? ` · ${rating.interval}` : ''}
								</span>
								<small>{rating.hint}</small>
								<kbd>{rating.key}</kbd>
							</button>
						{/each}
					</div>
				{/if}
			</div>
		</section>
	{/if}
</main>

<style>
	.revise {
		display: grid;
		align-content: start;
		max-width: 900px;
	}

	.counts {
		display: flex;
		flex-wrap: wrap;
		gap: 8px;
		justify-content: flex-end;
	}

	.count {
		display: inline-flex;
		align-items: baseline;
		gap: 5px;
		padding: 6px 10px;
		border-radius: var(--radius-sm);
		background: color-mix(in srgb, var(--card) 70%, transparent);
		border: 1px solid var(--line);
		font-size: var(--text-xs);
		color: var(--muted);
		white-space: nowrap;
	}

	.count strong {
		font-family: var(--font-display);
		font-size: 1.05rem;
		color: var(--ink);
		font-variant-numeric: tabular-nums;
	}

	.count-later {
		border-color: var(--cinnabar);
		color: var(--cinnabar-deep);
	}

	.count-later strong {
		color: var(--cinnabar-deep);
	}

	.review-card {
		width: min(640px, 100%);
		margin: 8px auto 0;
		padding: clamp(20px, 4vw, 34px);
		display: grid;
		gap: 18px;
		align-content: center;
		min-height: 480px;
		background: var(--card-bright);
	}

	.card-top {
		display: flex;
		align-items: center;
		gap: 8px;
		min-height: 30px;
	}

	.card-pos {
		margin-left: auto;
		font-size: var(--text-xs);
		color: var(--muted);
		font-variant-numeric: tabular-nums;
	}

	.face {
		position: relative;
		display: grid;
		place-items: center;
		min-height: 190px;
		padding: 6px 0 2px;
	}

	.hanzi {
		font-family: var(--font-cjk-display);
		font-size: clamp(4.2rem, 14vw, 7rem);
		line-height: 1.05;
		letter-spacing: 0.04em;
	}

	.word-line {
		position: relative;
		z-index: 2;
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 10px;
	}

	.speak-btn {
		display: grid;
		place-items: center;
		width: 44px;
		height: 44px;
		padding: 0;
		flex: 0 0 auto;
		border: 1px solid var(--line);
		border-radius: 50%;
		background: var(--card);
		color: var(--jade-deep);
	}

	.speak-btn:hover:not(:disabled) {
		background: var(--jade-wash);
	}

	.example-row {
		display: flex;
		align-items: center;
		gap: 8px;
	}

	.face-cover {
		position: absolute;
		inset: -12px;
		border: 0;
		border-radius: var(--radius-lg);
		background: transparent;
		cursor: pointer;
	}

	.face-cover:hover {
		background: color-mix(in srgb, var(--jade) 4.5%, transparent);
	}

	.prompt {
		text-align: center;
		color: var(--muted);
		font-size: var(--text-sm);
		margin-top: -8px;
	}

	.answer {
		display: grid;
		gap: 10px;
		justify-items: center;
		text-align: center;
	}

	.pinyin {
		font-family: var(--font-display);
		font-style: italic;
		font-size: 1.35rem;
		color: var(--cinnabar-deep);
	}

	.meanings {
		display: grid;
		gap: 3px;
		margin: 0;
		padding: 0;
		list-style: none;
		font-size: 1.06rem;
	}

	.meanings li::before {
		content: '·';
		margin-right: 8px;
		color: var(--cinnabar);
	}

	blockquote {
		margin: 8px 0 0;
		padding: 10px 14px;
		max-width: 48ch;
		border-left: 2px solid var(--sand);
		background: color-mix(in srgb, var(--sand-wash) 40%, transparent);
		border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
		text-align: left;
		display: grid;
		gap: 3px;
	}

	.example-zh {
		font-size: 1.12rem;
		line-height: 1.6;
	}

	.example-en {
		font-size: var(--text-xs);
		color: var(--muted);
	}

	.actions {
		margin-top: 2px;
	}

	.ratings {
		display: grid;
		grid-template-columns: repeat(4, minmax(0, 1fr));
		gap: 8px;
	}

	.rating {
		display: grid;
		gap: 1px;
		justify-items: center;
		min-height: 64px;
		padding: 8px 6px 6px;
		border-radius: var(--radius-sm);
		border: 1px solid var(--line-strong);
		background: var(--card);
		color: var(--ink);
		font-weight: 700;
	}

	.rating small {
		font-size: 0.66rem;
		font-weight: 600;
		color: var(--muted);
	}

	.rating kbd {
		display: none;
	}

	.rating.again {
		border-color: var(--cinnabar);
		color: var(--cinnabar-deep);
	}

	.rating.hard:hover:not(:disabled),
	.rating.again:hover:not(:disabled) {
		background: var(--cinnabar-wash);
	}

	.rating.good {
		background: var(--jade);
		border-color: var(--jade);
		color: var(--white);
	}

	.rating.good small {
		color: var(--white);
	}

	.rating.good:hover:not(:disabled) {
		background: var(--jade-fill-hover);
	}

	.rating.easy {
		background: var(--solid);
		border-color: var(--solid);
		color: var(--on-solid);
	}

	.rating.easy small {
		color: var(--on-solid);
	}

	.rating.easy:hover:not(:disabled) {
		background: var(--solid-hover);
	}

	.rating-label {
		font-family: var(--font-display);
		font-size: 1.06rem;
	}

	kbd {
		display: inline-block;
		padding: 0 5px;
		margin-left: 6px;
		border: 1px solid currentColor;
		border-radius: 4px;
		font-family: var(--font-body);
		font-size: 0.62rem;
		line-height: 1.55;
		opacity: 0.6;
	}

	.card-error {
		margin: 0;
	}

	.done {
		gap: 14px;
		padding: clamp(34px, 7vw, 64px) 20px;
	}

	.done-mark {
		display: grid;
		place-items: center;
		width: 58px;
		height: 58px;
		border-radius: 50%;
		background: var(--jade);
		color: var(--white);
		font-size: 1.7rem;
		font-weight: 700;
	}

	.later-note {
		color: var(--ink-soft);
	}

	.countdown {
		font-weight: 700;
		color: var(--ink);
		font-variant-numeric: tabular-nums;
	}

	.stats {
		display: flex;
		flex-wrap: wrap;
		justify-content: center;
		gap: 10px;
		font-size: var(--text-sm);
		color: var(--muted);
	}

	.stats strong {
		font-family: var(--font-display);
		font-size: 1.25rem;
		color: var(--ink);
		margin-right: 3px;
	}

	.done-actions {
		justify-content: center;
		margin-top: 6px;
	}

	.fetching {
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 10px;
		min-height: 380px;
		color: var(--muted);
		font-size: var(--text-sm);
	}

	.skeleton-chip {
		width: 96px;
		height: 26px;
	}

	.skeleton-word {
		width: 34%;
		height: 120px;
		margin: 40px auto 10px;
	}

	.skeleton-line {
		width: 70%;
		height: 18px;
		margin: 0 auto;
	}

	@media (min-width: 760px) {
		.rating kbd {
			display: inline-block;
		}

		.rating {
			min-height: 76px;
		}
	}

	@media (max-width: 560px) {
		.revise .page-head {
			flex-direction: column;
		}

		.counts {
			justify-content: flex-start;
		}

		.review-card {
			min-height: 0;
		}

		.ratings {
			grid-template-columns: repeat(2, minmax(0, 1fr));
			gap: 8px;
		}
	}

	@media (max-width: 759px) {
		.actions :global(kbd) {
			display: none;
		}
	}
</style>
