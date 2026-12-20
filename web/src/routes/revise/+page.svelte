<script lang="ts">
	import StudyRecap from '$lib/components/StudyRecap.svelte';
	import WarmupOffer from '$lib/components/WarmupOffer.svelte';
	import { confirmed } from '$lib/offline/events';
	import { cardsLabel } from '$lib/recap';
	import { onMount } from 'svelte';
	import { api } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import { audioPlayer } from '$lib/audio.svelte';
	import { formatCountdown } from '$lib/format';
	import { sync } from '$lib/offline/sync.svelte';
	import type { Outcome } from '$lib/offline/events';
	import { isSkill, QUEUE, queueLeft, repeatLater, type ReviewItem } from '$lib/review';
	import type { ReviewQueue, ReviewSummary } from '$lib/types';
	import ExerciseCard from '$lib/components/ExerciseCard.svelte';
	import Icon from '$lib/components/Icon.svelte';
	import WriteCharacter from '$lib/components/WriteCharacter.svelte';
	import Practice from './Practice.svelte';
	import Suggestions from './Suggestions.svelte';
	import WordCard from './WordCard.svelte';

	const TIMES = [
		{ minutes: 5, name: '5 min' },
		{ minutes: 15, name: '15 min' },
		{ minutes: null, name: 'All' }
	];

	let phase = $state<'loading' | 'cards' | 'done' | 'practice' | 'error'>('loading');
	let queue = $state.raw<ReviewQueue | null>(null);
	let items = $state.raw<ReviewItem[]>([]);
	let index = $state(0);
	let answered = $state(0);
	let batch: { id: string; remembered: boolean; saved: Promise<boolean> }[] = [];
	let recap = $state.raw<{ label: string; saved: Promise<boolean>; perfect?: boolean } | null>(null);
	let minutes = $state<number | null>(null);
	let error = $state<string | null>(null);
	let summary = $state<ReviewSummary | null>(null);
	let backAt = $state<number | null>(null);
	let now = $state(Date.now());
	let checking = $state(false);
	let shownAt = Date.now();

	let current = $derived(items[index]);
	let later = $derived(queue?.learning_later.count ?? 0);

	async function load() {
		phase = 'loading';
		error = null;
		try {
			const path = minutes ? `${QUEUE}?minutes=${minutes}` : QUEUE;
			const { data, saved } = await sync.read<ReviewQueue>(path);
			queue = data;
			items = data.items;
			index = 0;
			checking = false;
			const wait = saved ? null : data.learning_later.next_in_seconds;
			backAt = wait === null ? null : Date.now() + wait * 1000;
			shownAt = Date.now();
			if (items.length) phase = 'cards';
			else await finish();
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'Your cards could not be loaded.';
			phase = 'error';
		}
	}

	async function finish(practice?: Promise<boolean>, perfect = false) {
		recap = practice
			? { label: 'Practice complete', saved: practice, perfect }
			: batch.length
				? { label: cardsLabel(batch),
					saved: Promise.all(batch.map(card => card.saved)).then(results => results.every(Boolean)) }
				: null;
		batch = [];
		phase = 'done';
		void appState.load();
		try {
			summary = await api<ReviewSummary>('/api/review/summary');
		} catch {
			summary = null;
		}
	}

	async function diagnose() {
		try {
			const sample = await api<{ items: ReviewItem[] }>('/api/review/diagnostic');
			if (!sample.items.length) return;
			items = sample.items;
			index = 0;
			checking = true;
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'The check could not start.';
		}
	}

	/** Move on at once. The answer is already safe in the outbox. */
	async function advance(forgot: boolean, remembered: boolean, saved: ReturnType<typeof sync.record>) {
		const at = index;
		const item = items[at];
		const id = isSkill(item) ? `skill-${item.skill_card_id}` : `word-${item.user_word_id}`;
		batch.push({ id, remembered, saved: saved.then(confirmed) });
		answered += 1;
		index += 1;
		shownAt = Date.now();
		const last = index >= items.length;
		if (last) phase = 'loading';
		const result = await saved;
		if (!result && forgot) {
			items = repeatLater(items, at);
			phase = 'cards';
		}
		if (queue && !checking) await sync.remember(QUEUE, queueLeft(queue, items.slice(index)));
		// Cards in a short learning step may be due again by now.
		if (last && index >= items.length) {
			if (result) await load();
			else await finish();
		}
	}

	function rateWord(rating: number) {
		if (!current || isSkill(current)) return;
		audioPlayer.stop();
		audioPlayer.cue(rating === 1 ? 'retry' : rating >= 3 ? 'recall' : 'tap');
		void advance(
			rating === 1,
			rating >= 3,
			sync.record({
				review: {
					user_word_id: current.user_word_id,
					rating,
					version: current.version,
					duration_ms: Math.min(3_600_000, Date.now() - shownAt)
				}
			})
		);
	}

	function rateSkill(outcome: Outcome) {
		if (!current || !isSkill(current)) return;
		void advance(
			false,
			outcome.result === 'success' && outcome.assistance === 'none',
			sync.record({
				attempt: {
					...outcome,
					skill: current.skill,
					source: 'review',
					word_id: current.word?.id,
					character: current.character ?? undefined,
					version: current.version
				}
			})
		);
	}

	onMount(() => {
		void load();
		const ticker = setInterval(() => {
			now = Date.now();
			if (phase === 'done' && backAt && now >= backAt && sync.online) {
				backAt = null;
				void load();
			}
		}, 1000);
		return () => {
			clearInterval(ticker);
			audioPlayer.stop();
		};
	});
</script>

<svelte:head>
	<title>Review · laoshi</title>
</svelte:head>

<main class="revise" class:practice-session={phase === 'practice'}>
	<header>
		<a class="btn btn-quiet btn-icon" href="/" aria-label="Leave review"><Icon name="x" size={22} /></a>
		{#if phase === 'cards'}
			<progress max={items.length} value={index} aria-label="Progress"></progress>
			<span class="small muted">{items.length - index} left</span>
		{/if}
	</header>

	{#if phase === 'loading'}
		<div class="wait" aria-busy="true"><span class="spinner"></span></div>
	{:else if phase === 'error'}
		<div class="empty-state">
			<strong>Your cards could not be loaded</strong>
			<p>{error}</p>
			<button class="btn btn-primary" type="button" onclick={load}>Try again</button>
		</div>
	{:else if phase === 'practice'}
		<Practice ondone={finish} />
	{:else if phase === 'done'}
		<section class="done">
			<h1 class="page-title">{answered ? 'Done for now' : 'Nothing is due'}</h1>
			{#if recap}<StudyRecap {...recap} />{/if}
			{#if later > 0 && backAt}
				<p>
					{later}
					{later === 1 ? 'card comes' : 'cards come'} back in {formatCountdown(
						Math.max(0, Math.ceil((backAt - now) / 1000))
					)}.
				</p>
			{/if}
			{#if summary && summary.reviews > 0}
				<p>
					Today: {summary.reviews}
					{summary.reviews === 1 ? 'card' : 'cards'} in {Math.max(1, summary.minutes)} min. You remembered
					{Math.round((1 - (summary.ratings['1'] ?? 0) / summary.reviews) * 100)}%.
				</p>
				{#if summary.hardest.length}
					<p>
						Hardest:
						{#each summary.hardest as word, i (word.id)}{i ? '、' : ''}<a
								href={`/study/word/${word.id}`}
								lang="zh"
								class="cjk">{word.hanzi}</a
							>{/each}
					</p>
				{/if}
			{/if}
			<WarmupOffer />
			<div class="row wrap">
				{#if summary && summary.reviews > 0}
					<button class="btn btn-primary" type="button" onclick={() => (phase = 'practice')}>
						Practise these words
					</button>
				{/if}
				<a class="btn btn-ghost" href="/">Home</a>
			</div>
			<Suggestions />
		</section>
	{:else if current}
		{#if answered === 0 && !checking}
			<div class="start">
				{#if queue?.offer_diagnostic}
					<p class="notice">
						It has been {queue.days_away} days. Nothing is lost.
						<button class="btn btn-ghost btn-sm" type="button" onclick={diagnose}>
							Check a small sample first
						</button>
					</p>
				{/if}
				<div class="times" role="group" aria-label="Time for this review">
					{#each TIMES as time (time.name)}
						<button
							type="button"
							aria-pressed={minutes === time.minutes}
							onclick={() => {
								minutes = time.minutes;
								void load();
							}}>{time.name}</button
						>
					{/each}
				</div>
				{#if queue?.counts.postponed}
					<p class="small muted">
						{queue.counts.postponed} more stay due for next time.
					</p>
				{/if}
			</div>
		{/if}

		{#key `${index}-${current.version}`}
			<section class="card sheet study-card">
				{#if !isSkill(current)}
					<WordCard card={current} onrate={rateWord} />
				{:else if current.skill === 'handwriting' && current.character}
					<WriteCharacter
						character={current.character}
						word={current.word}
						intervals={current.intervals}
						onfinish={rateSkill}
					/>
				{:else if current.exercise}
					<ExerciseCard
						exercise={current.exercise}
						intervals={current.intervals}
						onfinish={rateSkill}
					/>
				{/if}
			</section>
		{/key}
		{#if error}<p class="error-box" role="alert">{error}</p>{/if}
	{/if}
</main>

<style>
	.revise {
		flex: 1;
		display: grid;
		align-content: start;
		gap: 16px;
		width: min(680px, 100%);
		margin: 0 auto;
		padding: calc(10px + var(--safe-top)) var(--gutter) calc(24px + var(--safe-bottom));
	}

	.practice-session {
		width: min(42.5rem, 100%);
	}

	@media (min-width: 1500px) and (min-height: 850px) {
		.practice-session {
			align-content: center;
			grid-template-rows: auto minmax(28rem, auto);
			align-items: start;
		}
	}

	header {
		display: flex;
		align-items: center;
		gap: 14px;
		margin-left: -12px;
	}

	progress {
		flex: 1;
	}

	.wait {
		display: grid;
		place-items: center;
		min-height: 50dvh;
	}

	.sheet {
		padding: clamp(18px, 4vw, 32px);
	}

	.start {
		display: grid;
		gap: 10px;
		justify-items: center;
	}

	.notice {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 8px 14px;
	}

	.times {
		display: flex;
		border: 1px solid var(--line-strong);
		border-radius: var(--radius-sm);
		overflow: hidden;
	}

	.times button {
		min-height: 44px;
		padding: 0 18px;
		border: 0;
		background: transparent;
		font-size: var(--text-sm);
		font-weight: 600;
	}

	.times button[aria-pressed='true'] {
		background: var(--solid);
		color: var(--on-solid);
	}

	.done {
		display: grid;
		gap: 14px;
		padding-top: 24px;
	}

	.done .cjk {
		font-size: 1.2rem;
	}
</style>
