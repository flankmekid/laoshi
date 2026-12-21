<script lang="ts">
	import { onMount } from 'svelte';
	import { appState } from '$lib/app.svelte';
	import { bandName } from '$lib/format';
	import { suggestedLesson } from '$lib/next';
	import Recall from './Recall.svelte';
	import { downloadAll, type DownloadState } from '$lib/offline/download';
	import { sync } from '$lib/offline/sync.svelte';
	import type { LessonCard, ReadingCard } from '$lib/types';
	import Icon from '$lib/components/Icon.svelte';

	let lessons = $state<LessonCard[]>([]);
	let readings = $state<ReadingCard[]>([]);
	let loading = $state(true);
	let error = $state<string | null>(null);
	let withAudio = $state(false);
	let download = $state<DownloadState | null>(null);
	let downloading = $state(false);
	let downloadError = $state<string | null>(null);

	let bands = $derived([...new Set(lessons.map((lesson) => lesson.band ?? 1))].sort((a, b) => a - b));
	let choice = $state<number>();
	let recommended = $derived(Math.max(1, appState.me?.estimate.level ?? 1));
	let band = $derived(choice ?? suggestedLesson(lessons, recommended)?.band ?? bands[0]);
	let path = $derived(lessons.filter((lesson) => (lesson.band ?? 1) === band));
	let current = $derived(suggestedLesson(path, band));
	let done = $derived(path.filter((lesson) => lesson.progress?.status === 'complete').length);

	async function load() {
		loading = true;
		error = null;
		try {
			const [path, shelf] = await Promise.all([
				sync.read<{ lessons: LessonCard[] }>('/api/lessons'),
				sync.read<{ readings: ReadingCard[] }>('/api/readings')
			]);
			lessons = path.data.lessons;
			readings = shelf.data.readings;
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'The lessons could not be loaded.';
		} finally {
			loading = false;
		}
	}

	function place({ progress, steps }: LessonCard) {
		return progress?.part
			? `Part ${progress.part.number} of ${progress.part.of} · ${progress.part.title}`
			: `Step ${(progress?.step ?? 0) + 1} of ${steps}`;
	}

	function skip(lesson: LessonCard) {
		choice = band;
		const status = lesson.progress?.status === 'skipped' ? 'started' : 'skipped';
		lesson.progress = { ...lesson.progress, status, step: lesson.progress?.step ?? 0 };
		const { step, step_id } = lesson.progress;
		void sync.record({ lesson: { lesson_id: lesson.id, step, step_id, status } });
	}

	async function save() {
		downloading = true;
		downloadError = null;
		try {
			download = await downloadAll(withAudio, (state) => (download = state));
		} catch (cause) {
			download = null;
			downloadError = cause instanceof Error ? cause.message : 'The download stopped.';
		} finally {
			downloading = false;
		}
	}

	onMount(load);
</script>

<svelte:head>
	<title>Learn · laoshi</title>
</svelte:head>

<main class="page learn">
	<header>
		<h1 class="page-title">Learn</h1>
		{#if bands.length}
			<select class="select" aria-label="Lesson level" value={band}
				onchange={(event) => (choice = Number(event.currentTarget.value))}>
				{#each bands as level (level)}
					<option value={level}>{bandName(level)}</option>
				{/each}
			</select>
		{/if}
	</header>

	{#if error}
		<p class="error-box" role="alert">
			{error}
			<button class="btn btn-quiet btn-sm" type="button" onclick={load}>Try again</button>
		</p>
	{:else if loading}
		<div class="skeleton" style="height: 260px"></div>
	{:else}
		{#if current}
			<a class="resume" href={`/learn/${current.id}`}>
				<span class="small">{current.progress ? 'Continue' : 'Start'} · {place(current)}</span>
				<strong class="section-title">{current.title}</strong>
				<Icon name="chevron-right" size={24} />
			</a>
		{/if}
		<a class="btn btn-quiet" href="/notebook">Notebook</a>
		<Recall {lessons} />
		<section aria-labelledby="lessons">
			<header>
				<h2 class="section-title" id="lessons">{bandName(band)} path</h2>
				<span class="small muted" role="status">{done} of {path.length} done</span>
			</header>
			<ol class="lessons">
				{#each path as lesson, index (lesson.id)}
					<li class:past={lesson.progress?.status === 'complete'} class:active={lesson.id === current?.id}>
						<span class="marker" aria-hidden="true">{lesson.progress?.status === 'complete' ? '✓' : index + 1}</span>
						<a href={`/learn/${lesson.id}`}>
							<span class="zh cjk-display" lang="zh">{lesson.title_zh}</span>
							<span>
								<strong>{lesson.title}</strong>
								<span class="muted small">{lesson.summary}</span>
								<span class="small">
									{lesson.minutes} min · {lesson.progress?.status === 'started'
										? place(lesson)
										: lesson.progress?.status === 'complete' ? 'Done' : lesson.progress?.status === 'skipped' ? 'Skipped' : `${lesson.steps} steps`}
								</span>
							</span>
						</a>
						{#if lesson.progress?.status !== 'complete'}
							<button class="btn btn-quiet btn-sm" type="button" onclick={() => skip(lesson)}>
								{lesson.progress?.status === 'skipped' ? 'Restore' : 'Skip'}
							</button>
						{/if}
					</li>
					{#if lesson.id === 'introductions' || lesson.id === 'city-navigation'}
						<li><span class="marker" aria-hidden="true">文</span>
							<a href={`/stories?chapter=${lesson.id === 'introductions' ? 'p01' : 'a01'}`}><strong>Story checkpoint</strong><span class="muted small">Check progress or try a short assessment</span></a>
						</li>
					{/if}
				{/each}
			</ol>
		</section>

		<section aria-labelledby="readings">
			<h2 class="section-title" id="readings">Poems and short texts</h2>
			<ul class="shelf">
				{#each readings as reading (reading.id)}
					<li>
						<a href={`/learn/read/${reading.id}`}>
							<span class="cjk-display vertical" lang="zh">{reading.title}</span>
							<span class="small">{reading.title_en}</span>
							{#if reading.author}<span class="small muted" lang="zh">{reading.author}</span>{/if}
						</a>
					</li>
				{/each}
			</ul>
		</section>
	{/if}

	<section aria-labelledby="more">
		<h2 class="section-title" id="more">Words and your own material</h2>
		<ul class="links">
			<li>
				<a href="/study">
					<strong>Dictionary and {appState.me?.estimate.label ?? 'HSK'} words</strong>
					<span class="muted small">Search, see what you know, take a band test</span>
				</a>
			</li>
			<li>
				<a href="/study/reader">
					<strong>A text written for you</strong>
					<span class="muted small">Pick a topic and read it at your level</span>
				</a>
			</li>
			<li>
				<a href="/learn/sentence">
					<strong>Take a sentence apart</strong>
					<span class="muted small">Paste anything in Chinese</span>
				</a>
			</li>
			<li>
				<a href="/study/import">
					<strong>Words from a PDF page</strong>
					<span class="muted small">Add textbook vocabulary to your deck</span>
				</a>
			</li>
		</ul>
	</section>

	<section aria-labelledby="offline">
		<h2 class="section-title" id="offline">Use it without a connection</h2>
		<p class="muted small">
			Saves your cards, all lessons, texts and stroke drawings on this device. Signing out deletes
			them.
		</p>
		<label class="audio">
			<input type="checkbox" bind:checked={withAudio} disabled={downloading} />
			Also save the sound. New recordings count towards the daily limit.
		</label>
		<div class="row wrap">
			<button
				class="btn btn-ghost"
				type="button"
				disabled={downloading || !sync.online}
				onclick={save}
			>
				<Icon name="download" size={19} />
				{downloading ? 'Saving' : 'Save on this device'}
			</button>
			{#if download}
				{#if downloading}
					<progress max={download.total} value={download.done} aria-label="Download"></progress>
				{:else}
					<span role="status">
						Saved.{download.silent ? ` ${download.silent} recordings were not available.` : ''}
					</span>
				{/if}
			{/if}
		</div>
		{#if downloadError}<p class="error-box" role="alert">{downloadError}</p>{/if}
	</section>
</main>

<style>
	.learn,
	section {
		display: grid;
		grid-template-columns: minmax(0, 1fr);
		gap: 14px;
	}

	.learn {
		gap: 24px;
		max-width: 860px;
	}

	header {
		display: flex;
		flex-wrap: wrap;
		gap: 8px;
		align-items: center;
		justify-content: space-between;
	}

	select {
		width: auto;
		font-weight: 700;
	}

	.resume {
		display: grid;
		grid-template-columns: minmax(0, 1fr) auto;
		align-items: center;
		gap: 4px 12px;
		padding: 16px 18px;
		border-radius: var(--radius-lg);
		background: var(--cinnabar-fill);
		color: var(--white);
		text-decoration: none;
	}

	.resume strong {
		grid-column: 1;
		color: inherit;
	}

	.resume :global(svg) {
		grid-column: 2;
		grid-row: 1 / 3;
	}

	ol,
	ul {
		margin: 0;
		padding: 0;
		list-style: none;
	}

	.lessons li {
		position: relative;
		display: flex;
		align-items: center;
		gap: 10px;
	}

	.lessons li:not(:last-child)::before {
		content: '';
		position: absolute;
		top: 30px;
		left: 15px;
		height: 100%;
		width: 1px;
		background: var(--line-strong);
	}

	.marker {
		position: relative;
		align-self: flex-start;
		flex: none;
		display: grid;
		place-items: center;
		margin-top: 15px;
		width: 31px;
		height: 31px;
		border: 1px solid var(--line-strong);
		border-radius: 50%;
		background: var(--card);
		font-size: var(--text-sm);
		font-weight: 700;
	}

	.active .marker {
		background: var(--cinnabar-fill);
		color: var(--white);
	}

	.past .marker {
		background: var(--jade-fill);
		color: var(--white);
	}

	.lessons a {
		flex: 1;
		min-width: 0;
		display: grid;
		grid-template-columns: minmax(84px, 130px) minmax(0, 1fr);
		align-items: center;
		gap: 18px;
		padding: 16px 0;
		text-decoration: none;
	}

	@media (max-width: 560px) {
		.lessons li {
			align-items: flex-start;
		}

		.lessons button {
			margin-top: 6px;
			padding-inline: 8px;
			min-width: 44px;
		}

		.lessons a {
			grid-template-columns: minmax(0, 1fr);
			gap: 6px;
		}
	}

	.lessons a > span:last-child {
		display: grid;
		gap: 2px;
	}

	.lessons strong,
	.links strong {
		font-size: 1.1rem;
	}

	.zh {
		font-size: clamp(1.5rem, 5vw, 2rem);
		line-height: 1.15;
		color: var(--cinnabar-deep);
	}

	.past .zh {
		color: var(--jade-deep);
	}

	a:hover strong {
		text-decoration: underline;
		text-underline-offset: 0.2em;
	}

	/* Spines on a shelf: titles of poems are written downwards. */
	.shelf {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(min(130px, 100%), 1fr));
		gap: 12px;
	}

	.shelf a {
		display: grid;
		grid-template-rows: 1fr auto auto;
		justify-items: center;
		gap: 2px;
		min-height: 220px;
		padding: 18px 10px 14px;
		border: 1px solid var(--line-strong);
		border-radius: 4px;
		background: var(--card);
		text-align: center;
		text-decoration: none;
	}

	.shelf a:hover {
		background: var(--card-bright);
	}

	.vertical {
		writing-mode: vertical-rl;
		font-size: 1.75rem;
		letter-spacing: 0.06em;
	}

	.links {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(min(280px, 100%), 1fr));
		gap: 0 28px;
	}

	.links a {
		display: grid;
		padding: 14px 0;
		border-top: 1px solid var(--line);
		text-decoration: none;
	}

	.audio {
		display: flex;
		align-items: center;
		gap: 10px;
		min-height: 44px;
	}

	.audio input {
		width: 20px;
		height: 20px;
		accent-color: var(--jade);
	}
</style>
