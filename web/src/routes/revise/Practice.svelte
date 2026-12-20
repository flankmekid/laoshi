<script lang="ts">
	import { audioPlayer } from '$lib/audio.svelte';
	import { confirmed } from '$lib/offline/events';
	import { isPerfect, type Checked } from '$lib/recap';
	import { onMount } from 'svelte';
	import { postJson } from '$lib/api';
	import { avatarState } from '$lib/avatar.svelte';
	import { sync } from '$lib/offline/sync.svelte';
	import type { Outcome } from '$lib/offline/events';
	import type { Exercise, PracticeFeedback, Token } from '$lib/types';
	import ExerciseCard from '$lib/components/ExerciseCard.svelte';
	import TokenText from '$lib/components/TokenText.svelte';

	let { ondone }: { ondone: (saved?: Promise<boolean>, perfect?: boolean) => void } = $props();

	interface Prompt {
		index: number;
		text: string;
		tokens: Token[];
	}

	let sessionId = '';
	const attempts: Promise<boolean>[] = [];
	const answers: Checked[] = [];
	let exercises = $state.raw<Exercise[]>([]);
	let prompts = $state.raw<Prompt[]>([]);
	let notice = $state<string | null>(null);
	let status = $state<'loading' | 'ready' | 'failed'>('loading');
	let error = $state<string | null>(null);
	let step = $state(0);
	let draft = $state('');
	let grading = $state(false);
	let feedback = $state<PracticeFeedback | null>(null);

	let total = $derived(exercises.length + prompts.length);
	let exercise = $derived(exercises[step]);
	let prompt = $derived(prompts[step - exercises.length]);

	async function load() {
		status = 'loading';
		try {
			const { session } = await postJson<{ session: { id: string } }>('/api/sessions');
			sessionId = session.id;
			const set = await postJson<{ exercises: Exercise[]; prompts: Prompt[]; notice?: string }>(
				`/api/sessions/${sessionId}/practice`
			);
			exercises = set.exercises;
			prompts = set.prompts;
			notice = set.notice ?? null;
			status = 'ready';
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'Practice could not start.';
			status = 'failed';
		}
	}

	async function next() {
		draft = '';
		feedback = null;
		error = null;
		step += 1;
		if (step < total) return;
		const completed = answers.length > 0;
		if (completed) avatarState.set('proud', 6000);
		const ended = postJson(`/api/sessions/${sessionId}/end`).then(() => true, () => false);
		if (!completed) return ondone();
		ondone(
			Promise.all([...attempts, ended]).then(results => results.every(Boolean)),
			isPerfect(answers, total - answers.length)
		);
	}

	function answered(outcome: Outcome, checked: boolean) {
		answers.push({ outcome, checked });
		attempts.push(sync.record({
			attempt: {
				...outcome,
				skill: exercise.skill,
				source: 'practice',
				word_id: exercise.word_id,
				session_id: sessionId
			}
		}).then(confirmed));
		void next();
	}

	async function send(event: SubmitEvent) {
		event.preventDefault();
		if (!draft.trim() || grading) return;
		grading = true;
		error = null;
		try {
			feedback = await postJson<PracticeFeedback>(`/api/sessions/${sessionId}/practice/answer`, {
				index: prompt.index,
				answer: draft.trim()
			});
			answers.push({ outcome: { result: feedback.correct ? 'success' : 'fail', assistance: 'none' }, checked: true });
			audioPlayer.cue(feedback.correct ? 'correct' : 'retry');
			avatarState.set(feedback.correct ? 'happy' : 'gentle_disappointed', 6000);
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'That answer could not be checked.';
		} finally {
			grading = false;
		}
	}

	onMount(load);
</script>

{#if status === 'loading'}
	<p class="row muted"><span class="spinner"></span> Choosing exercises from today's words</p>
{:else if status === 'failed'}
	<div class="empty-state">
		<strong>Practice could not start</strong>
		<p>{error}</p>
		<button class="btn btn-primary" type="button" onclick={load}>Try again</button>
		<button class="btn btn-quiet" type="button" onclick={() => ondone()}>Finish</button>
	</div>
{:else if !total}
	<div class="empty-state">
		<strong>Review a few cards first</strong>
		<p>Practice uses the words you reviewed today.</p>
		<button class="btn btn-primary" type="button" onclick={() => ondone()}>Back</button>
	</div>
{:else}
	<div class="practice">
		<div class="row">
			<progress max={total} value={step + Number(!!feedback)} aria-label="Practice progress"></progress>
			<span class="muted small">{step + 1}/{total}</span>
		</div>
		{#if notice}<p class="notice">{notice}</p>{/if}
		{#key step}
			{#if exercise}
				<ExerciseCard {exercise} onfinish={answered} />
			{:else if prompt}
				<p class="prompt"><TokenText tokens={prompt.tokens} /></p>
				<form onsubmit={send}>
					<label class="label" for="practice-answer">Your answer in Chinese</label>
					<textarea
						id="practice-answer"
						class="textarea"
						lang="zh"
						maxlength="2000"
						bind:value={draft}
						disabled={grading || feedback !== null}
					></textarea>
					{#if !feedback}
						<button class="btn btn-primary" type="submit" disabled={grading || !draft.trim()}>
							{grading ? 'Checking' : 'Check'}
						</button>
					{/if}
				</form>
				{#if error}<p class="error-box" role="alert">{error}</p>{/if}
				{#if feedback}
					<div class="feedback rise-in" class:study-success={feedback.correct} role="status">
						<strong>{feedback.correct ? 'That works.' : 'Almost.'}</strong>
						{#if feedback.corrected_sentence}
							<p lang="zh" class="cjk">{feedback.corrected_sentence}</p>
						{/if}
						{#if feedback.note}<p class="muted">{feedback.note}</p>{/if}
					</div>
					<button class="btn btn-primary btn-block" type="button" onclick={next}>Next</button>
				{:else}
					<button class="btn btn-quiet btn-sm" type="button" disabled={grading} onclick={next}>Skip</button>
				{/if}
			{/if}
		{/key}
	</div>
{/if}

<style>
	.practice,
	form,
	.feedback {
		display: grid;
		gap: 14px;
	}

	.feedback {
		gap: 4px;
	}

	.textarea {
		min-height: 6.875rem;
		font-size: 1.125rem;
	}

	.prompt,
	.feedback .cjk {
		font-size: 1.25rem;
	}
</style>
