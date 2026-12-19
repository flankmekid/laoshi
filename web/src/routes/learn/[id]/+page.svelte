<script lang="ts">
	import { page } from '$app/state';
	import { pushState } from '$app/navigation';
	import { audioPlayer } from '$lib/audio.svelte';
	import { loadCharacter, type Character } from '$lib/ink/strokes';
	import type { Lesson, Step } from '$lib/lesson';
	import { sync } from '$lib/offline/sync.svelte';
	import { tokenOf } from '$lib/script';
	import type { LessonCard, Skill } from '$lib/types';
	import { wordPopup } from '$lib/wordpopup.svelte';
	import Icon from '$lib/components/Icon.svelte';
	import Lines from '$lib/components/Lines.svelte';
	import SpeakButton from '$lib/components/SpeakButton.svelte';
	import StrokeDemo from '$lib/components/StrokeDemo.svelte';
	import WriteCharacter from '$lib/components/WriteCharacter.svelte';
	import Choose from './Choose.svelte';
	import Order from './Order.svelte';
	import Roleplay from './Roleplay.svelte';

	let lesson = $state.raw<Lesson | null>(null);
	let error = $state<string | null>(null);
	let at = $state(0);
	let finished = $state(false);
	/** Scored steps, by position. Skipped ones are absent. */
	let results = $state<Record<string, boolean>>({});
	let model = $state.raw<Character | null>(null);
	let writing = $state(false);
	let questionsLeft = $state(0);

	let step = $derived(lesson?.steps[at]);
	let scored = $derived(Object.values(results));
	let waiting = $derived(
		step !== undefined &&
			(step.kind === 'reading'
				? questionsLeft > 0
				: ['choose', 'listen', 'order', 'write', 'roleplay'].includes(step.kind) &&
					results[at] === undefined)
	);

	async function load(id: string) {
		error = null;
		lesson = null;
		finished = false;
		results = {};
		try {
			const [{ data }, { data: path }] = await Promise.all([
				sync.read<Lesson>(`/api/lessons/${id}`),
				sync.read<{ lessons: LessonCard[] }>('/api/lessons')
			]);
			// This device may be further than the server when it worked offline.
			const here = (await sync.recall<number>(`lesson:${id}`)) ?? 0;
			const progress = path.lessons.find((item) => item.id === id)?.progress;
			const there = progress?.status === 'started' ? progress.step : 0;
			lesson = data;
			enter(Math.min(Math.max(here, there), data.steps.length - 1));
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'This lesson could not be opened.';
		}
	}

	$effect(() => {
		const id = page.params.id!;
		void load(id);
		return () => audioPlayer.stop();
	});

	function enter(index: number) {
		at = index;
		writing = false;
		model = null;
		const next = lesson!.steps[index];
		questionsLeft = next.kind === 'reading' ? next.questions.length : 0;
		if (next.kind === 'write') {
			void loadCharacter(next.character).then(
				(found) => (model = found),
				() => (writing = true)
			);
		}
		scrollTo({ top: 0 });
	}

	function save(status: 'started' | 'skipped' | 'complete') {
		void sync.remember(`lesson:${lesson!.id}`, status === 'started' ? at : 0);
		void sync.record({
			lesson: { lesson_id: lesson!.id, step: at, status, results: { ...results } }
		});
	}

	function evidence(skill: Skill, hanzi: string, right: boolean) {
		results[at] = right;
		void sync.record({
			attempt: { skill, source: 'lesson', result: right ? 'success' : 'fail', hanzi }
		});
	}

	function next() {
		audioPlayer.stop();
		if (at === lesson!.steps.length - 1) {
			audioPlayer.cue('finish');
			finished = true;
			return save('complete');
		}
		audioPlayer.cue('tap');
		enter(at + 1);
		save('started');
	}

	const title = (item: Step) => ('title' in item ? item.title : '');
</script>

<svelte:head>
	<title>{lesson?.title ?? 'Lesson'} · laoshi</title>
</svelte:head>

<main class="lesson">
	<header>
		<a class="btn btn-quiet btn-icon" href="/learn" aria-label="Leave the lesson">
			<Icon name="x" size={22} />
		</a>
		{#if lesson && !finished}
			<progress max={lesson.steps.length} value={at} aria-label="Progress"></progress>
			<button class="btn btn-quiet btn-icon" type="button" aria-label="Practice handwriting"
				onclick={() => pushState('', { ...page.state, practiceText: step?.kind === 'write' ? step.character : '' })}>
				<Icon name="brush" size={21} />
			</button>
		{/if}
	</header>

	{#if error}
		<div class="empty-state">
			<strong>This lesson could not be opened</strong>
			<p>{error}</p>
			<button class="btn btn-primary" type="button" onclick={() => load(page.params.id!)}>
				Try again
			</button>
		</div>
	{:else if !lesson || !step}
		<div class="wait" aria-busy="true"><span class="spinner"></span></div>
	{:else if finished}
		<section class="body">
			<h1 class="page-title">You can now do this in Chinese</h1>
			<ul class="points">
				{#each lesson.objectives as objective (objective)}<li>{objective}</li>{/each}
			</ul>
			{#if scored.length}
				<p>{scored.filter(Boolean).length} of {scored.length} exercises right the first time.</p>
			{/if}
			<div class="row wrap">
				<a class="btn btn-primary" href="/learn">Done</a>
				<button
					class="btn btn-ghost"
					type="button"
					onclick={() => {
						finished = false;
						results = {};
						enter(0);
					}}>Repeat it</button
				>
			</div>
		</section>
	{:else}
		{#key at}
			<section class="body rise-in">
				{#if at === 0}
					<h1 class="page-title">{lesson.title_zh} <small>{lesson.title}</small></h1>
				{/if}
				{#if step.kind === 'reading'}
					<h2 class="section-title">Reading · {step.title_en ?? ''} <span lang="zh">{step.title}</span></h2>
					<p class="muted">Read the short passage, then choose an answer below.</p>
				{:else if title(step)}<h2 class="section-title">{title(step)}</h2>{/if}

				{#if step.kind === 'words'}
					<p>{step.note}</p>
					<ul class="words">
						{#each lesson.words as word (word.id)}
							<li>
								<button type="button" onclick={() => wordPopup.show(tokenOf(word))}>
									<span lang="zh" class="cjk">{word.hanzi}</span>
									<span>{word.pinyin}</span>
									<span class="muted small">{word.meanings[0]}</span>
								</button>
								<SpeakButton text={word.hanzi} name={`Hear ${word.hanzi}`} />
							</li>
						{/each}
					</ul>
				{:else if step.kind === 'grammar'}
					<p class="explain">{step.explain}</p>
					<Lines lines={step.examples} source="review" />
				{:else if step.kind === 'choose' || step.kind === 'listen'}
					{@const scoredStep = step}
					{#if step.say}
						<p class="hear"><SpeakButton text={step.say} name="Hear it" big /></p>
					{/if}
					<Choose
						prompt={step.prompt}
						options={step.options}
						answer={step.answer}
						why={step.why}
						onanswer={(right) => evidence(scoredStep.skill, scoredStep.word, right)}
					/>
					{#if step.hint}<p class="muted">{step.hint}</p>{/if}
				{:else if step.kind === 'order'}
					{@const scoredStep = step}
					<Order {step} onanswer={(right) => evidence(scoredStep.skill, scoredStep.word, right)} />
				{:else if step.kind === 'write'}
					{@const character = step.character}
					<p>{step.note}</p>
					{#if !writing}
						<div class="demo">
							{#if model}<StrokeDemo character={model} />{:else}<div class="skeleton square"></div>{/if}
							<button class="btn btn-primary" type="button" onclick={() => (writing = true)}>
								Write it from memory
							</button>
						</div>
					{:else if results[at] === undefined}
						<WriteCharacter
							{character}
							word={lesson.words.find((word) => word.hanzi === step.word)}
							onfinish={(outcome, strokes) => {
								results[at] = outcome.result === 'success';
								void sync.record({
									attempt: { ...outcome, skill: 'handwriting', source: 'lesson', character }
								});
								if (strokes.length) {
									void sync.record({
										ink: {
											id: crypto.randomUUID(),
											mode: outcome.assistance === 'trace' ? 'trace' : 'recall',
											text: character,
											strokes,
											settings: {}
										}
									});
								}
							}}
						/>
					{:else}
						<p role="status">Saved in your Ink gallery.</p>
					{/if}
				{:else if step.kind === 'reading'}
					<Lines lines={step.lines} large />
					{#each step.questions as question (question.prompt)}
						<Choose {...question} onanswer={() => (questionsLeft -= 1)} />
					{/each}
				{:else if step.kind === 'signs'}
					<p>{step.note}</p>
					<ul class="signs">
						{#each step.signs as sign (sign.zh)}
							<li>
								<span lang="zh" class="cjk">{sign.zh}</span>
								<span class="small">{sign.en}</span>
							</li>
						{/each}
					</ul>
				{:else if step.kind === 'roleplay'}
					<Roleplay {step} onfinish={(right) => (results[at] = right)} />
				{:else if step.kind === 'recap'}
					<h2 class="section-title">What to keep</h2>
					<ul class="points">
						{#each step.points as point (point)}<li>{point}</li>{/each}
					</ul>
				{/if}
			</section>
		{/key}
		<footer>
			{#if at > 0}
				<button class="btn btn-quiet" type="button" onclick={() => enter(at - 1)}>Back</button>
			{/if}
			<button class="btn {waiting ? 'btn-quiet' : 'btn-primary'} next" type="button" onclick={next}>
				{waiting ? 'Skip' : at === lesson.steps.length - 1 ? 'Finish' : 'Next'}
			</button>
		</footer>
	{/if}
</main>

<style>
	.lesson {
		flex: 1;
		display: grid;
		grid-template-rows: auto 1fr auto;
		gap: 18px;
		width: min(680px, 100%);
		margin: 0 auto;
		padding: calc(10px + var(--safe-top)) var(--gutter) calc(16px + var(--safe-bottom));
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
	}

	.body {
		display: grid;
		align-content: start;
		gap: 18px;
	}

	h1 small {
		display: block;
		margin-top: 6px;
		font-size: 1.05rem;
		font-weight: 500;
		letter-spacing: 0;
		color: var(--muted);
	}

	.explain {
		max-width: 60ch;
		font-size: 1.08rem;
	}

	.words,
	.signs {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(min(240px, 100%), 1fr));
		gap: 0 20px;
		margin: 0;
		padding: 0;
		list-style: none;
	}

	.words li {
		display: flex;
		align-items: center;
		justify-content: space-between;
		border-bottom: 1px solid var(--line);
	}

	.words button {
		display: grid;
		grid-template-columns: auto auto;
		justify-content: start;
		align-items: baseline;
		gap: 0 12px;
		min-height: 66px;
		padding: 8px 0;
		border: 0;
		background: none;
		text-align: left;
	}

	.words .cjk {
		font-size: 1.5rem;
	}

	.words .small {
		grid-column: 1 / -1;
	}

	.signs {
		grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
		gap: 10px;
	}

	.signs li {
		display: grid;
		justify-items: center;
		gap: 4px;
		padding: 18px 10px;
		border-radius: var(--radius-sm);
		background: var(--jade-fill);
		color: var(--white);
	}

	.signs .cjk {
		font-size: 1.8rem;
		font-weight: 700;
	}

	.hear,
	.demo {
		display: grid;
		justify-items: center;
		gap: 14px;
	}

	.demo > :global(.demo),
	.square {
		width: min(320px, 100%);
	}

	.square {
		aspect-ratio: 1;
	}

	.points {
		display: grid;
		gap: 8px;
		margin: 0;
		padding-left: 1.2em;
		font-size: 1.08rem;
	}

	footer {
		position: sticky;
		bottom: 0;
		display: flex;
		justify-content: space-between;
		padding: 10px 0;
		background: var(--paper);
	}

	.next {
		margin-left: auto;
		min-width: 130px;
	}
</style>
