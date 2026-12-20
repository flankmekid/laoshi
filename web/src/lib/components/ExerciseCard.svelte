<script lang="ts">
	import { appState } from '$lib/app.svelte';
	import { audioPlayer } from '$lib/audio.svelte';
	import { matchesProduction } from '$lib/production';
	import GapText from './GapText.svelte';
	import { label } from '$lib/labels';
	import type { Outcome } from '$lib/offline/events';
	import { written } from '$lib/script';
	import type { Exercise } from '$lib/types';
	import Ratings from './Ratings.svelte';
	import SpeakButton from './SpeakButton.svelte';

	let {
		exercise,
		intervals = {},
		rated = true,
		onfinish
	}: {
		exercise: Exercise;
		intervals?: Record<string, number>;
		/** Without a rating the answer is evidence only, and no schedule changes. */
		rated?: boolean;
		/** `checked` is false when only the learner could judge the answer. */
		onfinish: (outcome: Outcome, checked: boolean) => void;
	} = $props();

	const TASK: Record<string, string> = {
		meaning: 'What does it mean?',
		listening: 'Which word do you hear?',
		context: 'Which word fits?',
		pronunciation: 'Say it out loud, then check.',
		production: 'Type hanzi or pinyin. Tones are optional.'
	};
	const OWN = ['fail', 'partial', 'success', 'success'] as const;
	const startedAt = Date.now();

	let chosen = $state<string | null>(null);
	let typed = $state('');
	let hinted = $state(false);
	let answered = $state(false);

	let script = $derived(appState.me?.settings.script);
	let showsWord = $derived(exercise.skill === 'meaning' || exercise.skill === 'pronunciation');
	let right = $derived(
		exercise.options
			? chosen === exercise.answer
			: matchesProduction(typed, exercise.word)
	);
	/** Saying a word aloud has no checked answer. Only the learner can judge it. */
	let checkable = $derived((chosen ?? typed.trim()) !== '');

	function choose(option: string) {
		chosen = option;
		audioPlayer.cue(right ? 'correct' : 'retry');
		answered = true;
	}

	function onkeydown(event: KeyboardEvent) {
		if (answered || (event.target as HTMLElement).closest('input, dialog')) return;
		const option = exercise.options?.[Number(event.key) - 1];
		if (option) {
			event.preventDefault();
			choose(option);
		} else if (exercise.skill === 'pronunciation' && event.key === ' ') {
			event.preventDefault();
			answered = true;
		}
	}

	function finish(rating?: number) {
		const own = rating === undefined ? 'uncertain' : OWN[rating - 1];
		onfinish({
			result: checkable ? (right ? 'success' : 'fail') : own,
			assistance: hinted ? 'hint' : 'none',
			rating: hinted ? undefined : rating,
			duration_ms: Math.min(3_600_000, Date.now() - startedAt)
		}, checkable);
	}
</script>

<svelte:window {onkeydown} />

<div class="exercise">
	<p class="task">{TASK[exercise.skill]}</p>

	{#if exercise.skill === 'listening'}
		<div class="prompt"><SpeakButton text={exercise.answer} name="Hear the word" big /></div>
	{:else}
		<p class="prompt" class:word={showsWord} lang={exercise.skill === 'production' ? 'en' : 'zh'}>
			{#if exercise.skill === 'context'}
				<GapText text={exercise.prompt ?? ''} solution={answered ? exercise.answer : undefined} />
			{:else}
				{showsWord ? written(exercise.word, script) : exercise.prompt}
			{/if}
		</p>
	{/if}

	{#if exercise.hint && !answered}
		{#if hinted}
			<p class="task muted" role="status">{exercise.hint}</p>
		{:else}
			<button class="btn btn-quiet btn-sm hint" type="button" onclick={() => (hinted = true)}>
				Hint
			</button>
		{/if}
	{/if}

	{#if exercise.options}
		<div class="options">
			{#each exercise.options as option, index (option)}
				<button
					type="button"
					class="option"
					class:cjk={exercise.skill !== 'meaning'}
					class:correct={answered && option === exercise.answer}
					class:wrong={answered && option === chosen && !right}
					lang={exercise.skill === 'meaning' ? 'en' : 'zh'}
					disabled={answered}
					onclick={() => choose(option)}
				>
					<kbd>{index + 1}</kbd>{option}
				</button>
			{/each}
		</div>
	{:else if exercise.skill === 'production' && !answered}
		<form
			onsubmit={(event) => {
				event.preventDefault();
				if (checkable) audioPlayer.cue(right ? 'correct' : 'retry');
				answered = true;
			}}
		>
			<label class="sr-only" for="exercise-answer">Your answer in hanzi or pinyin</label>
			<input id="exercise-answer" class="input" placeholder="Hanzi or pinyin" autocomplete="off"
				autocapitalize="none" autocorrect="off" spellcheck="false" bind:value={typed} />
			<button class="btn btn-primary" type="submit">{typed.trim() ? 'Check' : 'Show answer'}</button>
		</form>
	{:else if !answered}
		<button class="btn btn-primary btn-block" type="button" onclick={() => (answered = true)}>
			{label('showAnswer', appState.me?.settings.ui_immersion).main}
		</button>
	{/if}

	{#if answered}
		<div class="answer rise-in" class:study-success={checkable && right} role="status">
			{#if checkable}<strong class:good={right}>{right ? 'Correct' : 'Not this time'}</strong>{/if}
			<div class="solution">
				<span lang="zh" class="cjk">{written(exercise.word, script)}</span>
				{exercise.word.pinyin}
				<SpeakButton text={exercise.word.hanzi} name="Hear the word" />
			</div>
			<p class="muted">{exercise.word.meanings.slice(0, 3).join('; ')}</p>
		</div>
		{#if hinted || !rated}
			<button class="btn btn-primary btn-block" type="button" onclick={() => finish()}>Next</button>
			{#if rated}<p class="task muted small">You used a hint, so the schedule stays as it was.</p>{/if}
		{:else}
			<Ratings {intervals} onrate={finish} />
		{/if}
	{/if}
</div>

<style>
	.exercise {
		display: grid;
		gap: 16px;
	}

	.task {
		text-align: center;
	}

	.prompt {
		text-align: center;
		font-size: 1.4rem;
		line-height: 1.6;
		padding: 12px 0;
	}

	.word {
		font-family: var(--font-cjk-display);
		font-size: clamp(3.4rem, 14vw, 5.5rem);
		line-height: 1.15;
	}

	.hint {
		justify-self: center;
	}

	.options {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr));
		gap: 8px;
	}

	.option {
		display: flex;
		align-items: center;
		gap: 10px;
		min-height: 56px;
		padding: 8px 14px;
		border: 1px solid var(--line-strong);
		border-radius: var(--radius-sm);
		background: var(--card);
		text-align: left;
	}

	.option.cjk {
		font-size: 1.35rem;
	}

	.option:disabled {
		opacity: 1;
	}

	.option.correct {
		border-color: var(--jade);
		background: var(--jade-wash);
	}

	.option.wrong {
		border-color: var(--cinnabar);
		background: var(--cinnabar-wash);
	}

	kbd {
		font: 600 0.75rem var(--font-body);
		color: var(--muted);
	}

	form {
		display: flex;
		gap: 8px;
	}

	form .input {
		font-size: 1.25rem;
	}

	.answer {
		display: grid;
		gap: 4px;
		justify-items: center;
		text-align: center;
	}

	.solution {
		display: flex;
		align-items: center;
		gap: 10px;
		font-size: 1.2rem;
	}

	.solution .cjk {
		font-size: 1.7rem;
	}

	.good {
		color: var(--jade-deep);
	}
</style>
