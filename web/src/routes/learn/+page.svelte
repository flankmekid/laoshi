<script lang="ts">
	import { onMount } from 'svelte';
	import { appState } from '$lib/app.svelte';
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

	const STATUS = { started: 'Started', skipped: 'Skipped', complete: 'Done' };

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

	function skip(lesson: LessonCard) {
		const status = lesson.progress?.status === 'skipped' ? 'started' : 'skipped';
		lesson.progress = { status, step: 0 };
		void sync.record({ lesson: { lesson_id: lesson.id, step: 0, status } });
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
	<h1 class="page-title">Learn</h1>

	{#if error}
		<p class="error-box" role="alert">
			{error}
			<button class="btn btn-quiet btn-sm" type="button" onclick={load}>Try again</button>
		</p>
	{:else if loading}
		<div class="skeleton" style="height: 260px"></div>
	{:else}
		<section aria-labelledby="lessons">
			<h2 class="section-title" id="lessons">Lessons</h2>
			<ol class="lessons">
				{#each lessons as lesson (lesson.id)}
					<li class:past={lesson.progress && lesson.progress.status !== 'started'}>
						<a href={`/learn/${lesson.id}`}>
							<span class="zh cjk-display" lang="zh">{lesson.title_zh}</span>
							<span>
								<strong>{lesson.title}</strong>
								<span class="muted small">{lesson.summary}</span>
								<span class="small">
									{lesson.minutes} min{lesson.progress ? `, ${STATUS[lesson.progress.status].toLowerCase()}` : ''}
								</span>
							</span>
						</a>
						{#if lesson.progress?.status !== 'complete'}
							<button class="btn btn-quiet btn-sm" type="button" onclick={() => skip(lesson)}>
								{lesson.progress?.status === 'skipped' ? 'Bring back' : 'Skip'}
							</button>
						{/if}
					</li>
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
		gap: 14px;
	}

	.learn {
		gap: 36px;
	}

	ol,
	ul {
		margin: 0;
		padding: 0;
		list-style: none;
	}

	.lessons li {
		display: flex;
		align-items: center;
		gap: 10px;
		border-top: 1px solid var(--line);
	}

	.lessons a {
		flex: 1;
		display: grid;
		grid-template-columns: minmax(84px, 130px) minmax(0, 1fr);
		align-items: center;
		gap: 18px;
		padding: 16px 0;
		text-decoration: none;
	}

	@media (max-width: 560px) {
		.lessons a {
			grid-template-columns: 1fr;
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
		display: flex;
		gap: 12px;
		overflow-x: auto;
		margin: 0 calc(var(--gutter) * -1);
		padding: 2px var(--gutter) 10px;
	}

	.shelf a {
		display: grid;
		grid-template-rows: 1fr auto auto;
		justify-items: center;
		gap: 2px;
		width: 132px;
		height: 244px;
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
