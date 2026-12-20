<script lang="ts">
	import { onMount, tick } from 'svelte';
	import { appState } from '$lib/app.svelte';
	import { sync } from '$lib/offline/sync.svelte';
	import type { Progress, Skill } from '$lib/types';
	import Icon from '$lib/components/Icon.svelte';
	import Keepsakes from '$lib/components/Keepsakes.svelte';
	import RewardClaims from '$lib/components/RewardClaims.svelte';
	import WeekStrip from '$lib/components/WeekStrip.svelte';

	interface Month {
		month: string;
		reviews: number;
		minutes: number;
		study_days: number;
		messages: number;
		lessons: number;
		new_words: number;
		distinct_characters: number;
		xp: number;
		words_practised: number;
		words_recalled: number;
		example: { id: number; hanzi: string; pinyin: string; example_zh: string; example_en: string | null } | null;
	}
	const SKILLS: Record<Skill, string> = {
		recognition: 'Reading words',
		meaning: 'Meaning',
		listening: 'Listening',
		pronunciation: 'Pronunciation',
		production: 'Writing sentences',
		context: 'Words in context',
		handwriting: 'Handwriting'
	};

	let progress = $state.raw<Progress | null>(null);
	let month = $state.raw<Month | null>(null);
	let shown = $state(new Date());
	let error = $state<string | null>(null);

	let monthName = $derived(shown.toLocaleDateString('en', { month: 'long', year: 'numeric' }));
	let latest = $derived(
		shown.getFullYear() === new Date().getFullYear() && shown.getMonth() === new Date().getMonth()
	);

	const read = async <T,>(path: string): Promise<T> => (await sync.read<T>(path)).data;

	async function load() {
		error = null;
		try {
			progress = await read<Progress>('/api/progress');
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'Your progress did not load.';
		}
	}

	$effect(() => {
		let stale = false;
		month = null;
		read<Month>(`/api/progress/${shown.getFullYear()}/${shown.getMonth() + 1}`).then(
			(data) => {
				if (!stale) month = data;
			},
			() => {}
		);
		return () => {
			stale = true;
		};
	});

	const turn = (by: number) => {
		shown = new Date(shown.getFullYear(), shown.getMonth() + by, 1);
	};

	onMount(async () => {
		await load();
		await tick();
		if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
	});
</script>

<svelte:head>
	<title>Progress · laoshi</title>
</svelte:head>

<main class="page progress">
	<h1 class="page-title">Progress</h1>
	{#if error}
		<div class="error-box" role="alert">
			{error}
			<button class="btn btn-quiet btn-sm" type="button" onclick={load}>Try again</button>
		</div>
	{:else if !progress}
		<div class="skeleton" style="height: 320px"></div>
	{:else}
		<section class="level">
			<p class="big">Level {progress.level}</p>
			<progress
				max={progress.next_level - progress.level_start}
				value={progress.xp - progress.level_start}
				aria-label="Progress to the next level"
			></progress>
			<p>
				{progress.next_level - progress.xp} XP to level {progress.level + 1}.
				{#if progress.streak.current > 1}
					You have studied {progress.streak.current} days in a row.
				{:else if progress.streak.total_days > 0}
					You have studied on {progress.streak.total_days}
					{progress.streak.total_days === 1 ? 'day' : 'days'} so far.
				{/if}
				{#if progress.streak.best > progress.streak.current}
					Your longest run was {progress.streak.best} days.
				{/if}
			</p>
			{#if progress.week}<WeekStrip week={progress.week} />{/if}
			<a href="/study?known=1">Words I know</a>
			<a href="/">Quests and shop in {appState.me?.character.name ?? 'Yue'}’s room</a>
		</section>

		<section id="keepsakes">
			<h2 class="section-title">Keepsakes</h2>
			<p class="muted small">These stay with you, even if you forget a word later.</p>
			<Keepsakes shelf />
		</section>

		<section>
			<h2 class="section-title">Lesson scenes</h2>
			<p>Earn 10 coins the first time you finish each lesson’s roleplay. Hints and retries count.</p>
			{#if progress.scenes}
				<p class="small muted">{progress.scenes} {progress.scenes === 1 ? 'scene' : 'scenes'} completed · {progress.scenes * 10} coins earned</p>
			{/if}
		</section>

		<section>
			<h2 class="section-title">Skills</h2>
			<p class="muted small">Answers you got right without any help.</p>
			<ul>
				{#each Object.entries(SKILLS) as [skill, title] (skill)}
					{@const row = progress.skills[skill as Skill]}
					<li>
						<span>{title}</span>
						{#if row}
							<progress max={row.attempts} value={row.unaided} aria-label={title}></progress>
							<span class="small number">{row.unaided} of {row.attempts}</span>
						{:else}
							<span class="small muted">Not practised yet</span>
						{/if}
					</li>
				{/each}
			</ul>
		</section>

		<section>
			<div class="month">
				<button class="btn btn-quiet btn-icon" type="button" aria-label="Previous month" onclick={() => turn(-1)}>
					<Icon name="arrow-left" size={19} />
				</button>
				<h2 class="section-title">{monthName}</h2>
				<button
					class="btn btn-quiet btn-icon"
					type="button"
					aria-label="Next month"
					disabled={latest}
					onclick={() => turn(1)}><Icon name="chevron-right" size={19} /></button
				>
			</div>
			{#if month}
				{#if latest}<p class="muted small">So far this month.</p>{/if}
				<dl>
					<div><dt>Days studied</dt><dd>{month.study_days}</dd></div>
					<div><dt>Cards reviewed</dt><dd>{month.reviews}</dd></div>
					{#if month.words_practised !== undefined}
						<div><dt>Different words practised</dt><dd>{month.words_practised}</dd></div>
						<div><dt>Words recalled without help</dt><dd>{month.words_recalled}</dd></div>
					{/if}
					<div><dt>New words</dt><dd>{month.new_words}</dd></div>
					<div><dt>Characters from memory</dt><dd>{month.distinct_characters}</dd></div>
					<div><dt>Messages written</dt><dd>{month.messages}</dd></div>
					<div><dt>Lessons finished</dt><dd>{month.lessons}</dd></div>
					<div><dt>Minutes of practice</dt><dd>{month.minutes}</dd></div>
				</dl>
				{#if month.example}
					<a class="example" href={`/study/word/${month.example.id}`}>
						<span class="small muted">A sentence to revisit, with {month.example.hanzi}</span>
						<span class="cjk" lang="zh">{month.example.example_zh}</span>
						{#if month.example.example_en}<span class="small">{month.example.example_en}</span>{/if}
					</a>
				{/if}
			{/if}
		</section>

		<section id="achievements">
			<h2 class="section-title">Achievements</h2>
			<RewardClaims items={progress.achievements} onrefresh={load} />
			<ul>
				{#each progress.achievements as quest (quest.id)}
					<li class:finished={quest.done}>
						<span>{quest.title}</span>
						{#if quest.done}
							<span class="small"><Icon name="check" size={16} /> {quest.claimed ? 'Claimed' : 'Ready'}</span>
						{:else}
							<progress max={quest.goal} value={quest.progress} aria-label={quest.title}></progress>
							<span class="small number">{quest.progress} / {quest.goal}</span>
						{/if}
						<span class="small muted number">{quest.xp ? `${quest.xp} XP, ` : ''}{quest.coins} coins</span>
					</li>
				{/each}
			</ul>
		</section>
	{/if}
</main>

<style>
	.progress {
		display: grid;
		gap: 34px;
		max-width: 760px;
	}

	section {
		display: grid;
		gap: 10px;
	}

	.big {
		font-family: var(--font-display);
		font-size: var(--text-2xl);
	}

	ul {
		margin: 0;
		padding: 0;
		list-style: none;
	}

	li {
		display: grid;
		grid-template-columns: minmax(0, 1fr) minmax(60px, 140px) minmax(5.5ch, auto) auto;
		align-items: center;
		gap: 6px 14px;
		min-height: 52px;
		padding: 8px 0;
		border-top: 1px solid var(--line);
	}

	li > :last-child:not(:first-child) {
		grid-column: -2 / -1;
		justify-self: end;
	}

	.finished {
		color: var(--jade-deep);
	}

	.number,
	dd {
		font-variant-numeric: tabular-nums;
	}

	.month {
		display: flex;
		align-items: center;
		gap: 8px;
		margin-left: -14px;
	}

	dl {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
		gap: 0 28px;
		margin: 0;
	}

	dl div {
		display: flex;
		justify-content: space-between;
		padding: 8px 0;
		border-top: 1px solid var(--line);
	}

	dd {
		margin: 0;
		font-weight: 700;
	}

	.example {
		display: grid;
		gap: 4px;
		padding: 14px 16px;
		border: 1px solid var(--line);
		border-radius: var(--radius-sm);
		background: var(--card);
		color: var(--ink);
		text-decoration: none;
	}

	.example .cjk {
		font-size: 1.3rem;
	}

	@media (max-width: 560px) {
		li {
			grid-template-columns: minmax(0, 1fr) 70px auto;
		}

		li > .muted.number {
			grid-column: 1 / -1;
			justify-self: start;
		}
	}
</style>
