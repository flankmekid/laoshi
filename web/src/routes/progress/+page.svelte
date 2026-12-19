<script lang="ts">
	import { onMount } from 'svelte';
	import { postJson } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import { sync } from '$lib/offline/sync.svelte';
	import type { Progress, Quest, Skill } from '$lib/types';
	import Icon from '$lib/components/Icon.svelte';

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
	}
	interface Shop {
		coins: number;
		preview: boolean;
		items: { id: string; title: string; description: string; price: number; owned: boolean }[];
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
	let shop = $state.raw<Shop | null>(null);
	let month = $state.raw<Month | null>(null);
	let shown = $state(new Date());
	let error = $state<string | null>(null);
	let buying = $state<string | null>(null);
	let shopError = $state<string | null>(null);

	let monthName = $derived(shown.toLocaleDateString('en', { month: 'long', year: 'numeric' }));
	let latest = $derived(
		shown.getFullYear() === new Date().getFullYear() && shown.getMonth() === new Date().getMonth()
	);

	const read = async <T,>(path: string): Promise<T> => (await sync.read<T>(path)).data;

	async function load() {
		error = null;
		try {
			// Reading progress pays out finished quests, so the balance is read after it.
			progress = await read<Progress>('/api/progress');
			shop = await read<Shop>('/api/shop');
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

	async function buy(id: string) {
		buying = id;
		shopError = null;
		try {
			await postJson(`/api/shop/${id}`);
			await load();
		} catch (cause) {
			shopError = cause instanceof Error ? cause.message : 'That did not work.';
		} finally {
			buying = null;
		}
	}

	onMount(load);
</script>

<svelte:head>
	<title>Progress · laoshi</title>
</svelte:head>

{#snippet quests(title: string, items: Quest[])}
	<section>
		<h2 class="section-title">{title}</h2>
		<ul>
			{#each items as quest (quest.id)}
				<li class:finished={quest.done}>
					<span>{quest.title}</span>
					{#if quest.done}
						<span class="small"><Icon name="check" size={16} /> Done</span>
					{:else}
						<progress max={quest.goal} value={quest.progress} aria-label={quest.title}></progress>
						<span class="small number">{quest.progress} / {quest.goal}</span>
					{/if}
					<span class="small muted number">{quest.xp} XP, {quest.coins} coins</span>
				</li>
			{/each}
		</ul>
	</section>
{/snippet}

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
			<a href="/study">{appState.me?.estimate.label ?? 'HSK'}: see which words you know</a>
		</section>

		{@render quests('Today', progress.daily)}
		{@render quests('This week', progress.weekly)}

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
				<dl>
					<div><dt>Days studied</dt><dd>{month.study_days}</dd></div>
					<div><dt>Cards reviewed</dt><dd>{month.reviews}</dd></div>
					<div><dt>New words</dt><dd>{month.new_words}</dd></div>
					<div><dt>Characters from memory</dt><dd>{month.distinct_characters}</dd></div>
					<div><dt>Messages written</dt><dd>{month.messages}</dd></div>
					<div><dt>Lessons finished</dt><dd>{month.lessons}</dd></div>
					<div><dt>Minutes of practice</dt><dd>{month.minutes}</dd></div>
				</dl>
			{/if}
		</section>

		{@render quests('Achievements', progress.achievements)}

		{#if shop}
			<section>
				<h2 class="section-title">Shop</h2>
				<p>
					You have <strong>{shop.coins} coins</strong>. Coins come only from studying and never
					expire.
				</p>
				<ul>
					{#each shop.items as item (item.id)}
						<li>
							<span><strong>{item.title}</strong><br /><span class="small">{item.description}</span></span>
							{#if item.owned}
								<span class="small"><Icon name="check" size={16} /> Yours</span>
							{:else}
								<button
									class="btn btn-ghost btn-sm"
									type="button"
									disabled={buying !== null || shop.coins < item.price || !sync.online}
									onclick={() => buy(item.id)}>{item.price} coins</button
								>
							{/if}
						</li>
					{/each}
				</ul>
				{#if shopError}<p class="error-box" role="alert">{shopError}</p>{/if}
				{#if shop.preview}
					<p class="muted small">Preview mode is on, so every look can be tried in Customize.</p>
				{/if}
			</section>
		{/if}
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
