<script lang="ts">
	import { page } from '$app/state';
	import { appState } from '$lib/app.svelte';
	import { audioPlayer } from '$lib/audio.svelte';
	import { sync } from '$lib/offline/sync.svelte';
	import { shortDate } from '$lib/format';
	import type { Keepsake, Line } from '$lib/types';
	import Icon from '$lib/components/Icon.svelte';
	import Lines from '$lib/components/Lines.svelte';

	interface Letter {
		title: string;
		title_en: string;
		lines: Line[];
		words: Keepsake['words'];
		reached_at: string;
	}

	let letter = $state.raw<Letter | null>(null);
	let error = $state('');
	let translated = $state(false);

	$effect(() => {
		const band = page.params.band;
		let stale = false;
		letter = null;
		error = '';
		sync.read<Letter>(`/api/letters/${band}`).then(
			({ data }) => { if (!stale) letter = data; },
			(cause) => { if (!stale) error = cause instanceof Error ? cause.message : 'The letter could not be opened.'; }
		);
		return () => {
			stale = true;
			audioPlayer.stop();
		};
	});
</script>

<svelte:head><title>Letter · laoshi</title></svelte:head>

<main class="page">
	<a class="back-link" href="/progress#keepsakes"><Icon name="arrow-left" size={18} /> Progress</a>
	{#if error}
		<p class="error-box" role="alert">{error}</p>
	{:else if !letter}
		<div class="skeleton" style="height: 360px"></div>
	{:else}
		<article class="rise-in">
			<header>
				<h1 class="page-title"><span class="cjk-display" lang="zh">{letter.title}</span></h1>
				<p class="muted">{letter.title_en}</p>
			</header>
			<Lines lines={letter.lines} {translated} large />
			<p class="sign">{appState.me?.character.name ?? 'Yue'}<br />
				<span class="small muted">{shortDate(letter.reached_at)}</span>
			</p>
			{#if letter.words.length}
				<footer>
					<p class="small muted">Words you had remembered by then</p>
					<ul>
						{#each letter.words as word (word.id)}
							<li><a class="cjk" lang="zh" href={`/study/word/${word.id}`} title={word.meaning}>{word.hanzi}</a></li>
						{/each}
					</ul>
				</footer>
			{/if}
		</article>
		<button class="btn btn-ghost" type="button" aria-pressed={translated} onclick={() => (translated = !translated)}>
			{translated ? 'Hide the English' : 'Show the English'}
		</button>
		<p class="small muted">Tap any word for its pinyin and meaning.</p>
	{/if}
</main>

<style>
	main { display: grid; justify-items: start; gap: 18px; max-width: 660px; }

	article {
		display: grid;
		gap: 24px;
		width: 100%;
		padding: clamp(22px, 6vw, 44px);
		border: 1px solid var(--line);
		border-radius: 4px;
		background: var(--card-bright);
		box-shadow: var(--shadow);
	}

	.sign { justify-self: end; font-family: var(--font-display); font-size: var(--text-lg); text-align: right; }
	footer { padding-top: 14px; border-top: 1px solid var(--line); }
	ul { display: flex; flex-wrap: wrap; gap: 6px 18px; margin: 6px 0 0; padding: 0; list-style: none; }
	li a { display: inline-block; min-height: 44px; line-height: 44px; font-size: 1.25rem; }
</style>
