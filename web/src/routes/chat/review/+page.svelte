<script lang="ts">
	import { onMount, tick } from 'svelte';
	import { api, postJson, ApiError } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import { audioPlayer } from '$lib/audio.svelte';
	import { avatarState } from '$lib/avatar.svelte';
	import type {
		EndPayload,
		Message,
		PracticeGrade,
		PracticePrompt,
		QueueItem,
		SessionInfo,
		ToneReport
	} from '$lib/types';
	import { bandName } from '$lib/format';
	import Avatar from '$lib/components/Avatar.svelte';
	import Icon from '$lib/components/Icon.svelte';
	import TokenText from '$lib/components/TokenText.svelte';
	import ToneFeedback from '$lib/components/ToneFeedback.svelte';
	import VoiceRecorder from '$lib/components/VoiceRecorder.svelte';

	interface QueueCounts {
		due_total: number;
		new_on_deck: number;
		remaining_new: number;
		new_per_day: number;
	}
	interface QueueResponse {
		due: QueueItem[];
		new: QueueItem[];
		counts: QueueCounts;
	}

	const ratings = [
		{ value: 1, label: 'Again', hint: 'Forgot', key: '1', cls: 'again', stat: 'again' },
		{ value: 2, label: 'Hard', hint: 'Tough', key: '2', cls: 'hard', stat: 'hard' },
		{ value: 3, label: 'Good', hint: 'Fine', key: '3', cls: 'good', stat: 'good' },
		{ value: 4, label: 'Easy', hint: 'Simple', key: '4', cls: 'easy', stat: 'easy' }
	] as const;

	type Phase =
		| 'starting'
		| 'cards'
		| 'checking'
		| 'practice-loading'
		| 'practice'
		| 'complete'
		| 'ending'
		| 'ended'
		| 'empty'
		| 'error';

	let phase = $state<Phase>('starting');
	let session = $state<SessionInfo | null>(null);
	let cards = $state<QueueItem[]>([]);
	let index = $state(0);
	let revealed = $state(false);
	let answering = $state(false);
	let shownAt = Date.now();
	let reaction = $state<Message | null>(null);
	let error = $state<string | null>(null);
	let stats = $state({ again: 0, hard: 0, good: 0, easy: 0 });

	let practice = $state<PracticePrompt[]>([]);
	let practiceIndex = $state(0);
	let practiceAnswer = $state('');
	let grading = $state(false);
	let grade = $state<PracticeGrade | null>(null);
	let tones = $state<ToneReport | null>(null);
	let practiceCorrect = $state(0);
	let practiceAnswered = $state(0);
	let endData = $state<EndPayload | null>(null);
	let contentEl = $state<HTMLElement | null>(null);

	let characterName = $derived(appState.me?.character.name || 'laoshi');
	let voiceEnabled = $derived(Boolean(appState.me?.settings.voice_enabled));
	let current = $derived(index < cards.length ? cards[index] : null);
	let currentPrompt = $derived(practice[practiceIndex] ?? null);
	let isLastPrompt = $derived(practiceIndex + 1 >= practice.length);

	let stripText = $derived.by(() => {
		if (phase === 'cards') {
			return reaction
				? ''
				: `Let's warm up with what's due today. Say the meaning, then rate yourself.`;
		}
		if (phase === 'checking') return 'Let me see if there is anything else due…';
		if (phase === 'practice-loading') return "Nice. Now let's use today's words in a few prompts.";
		if (phase === 'practice') {
			return grade
				? 'Good. Read the note and move on when you are ready.'
				: "Answer in English or Chinese. I'll grade the meaning, not just the characters.";
		}
		if (phase === 'complete') return 'Nicely done. Ready to close the lesson?';
		if (phase === 'ending') return 'Saving what I learned about you…';
		return '';
	});

	async function speak(text: string) {
		if (!text.trim()) return;
		try {
			const result = await postJson<{ audio_url: string }>('/api/voice/tts', { text });
			await audioPlayer.play(result.audio_url);
		} catch {
			// Voice is optional; the text is still there.
		}
	}

	async function scrollToContent() {
		await tick();
		contentEl?.scrollIntoView({ behavior: 'smooth', block: 'start' });
	}

	async function begin() {
		phase = 'starting';
		error = null;
		reaction = null;
		stats = { again: 0, hard: 0, good: 0, easy: 0 };
		practice = [];
		practiceIndex = 0;
		grade = null;
		revealed = false;
		avatarState.set('neutral');
		try {
			const queue = await api<QueueResponse>('/api/review/queue');
			if (!queue.due.length && !queue.new.length) {
				phase = 'empty';
				return;
			}
			const created = await postJson<{ session: SessionInfo }>('/api/sessions', {
				kind: 'review'
			});
			session = created.session;
			cards = [...queue.due, ...queue.new];
			index = 0;
			shownAt = Date.now();
			phase = 'cards';
		} catch (cause) {
			error = cause instanceof ApiError ? cause.message : 'Could not start your review.';
			phase = 'error';
		}
	}

	async function rate(rating: number) {
		const card = current;
		if (!card || !session || answering) return;
		answering = true;
		error = null;
		await audioPlayer.unlock();
		try {
			const result = await postJson<{ reaction: Message | null }>(
				`/api/review/answer`,
				{
					user_word_id: card.user_word_id,
					rating,
					duration_ms: Math.min(3_600_000, Date.now() - shownAt),
					session_id: session.id
				}
			);
			const label = ratings.find((item) => item.value === rating)?.stat;
			if (label) stats[label] += 1;
			if (result.reaction) {
				reaction = result.reaction;
				if (result.reaction.expression) {
					avatarState.set(result.reaction.expression, 9000);
				}
				if (result.reaction.audio_url && voiceEnabled) {
					void audioPlayer.play(result.reaction.audio_url);
				}
			}
			index += 1;
			revealed = false;
			shownAt = Date.now();
			if (index >= cards.length) await afterCards();
		} catch (cause) {
			error = cause instanceof ApiError ? cause.message : 'Could not save that answer. Try again.';
		} finally {
			answering = false;
		}
	}

	async function afterCards() {
		phase = 'checking';
		reaction = null;
		try {
			const queue = await api<QueueResponse>('/api/review/queue');
			if (queue.due.length || queue.new.length) {
				cards = [...queue.due, ...queue.new];
				index = 0;
				revealed = false;
				phase = 'cards';
				return;
			}
			await startPractice();
		} catch (cause) {
			error = cause instanceof ApiError ? cause.message : 'Could not check for more cards.';
			phase = 'error';
		}
	}

	async function startPractice() {
		if (!session) return;
		phase = 'practice-loading';
		reaction = null;
		avatarState.set('thinking', 5000);
		void appState.load();
		try {
			const result = await postJson<{ prompts: PracticePrompt[] }>(
				`/api/sessions/${session.id}/practice`
			);
			practice = result.prompts;
			practiceIndex = 0;
			practiceAnswer = '';
			grade = null;
			tones = null;
			practiceCorrect = 0;
			practiceAnswered = 0;
			if (!practice.length) {
				phase = 'complete';
				avatarState.set('proud', 6000);
				return;
			}
			phase = 'practice';
			await scrollToContent();
			if (voiceEnabled) void speak(practice[0].text);
		} catch (cause) {
			error =
				cause instanceof ApiError
					? cause.message
					: 'Could not prepare the practice prompts.';
			phase = 'error';
		}
	}

	function reveal() {
		if (phase === 'cards' && current && !revealed) revealed = true;
	}

	async function submitPractice(spoken?: string, report?: ToneReport | null) {
		const prompt = currentPrompt;
		if (!prompt || !session || grading || grade) return;
		const answer = (spoken ?? practiceAnswer).trim();
		if (!answer) return;
		grading = true;
		error = null;
		tones = report ?? null;
		await audioPlayer.unlock();
		try {
			const result = await postJson<{
				correct: boolean;
				corrected_sentence: string | null;
				mistake_category: string | null;
				note: string;
				feedback: Message;
			}>(`/api/sessions/${session.id}/practice/answer`, {
				index: prompt.index,
				answer
			});
			grade = {
				correct: result.correct,
				corrected_sentence: result.corrected_sentence,
				mistake_category: result.mistake_category,
				note: result.note
			};
			practiceAnswered += 1;
			if (result.correct) practiceCorrect += 1;
			avatarState.set(result.correct ? 'happy' : 'gentle_disappointed', 9000);
			if (voiceEnabled) void speak(result.feedback.text);
		} catch (cause) {
			error =
				cause instanceof ApiError ? cause.message : 'Could not grade that answer. Try again.';
		} finally {
			grading = false;
		}
	}

	async function nextPrompt() {
		if (!grade) return;
		if (practiceIndex + 1 >= practice.length) {
			phase = 'complete';
			avatarState.set('proud', 6000);
			return;
		}
		practiceIndex += 1;
		practiceAnswer = '';
		grade = null;
		tones = null;
		error = null;
		await scrollToContent();
		if (voiceEnabled && currentPrompt) void speak(currentPrompt.text);
	}

	async function finishLesson() {
		if (!session || phase === 'ending' || phase === 'ended') return;
		const previous = phase;
		phase = 'ending';
		error = null;
		try {
			endData = await postJson<EndPayload>(`/api/sessions/${session.id}/end`);
			phase = 'ended';
			avatarState.set('proud', 7000);
			audioPlayer.stop();
			void appState.load();
		} catch (cause) {
			error = cause instanceof ApiError ? cause.message : 'Could not close the lesson. Try again.';
			phase = previous;
		}
	}

	function listenToReaction() {
		if (reaction?.audio_url) {
			void audioPlayer.unlock();
			void audioPlayer.play(reaction.audio_url);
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
		void begin();
		window.addEventListener('keydown', onKeydown);
		return () => {
			window.removeEventListener('keydown', onKeydown);
			avatarState.set('neutral');
			audioPlayer.stop();
		};
	});
</script>

<svelte:head>
	<title>Review with {characterName} · laoshi</title>
</svelte:head>

<main class="review-flow">
	<header class="flow-head">
		<a class="back-link" href="/chat"><Icon name="arrow-left" size={18} /> Chat</a>
		<span class="flow-tag">Review with {characterName}</span>
	</header>

	{#if phase === 'starting'}
		<div class="empty-state">
			<span class="spinner"></span>
			<strong>Gathering today's cards…</strong>
		</div>
	{:else if phase === 'error'}
		<div class="empty-state">
			<strong>Something interrupted the lesson</strong>
			<p>{error}</p>
			<button class="btn btn-primary" type="button" onclick={begin}>Try again</button>
			<a class="btn btn-ghost" href="/chat">Back to chat</a>
		</div>
	{:else if phase === 'empty'}
		<div class="empty-state">
			<strong>Nothing is due right now.</strong>
			<p>
				There are no cards waiting and no new words left for today. A topic chat is a good way
				to keep going.
			</p>
			<div class="row wrap">
				<a class="btn btn-primary" href="/chat/topic">Chat with {characterName}</a>
				<a class="btn btn-ghost" href="/">Back home</a>
			</div>
		</div>
	{:else if phase === 'ended'}
		<section class="ended card">
			<p class="page-kicker">Lesson complete</p>
			<h1 class="page-title">Good work today.</h1>
			{#if endData?.summary}
				<p class="summary">{endData.summary}</p>
			{/if}
			{#if endData?.warning}
				<p class="notice">{endData.warning}</p>
			{/if}
			{#if practice.length}
				<p class="muted small">
					You finished {practiceAnswered} practice prompt{practiceAnswered === 1 ? '' : 's'} and
					got {practiceCorrect} right. The reviewed words have new FSRS schedules.
				</p>
			{/if}
			<div class="row wrap">
				<a class="btn btn-primary" href="/">Back home</a>
				<a class="btn btn-ghost" href="/chat">Choose another session</a>
			</div>
		</section>
	{:else}
		<section class="laoshi-strip" aria-label="{characterName}">
			<div class="strip-avatar"><Avatar /></div>
			<div class="strip-bubble" aria-live="polite">
				{#if phase === 'cards' && reaction}
					<TokenText tokens={reaction.tokens} source="review" />
					{#if reaction.audio_url}
						<button class="listen-btn" type="button" onclick={listenToReaction}>
							<Icon name="volume" size={15} /> Listen
						</button>
					{/if}
				{:else if stripText}
					<p>{stripText}</p>
				{/if}
			</div>
		</section>

		<div id="flow-content" bind:this={contentEl}></div>

		{#if phase === 'checking' || phase === 'practice-loading' || phase === 'ending'}
			<section class="flow-loading card" aria-busy="true">
				<span class="spinner"></span>
				<span>
					{phase === 'checking'
						? 'Checking for a few more cards…'
						: phase === 'practice-loading'
							? 'Writing practice prompts from today’s words…'
							: 'Closing the lesson and saving what matters…'}
				</span>
			</section>
		{:else if phase === 'cards' && current}
			<section class="review-card card" aria-live="polite">
				<div class="card-top">
					<span class="chip chip-band">{bandName(current.word.hsk_band)}</span>
					<span class="chip">{current.reps > 0 ? 'Review' : 'New'}</span>
					<span class="card-pos">{index + 1} / {cards.length}</span>
				</div>

				<div class="face">
					<span class="hanzi cjk-display">{current.word.hanzi}</span>
					{#if !revealed}
						<button class="face-cover" type="button" aria-label="Show the answer" onclick={reveal}></button>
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
								<span class="cjk example-zh">{current.word.example_zh}</span>
								{#if current.word.example_en}<span class="example-en">{current.word.example_en}</span>{/if}
							</blockquote>
						{/if}
					</div>
				{:else}
					<p class="prompt">Say the meaning out loud, then reveal.</p>
				{/if}

				<div class="actions">
					{#if !revealed}
						<button class="btn btn-primary btn-block" type="button" onclick={reveal}>
							Show answer <kbd>space</kbd>
						</button>
					{:else}
						<div class="ratings">
							{#each ratings as rating (rating.value)}
								<button
									class="rating {rating.cls}"
									type="button"
									onclick={() => rate(rating.value)}
									disabled={answering}
								>
									<span class="rating-label">{rating.label}</span>
									<small>{rating.hint}</small>
									<kbd>{rating.key}</kbd>
								</button>
							{/each}
						</div>
					{/if}
				</div>
			</section>
		{:else if phase === 'practice' && currentPrompt}
			<section class="practice-card card">
				<div class="card-top">
					<span class="chip chip-new">Practice</span>
					<span class="card-pos">{practiceIndex + 1} / {practice.length}</span>
					{#if voiceEnabled}
						<button
							class="listen-btn right"
							type="button"
							onclick={() => {
								void audioPlayer.unlock();
								void speak(currentPrompt?.text ?? '');
							}}
						>
							<Icon name="volume" size={15} /> Listen
						</button>
					{/if}
				</div>
				<div class="prompt-text">
					<TokenText tokens={currentPrompt.tokens} source="review" />
				</div>

				{#if grade}
					<div class="grade-result" class:correct={grade.correct}>
						<div class="grade-head">
							<span class="grade-mark">{grade.correct ? '✓' : '!'}</span>
							<span>{grade.correct ? 'Correct' : 'Not quite'}</span>
							{#if grade.mistake_category}<span class="chip">{grade.mistake_category}</span>{/if}
						</div>
						{#if grade.corrected_sentence}
							<p class="corrected cjk">{grade.corrected_sentence}</p>
						{/if}
						{#if grade.note}
							<p class="grade-note">{grade.note}</p>
						{/if}
						<button class="btn btn-primary" type="button" onclick={nextPrompt}>
							{isLastPrompt ? 'Finish practice' : 'Next prompt'}
							<Icon name="chevron-right" size={18} />
						</button>
					</div>
				{:else}
					<form
						class="answer-form"
						onsubmit={(event) => {
							event.preventDefault();
							void submitPractice();
						}}
					>
						<label class="label" for="practice-answer">Your answer</label>
						<textarea
							id="practice-answer"
							class="textarea"
							placeholder="Answer in English or Chinese…"
							bind:value={practiceAnswer}
							disabled={grading}
						></textarea>
						<div class="answer-actions">
							<button
								class="btn btn-primary"
								type="submit"
								disabled={grading || !practiceAnswer.trim()}
							>
								{grading ? 'Checking…' : 'Check answer'}
							</button>
							{#if voiceEnabled}
								<VoiceRecorder
									disabled={grading}
									ontext={(text, report) => submitPractice(text, report)}
								/>
							{/if}
						</div>
					</form>
				{/if}
				{#if tones}
					<ToneFeedback report={tones} />
				{/if}
			</section>
		{:else if phase === 'complete'}
			<section class="complete-card card">
				<p class="page-kicker">Practice done</p>
				<h2 class="section-title">That is the lesson for today.</h2>
				<p class="muted">
					You reviewed {stats.again + stats.hard + stats.good + stats.easy} card{stats.again +
						stats.hard +
						stats.good +
						stats.easy ===
					1
						? ''
						: 's'}
					and answered {practiceAnswered} prompt{practiceAnswered === 1 ? '' : 's'}. Closing the
					session saves a short summary and any lasting notes about how you study.
				</p>
				<button class="btn btn-primary" type="button" onclick={finishLesson}>
					Finish lesson
				</button>
			</section>
		{/if}

		{#if error}
			<p class="error-box flow-error" role="alert">{error}</p>
		{/if}
	{/if}
</main>

<style>
	.review-flow {
		width: min(880px, 100%);
		margin: 0 auto;
		padding: calc(14px + var(--safe-top)) var(--gutter) 44px;
		display: grid;
		gap: 10px;
		align-content: start;
	}

	.flow-head {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 12px;
		margin-bottom: 2px;
	}

	.flow-head .back-link {
		margin-left: -8px;
	}

	.flow-tag {
		font-family: var(--font-display);
		font-style: italic;
		font-size: var(--text-base);
		color: var(--muted);
	}

	.laoshi-strip {
		display: grid;
		grid-template-columns: 106px minmax(0, 1fr);
		align-items: end;
		gap: 12px;
		margin-top: 2px;
	}

	.strip-avatar {
		width: 106px;
	}

	.strip-bubble {
		position: relative;
		padding: 14px 16px;
		margin-bottom: 16px;
		background: var(--card-bright);
		border: 1px solid var(--line);
		border-radius: var(--radius-lg) var(--radius-lg) var(--radius-lg) 4px;
		box-shadow: var(--shadow);
		font-size: 1.02rem;
	}

	.strip-bubble p {
		line-height: 1.55;
	}

	.listen-btn {
		display: inline-flex;
		align-items: center;
		gap: 6px;
		min-height: 44px;
		margin-top: 8px;
		padding: 0 10px;
		border: 1px solid var(--line);
		border-radius: 999px;
		background: transparent;
		color: var(--jade-deep);
		font-size: var(--text-xs);
		font-weight: 700;
	}

	.listen-btn.right {
		margin: 0 0 0 auto;
	}

	.listen-btn:hover {
		background: var(--jade-wash);
	}

	#flow-content {
		scroll-margin-top: 14px;
	}

	.review-card {
		width: min(640px, 100%);
		margin: 0 auto;
		padding: clamp(18px, 3.5vw, 30px);
		display: grid;
		gap: 14px;
		min-height: 0;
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
		min-height: 168px;
		padding: 2px 0;
	}

	.hanzi {
		font-family: var(--font-cjk-display);
		font-size: clamp(3.8rem, 12vw, 6rem);
		line-height: 1.05;
		letter-spacing: 0.04em;
	}

	.face-cover {
		position: absolute;
		inset: -10px;
		border: 0;
		border-radius: var(--radius-lg);
		background: transparent;
		cursor: pointer;
	}

	.face-cover:hover {
		background: rgba(46, 107, 91, 0.045);
	}

	.prompt {
		text-align: center;
		color: var(--muted);
		font-size: var(--text-sm);
		margin-top: -6px;
	}

	.answer {
		display: grid;
		gap: 8px;
		justify-items: center;
		text-align: center;
	}

	.pinyin {
		font-family: var(--font-display);
		font-style: italic;
		font-size: 1.3rem;
		color: var(--cinnabar-deep);
	}

	.meanings {
		display: grid;
		gap: 2px;
		margin: 0;
		padding: 0;
		list-style: none;
		font-size: 1.04rem;
	}

	.meanings li::before {
		content: '·';
		margin-right: 8px;
		color: var(--cinnabar);
	}

	blockquote {
		margin: 6px 0 0;
		padding: 9px 13px;
		max-width: 46ch;
		border-left: 2px solid var(--sand);
		background: rgba(242, 229, 202, 0.4);
		border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
		text-align: left;
		display: grid;
		gap: 2px;
	}

	.example-zh {
		font-size: 1.1rem;
		line-height: 1.55;
	}

	.example-en {
		font-size: var(--text-xs);
		color: var(--muted);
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
		min-height: 62px;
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
		color: rgba(255, 255, 255, 0.75);
	}

	.rating.good:hover:not(:disabled) {
		background: var(--jade-deep);
	}

	.rating.easy {
		background: var(--ink);
		border-color: var(--ink);
		color: var(--white);
	}

	.rating.easy small {
		color: rgba(255, 255, 255, 0.72);
	}

	.rating.easy:hover:not(:disabled) {
		background: #14170f;
	}

	.rating-label {
		font-family: var(--font-display);
		font-size: 1.04rem;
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

	.practice-card {
		width: min(700px, 100%);
		margin: 0 auto;
		padding: clamp(18px, 3.5vw, 30px);
		display: grid;
		gap: 14px;
	}

	.prompt-text {
		padding: 14px 16px;
		border: 1px dashed var(--line-strong);
		border-radius: var(--radius-sm);
		background: rgba(255, 250, 241, 0.65);
		font-size: 1.08rem;
	}

	.answer-form {
		display: grid;
		gap: 8px;
	}

	.answer-actions {
		display: flex;
		flex-wrap: wrap;
		align-items: start;
		gap: 12px;
	}

	.grade-result {
		display: grid;
		gap: 8px;
		padding: 14px 16px;
		border-radius: var(--radius-sm);
		border: 1px solid var(--line-strong);
		background: rgba(255, 250, 241, 0.65);
	}

	.grade-result.correct {
		border-color: var(--jade);
		background: var(--jade-wash);
	}

	.grade-head {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 8px;
		font-family: var(--font-display);
		font-size: 1.25rem;
		font-weight: 600;
	}

	.grade-mark {
		display: grid;
		place-items: center;
		width: 28px;
		height: 28px;
		border-radius: 50%;
		background: var(--ink);
		color: var(--white);
		font-family: var(--font-body);
		font-size: 0.85rem;
	}

	.correct .grade-mark {
		background: var(--jade);
	}

	.corrected {
		font-size: 1.15rem;
		padding-left: 10px;
		border-left: 3px solid var(--cinnabar);
	}

	.grade-note {
		font-size: var(--text-sm);
		color: var(--ink-soft);
	}

	.grade-result .btn {
		justify-self: start;
		margin-top: 4px;
	}

	.complete-card,
	.ended {
		width: min(640px, 100%);
		margin: 0 auto;
		display: grid;
		gap: 14px;
		padding: clamp(20px, 4vw, 32px);
	}

	.ended {
		margin-top: 10px;
	}

	.summary {
		font-size: 1.04rem;
		color: var(--ink-soft);
		line-height: 1.65;
	}

	.flow-loading {
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 10px;
		width: min(640px, 100%);
		margin: 0 auto;
		min-height: 180px;
		color: var(--muted);
		font-size: var(--text-sm);
	}

	.flow-error {
		width: min(700px, 100%);
		margin: 0 auto;
	}

	@media (max-width: 600px) {
		.laoshi-strip {
			grid-template-columns: 82px minmax(0, 1fr);
			gap: 8px;
		}

		.strip-avatar {
			width: 82px;
		}

		.strip-bubble {
			margin-bottom: 10px;
			padding: 12px 13px;
			font-size: 0.96rem;
		}

		.ratings {
			grid-template-columns: repeat(2, minmax(0, 1fr));
		}
	}

	@media (min-width: 760px) {
		.rating kbd {
			display: inline-block;
		}

		.rating {
			min-height: 74px;
		}
	}

	@media (max-width: 759px) {
		.review-card :global(kbd) {
			display: none;
		}
	}
</style>
