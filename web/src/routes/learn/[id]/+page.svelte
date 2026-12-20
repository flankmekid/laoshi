<script lang="ts">
	import StudyRecap from '$lib/components/StudyRecap.svelte';
	import { confirmed } from '$lib/offline/events';
	import { PERFECT_FROM } from '$lib/recap';
	import { page } from '$app/state';
	import { pushState } from '$app/navigation';
	import { audioPlayer } from '$lib/audio.svelte';
	import { loadCharacter, type Character } from '$lib/ink/strokes';
	import { stepAt, wordGroups, type Lesson, type Step } from '$lib/lesson';
	import { bandName } from '$lib/format';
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
	let completion = $state.raw<Promise<boolean>>();
	/** Scored steps, by step id. Skipped ones are absent. */
	let results = $state<Record<string, boolean>>({});
	/** Going through the lesson a second time is practice, not a first try. */
	let repeated = $state(false);
	let model = $state.raw<Character | null>(null);
	let stage = $state<'watch' | 'trace' | 'recall'>('watch');
	let questionsLeft = $state(0);

	let step = $derived(lesson?.steps[at]);
	let key = $derived(step?.id ?? String(at));
	/** Between two parts, where stopping is a fine idea. */
	let resting = $state(false);
	let parts = $derived(lesson?.steps.flatMap((item) => item.part ?? []) ?? []);
	let part = $derived(lesson?.steps.slice(0, at + 1).filter((item) => item.part).length ?? 0);
	let group = $state(0);
	let groups = $derived(lesson && step?.kind === 'words' ? wordGroups(lesson.words, step.words) : []);
	let scored = $derived(Object.values(results));
	let correct = $derived(scored.filter(Boolean).length);
	let checks = $derived(lesson?.steps.filter((item) => ['choose', 'listen', 'order'].includes(item.kind)) ?? []);
	let perfect = $derived(!repeated && checks.length >= PERFECT_FROM &&
		checks.every((item) => results[item.id ?? '']) && !scored.includes(false));
	let shaky = $derived(correct < scored.length * 0.7);
	let waiting = $derived(
		step !== undefined &&
			(step.kind === 'reading'
				? questionsLeft > 0
				: ['choose', 'listen', 'order', 'write', 'roleplay'].includes(step.kind) &&
					results[key] === undefined)
	);

	async function load(id: string) {
		error = null;
		lesson = null;
		finished = false;
		resting = false;
		repeated = false;
		results = {};
		try {
			const [{ data }, { data: path }] = await Promise.all([
				sync.read<Lesson>(`/api/lessons/${id}`),
				sync.read<{ lessons: LessonCard[] }>('/api/lessons')
			]);
			// This device may be further than the server when it worked offline.
			const here = await sync.recall<string | number>(`lesson:${id}`);
			const progress = path.lessons.find((item) => item.id === id)?.progress;
			const there = progress?.status === 'started' ? (progress.step_id ?? progress.step) : undefined;
			lesson = data;
			enter(Math.max(stepAt(data, here), stepAt(data, there)));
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
		group = 0;
		stage = 'watch';
		model = null;
		const next = lesson!.steps[index];
		questionsLeft = next.kind === 'reading' ? next.questions.length : 0;
		if (next.kind === 'write') {
			void loadCharacter(next.character).then(
				(found) => {
					model = found;
					if (!found) stage = 'recall';
				},
				() => (stage = 'recall')
			);
		}
		scrollTo({ top: 0 });
	}

	function save(status: 'started' | 'skipped' | 'complete') {
		void sync.remember(`lesson:${lesson!.id}`, status === 'started' ? (step!.id ?? at) : 0);
		return sync.record({
			lesson: { lesson_id: lesson!.id, step: at, step_id: step!.id, status, results: { ...results } }
		});
	}

	function evidence(skill: Skill, hanzi: string, right: boolean) {
		results[key] = right;
		void sync.record({
			attempt: { skill, source: 'lesson', result: right ? 'success' : 'fail', hanzi }
		});
	}

	function next() {
		audioPlayer.stop();
		if (group + 1 < groups.length) {
			group += 1;
			scrollTo({ top: 0 });
			return;
		}
		if (at === lesson!.steps.length - 1) {
			completion = save('complete').then(confirmed);
			finished = true;
			return;
		}
		audioPlayer.cue('tap');
		enter(at + 1);
		save('started');
		resting = !!step?.part;
	}

	function back() {
		audioPlayer.stop();
		if (group > 0) group -= 1;
		else {
			enter(at - 1);
			group = Math.max(0, groups.length - 1);
		}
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
			<progress max={lesson.steps.length} value={at + group / Math.max(1, groups.length)} aria-label="Progress"></progress>
			<span class="small muted">{at + 1} / {lesson.steps.length}</span>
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
			<h1 class="page-title">
				{!scored.length ? 'Lesson finished' : shaky ? 'Worth another go' : 'You can now do this in Chinese'}
			</h1>
			{#if completion}<StudyRecap label="Lesson complete" saved={completion} {perfect} />{/if}
			{#if !scored.length || shaky}<p>This lesson was about:</p>{/if}
			<ul class="points">
				{#each lesson.objectives as objective (objective)}<li>{objective}</li>{/each}
			</ul>
			{#if scored.length}
				<p>{correct} of {scored.length} exercises right the first time.</p>
			{/if}
			<div class="row wrap">
				<a class="btn {shaky ? 'btn-ghost' : 'btn-primary'}" href="/learn">Done</a>
				<button
					class="btn {shaky ? 'btn-primary' : 'btn-ghost'}"
					type="button"
					onclick={() => {
						finished = false;
						repeated = true;
						results = {};
						enter(0);
					}}>Repeat it</button
				>
			</div>
		</section>
	{:else if resting}
		<section class="body rise-in">
			<p class="small muted">Part {part - 1} of {parts.length} done</p>
			<h1 class="page-title">Next: {step.part}</h1>
			<p>Your place is saved, so this is a good spot to stop.</p>
			<div class="row wrap">
				<button class="btn btn-primary" type="button" onclick={() => (resting = false)}>Keep going</button>
				<a class="btn btn-ghost" href="/learn">Stop here</a>
			</div>
		</section>
	{:else}
		{#key at}
			<section class="body rise-in">
				{#if parts.length}
					<p class="small muted">Part {part} of {parts.length} · {parts[part - 1]}</p>
				{/if}
				{#if at === 0}
					<h1 class="page-title">{lesson.title_zh} <small>{lesson.title}</small></h1>
				{/if}
				{#if step.kind === 'reading'}
					<h2 class="section-title">Reading · {step.title_en ?? ''} <span lang="zh">{step.title}</span></h2>
					<p class="muted">Read the short passage, then choose an answer below.</p>
				{:else if title(step)}<h2 class="section-title">{title(step)}</h2>{/if}

				{#if step.kind === 'words'}
					<p>{step.note}</p>
					{#if groups.length > 1}
						<p class="small muted" role="status">Set {group + 1} of {groups.length}</p>
					{/if}
					<ul class="words">
						{#each groups[group] ?? [] as word (word.id)}
							<li>
								<button type="button" onclick={() => wordPopup.show(tokenOf(word))}>
									<span lang="zh" class="cjk">{word.hanzi}</span>
									<span>{word.pinyin}</span>
									<span class="muted small">
										{word.meanings[0]}{#if (word.hsk_band ?? 0) > (lesson.band ?? 7)}
											· {bandName(word.hsk_band!)} word{/if}
									</span>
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
					<!-- The note prints the character, so it stays hidden during recall. -->
					{#if stage !== 'recall' || results[key] !== undefined}<p>{step.note}</p>{/if}
					{#if stage === 'watch'}
						<div class="demo">
							{#if model}<StrokeDemo character={model} />{:else}<div class="skeleton square"></div>{/if}
							<button class="btn btn-primary" type="button" onclick={() => (stage = 'trace')}>
								Write it yourself
							</button>
						</div>
					{:else if results[key] === undefined}
						<h2 class="section-title">{stage === 'trace' ? 'Trace it first' : 'Now from memory'}</h2>
						{#key stage}
							<WriteCharacter
								{character}
								word={lesson.words.find((word) => word.hanzi === step.word)}
								trace={stage === 'trace'}
								onfinish={(outcome, strokes) => {
									if (stage === 'trace') stage = 'recall';
									else results[key] = outcome.result === 'success';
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
						{/key}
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
					<Roleplay {step} lessonId={lesson.id} onfinish={(right) => {
						results[key] = right;
						save('started');
					}} />
				{:else if step.kind === 'recap'}
					<h2 class="section-title">What to keep</h2>
					<ul class="points">
						{#each step.points as point (point)}<li>{point}</li>{/each}
					</ul>
				{/if}
			</section>
		{/key}
		<footer>
			{#if at > 0 || group > 0}
				<button class="btn btn-quiet" type="button" onclick={back}>Back</button>
			{/if}
			<button class="btn {waiting ? 'btn-quiet' : 'btn-primary'} next" type="button" onclick={next}>
				{waiting ? 'Skip' : group + 1 < groups.length ? 'Next set' : at === lesson.steps.length - 1 ? 'Finish' : 'Next'}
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
		width: min(42.5rem, 100%);
		margin: 0 auto;
		padding: calc(10px + var(--safe-top)) var(--gutter) calc(16px + var(--safe-bottom));
	}

	@media (min-width: 1500px) and (min-height: 850px) {
		.lesson {
			grid-template-rows: auto minmax(28rem, auto) auto;
			align-content: center;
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
		min-width: 0;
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
		grid-template-columns: repeat(auto-fill, minmax(min(15rem, 100%), 1fr));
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
		grid-template-columns: repeat(auto-fill, minmax(8.75rem, 1fr));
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
		width: min(20rem, 100%);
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
