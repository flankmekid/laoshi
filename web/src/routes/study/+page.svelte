<script lang="ts">
	import { page } from '$app/state';
	import { goto } from '$app/navigation';
	import { api, ApiError } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import { nextAction } from '$lib/next';
	import { sync } from '$lib/offline/sync.svelte';
	import { bandBar, knownOnly, learning, percent, targetBand, todayLine } from '$lib/study';
	import type { LessonCard, ReviewQueue, StudyProgress, Word } from '$lib/types';
	import { bandName, shortBandLabel } from '$lib/format';
	import Icon from '$lib/components/Icon.svelte';
	import WarmupOffer from '$lib/components/WarmupOffer.svelte';

	const SHOWN = 'study-shown';
	const STAGES = [
		{ id: 'tried', title: 'Tried', about: 'You gave it a real attempt, or placement added it' },
		{ id: 'recalled', title: 'Recalled', about: 'Right, without help, on one day' },
		{ id: 'later', title: 'Recalled on a later day', about: 'Right, without help, on two or more days' },
		{ id: 'known', title: 'Known', about: 'Your flashcard memory is strong enough' }
	] as const;
	type Widths = Record<number, { known: number; practised: number }>;

	let pickedBand = $state<number | null>(null);
	let query = $state('');
	let words = $state<Word[]>([]);
	let total = $state(0);
	let loading = $state(false);
	let loadingMore = $state(false);
	let error = $state<string | null>(null);
	let reloadToken = $state(0);
	let requestId = 0;

	let me = $derived(appState.me);
	let study = $state.raw<StudyProgress | null>(null);
	let bands = $derived(study?.bands ?? (me ? knownOnly(me.estimate) : []));
	let target = $derived(me && targetBand(me.estimate));
	/** What the tracks show. It follows the real widths, so a gain is seen once. */
	let widths = $state.raw<Widths>({});
	let queue = $state.raw<ReviewQueue | null>(null);
	let lessons = $state.raw<LessonCard[]>([]);
	let planned = $state(false);
	let studyRequest = 0;
	let effectiveBand = $derived(
		pickedBand ?? Math.min(7, Math.max(1, me?.estimate.level ?? 1))
	);
	let searching = $derived(query.trim().length > 0);
	let selected = $derived(bands.find((band) => band.band === effectiveBand));
	let today = $derived(selected && todayLine(selected.today));
	let action = $derived(nextAction(queue, lessons, 0, Math.max(1, me?.estimate.level ?? 1)));

	let known = $derived(page.url.searchParams.get('known') === '1');
	let fromToday = $derived(!known && page.url.searchParams.get('today') === '1');

	async function loadStudy() {
		const id = ++studyRequest;
		try {
			const { data } = await sync.read<StudyProgress>('/api/study');
			const before = await sync.recall<Widths>(SHOWN);
			if (id !== studyRequest) return;
			const after: Widths = Object.fromEntries(data.bands.map((band) => {
				const bar = bandBar(band);
				return [band.band, { known: bar.known, practised: bar.practised }];
			}));
			study = data;
			if (before && !Object.keys(widths).length) {
				widths = before;
				// Two frames, so the browser paints the old widths before they grow.
				await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
				if (id !== studyRequest) return;
			}
			widths = after;
			await sync.remember(SHOWN, after);
		} catch {
			// The known counts from the profile stay on screen.
		}
	}

	async function loadPlan() {
		const [cards, path] = await Promise.allSettled([
			sync.read<ReviewQueue>('/api/review/queue'),
			sync.read<{ lessons: LessonCard[] }>('/api/lessons')
		]);
		if (cards.status === 'fulfilled') queue = cards.value.data;
		if (path.status === 'fulfilled') lessons = path.value.data.lessons;
		planned = cards.status === 'fulfilled' || path.status === 'fulfilled';
	}

	// Again once queued answers are saved, because only the server's dates count.
	$effect(() => {
		if (sync.online && sync.pending) return;
		void loadStudy();
		void loadPlan();
	});

	function filters(offset: number) {
		const params = new URLSearchParams({ limit: '60', offset: String(offset) });
		if (known) params.set('known', 'true');
		if (searching) params.set('q', query.trim());
		else if (!known) params.set('band', String(effectiveBand));
		if (fromToday) params.set('today', 'true');
		return params;
	}

	$effect(() => {
		const q = query.trim();
		const params = filters(0);
		loading = true;
		reloadToken;
		// Also drops an answer to loadMore that belongs to the previous list.
		const id = ++requestId;
		loadingMore = false;
		const timer = setTimeout(async () => {
			loading = true;
			error = null;
			try {
				const data = await api<{ items: Word[]; total: number }>(`/api/words?${params}`);
				if (id !== requestId) return;
				words = data.items;
				total = data.total;
			} catch (cause) {
				if (id !== requestId) return;
				words = [];
				total = 0;
				error = cause instanceof ApiError ? cause.message : 'Could not load the word list.';
			} finally {
				if (id === requestId) loading = false;
			}
		}, q ? 250 : 0);
		return () => clearTimeout(timer);
	});

	function selectBand(band: number) {
		if (known || fromToday) void goto('/study', { noScroll: true });
		pickedBand = band;
		query = '';
	}

	async function loadMore() {
		if (loadingMore || words.length >= total) return;
		const id = requestId;
		loadingMore = true;
		error = null;
		try {
			const params = filters(words.length);
			const data = await api<{ items: Word[]; total: number }>(`/api/words?${params}`);
			if (id !== requestId) return;
			words = [...words, ...data.items];
			total = data.total;
		} catch (cause) {
			if (id !== requestId) return;
			error = cause instanceof ApiError ? cause.message : 'Could not load more words.';
		} finally {
			if (id === requestId) loadingMore = false;
		}
	}
</script>

<svelte:head>
	<title>Study · laoshi</title>
</svelte:head>

<main class="page study">
	<a class="back-link" href="/learn"><Icon name="arrow-left" size={18} /> Learn</a>
	<header class="page-head">
		<div>
			<p class="page-kicker">Your syllabus and dictionary</p>
			<h1 class="page-title">Study</h1>
			<a class="btn btn-ghost btn-sm" data-sveltekit-noscroll href={known ? '/study' : '/study?known=1'}>
				{known ? 'Browse all words' : 'Words I know'}
			</a>
		</div>
		{#if me}
			<div class="estimate" aria-label="Current HSK estimate">
				<span class="estimate-label">{me.estimate.label}</span>
				{#if target}
					<span class="estimate-sub">HSK {target.label}: {target.known} of {target.total} known</span>
				{/if}
			</div>
		{/if}
	</header>

	<section class="bands" aria-label="HSK bands">
		{#if bands.length}
			{#each bands as band (band.band)}
				{@const bar = bandBar(band)}
				{@const width = widths[band.band] ?? { known: bar.known, practised: 0 }}
				<button
					type="button"
					class="band"
					class:active={!known && !searching && band.band === effectiveBand}
					onclick={() => selectBand(band.band)}
					aria-pressed={!known && !searching && band.band === effectiveBand}
					aria-label={bar.label}
				>
					<span class="band-name">HSK {band.label}</span>
					<span class="band-track">
						<span class="band-fill" class:started={bar.known > 0} style:width={`${width.known}%`}></span>
						<span class="band-practised" class:started={bar.practised > 0} style:width={`${width.practised}%`}></span>
					</span>
					<span class="band-counts"><span>{bar.learning} learning</span> <span>{band.known} known</span></span>
				</button>
			{/each}
		{:else}
			{#each Array.from({ length: 7 }) as _, index (index)}
				<div class="band band-skeleton" aria-hidden="true">
					<span class="skeleton" style="height: 16px; width: 60%"></span>
					<span class="skeleton" style="height: 8px; width: 100%"></span>
					<span class="skeleton" style="height: 12px; width: 72%"></span>
				</div>
			{/each}
		{/if}
	</section>

	{#if selected}
		<section class="band-detail" aria-label={`HSK ${selected.label} progress`}>
			<div class="band-now">
				<p>
					<strong>HSK {selected.label}</strong> ·
					{learning(selected)} learning · {selected.known} known · {selected.total} words
				</p>
				{#if today}
					<p>
						<a href="/study?today=1" data-sveltekit-noscroll>{today}</a>
					</p>
				{/if}
				{#if sync.pending}
					<p class="small muted">Some answers on this device are not counted yet.</p>
				{/if}
				<details>
					<summary>See formula</summary>
					{#if study}
						<table>
							<thead><tr><th scope="col">Stage</th><th scope="col">Words</th><th scope="col">Weight</th></tr></thead>
							<tbody>
								{#each STAGES as stage (stage.id)}
									<tr>
										<th scope="row">{stage.title}<small>{stage.about}</small></th>
										<td>{selected[stage.id]}</td>
										<td>× {study.weights[stage.id].toFixed(2)}</td>
									</tr>
								{/each}
							</tbody>
						</table>
						<p>
							Add those up and divide by {selected.total} words: <strong>{percent(selected.fraction)}</strong> study progress.
						</p>
						<p class="small muted">
							This shows the work you have put in, not how likely you are to remember a word. Your HSK
							estimate uses known words and band tests only. Passing a test raises the estimate and
							leaves your known words as they are.
						</p>
					{:else}
						<p class="small muted">Connect once to load your study progress.</p>
					{/if}
				</details>
			</div>
			<div class="band-next">
				{#if planned}
					<a class="btn btn-primary" href={action.href}>{action.title}</a>
					<span class="small muted">{action.detail}</span>
				{/if}
			</div>
		</section>
	{/if}
	<WarmupOffer />

	<div class="study-grid">
		<section class="browser" aria-label="Word browser">
			<div class="browser-head">
				<div>
					<h2 class="section-title">{known ? 'Words I know' : fromToday && !searching ? `HSK ${shortBandLabel(effectiveBand)} words from today` : searching ? 'Search results' : `HSK ${shortBandLabel(effectiveBand)} words`}</h2>
					<p class="muted tiny">
						{known ? 'Words marked known across all levels.' : searching
							? `Searching every band and the dictionary for “${query.trim()}”.`
							: 'Tap a word for examples, pronunciation and an add-to-deck button.'}
					</p>
				</div>
				<label class="search-box">
					<span class="sr-only">Search words</span>
					<Icon name="search" size={18} />
					<input
						class="search-input"
						type="search"
						placeholder="Hanzi, pinyin or English"
						bind:value={query}
						autocomplete="off"
					/>
				</label>
			</div>

			{#if error}
				<div class="error-row">
					<p class="error-box" role="alert">{error}</p>
					<button class="btn btn-ghost btn-sm" type="button" onclick={() => (reloadToken += 1)}>
						Try again
					</button>
				</div>
			{/if}

			{#if loading}
				<ul class="word-grid" aria-busy="true">
					{#each Array.from({ length: 6 }) as _, index (index)}
						<li class="word-skeleton" aria-hidden="true">
							<span class="skeleton" style="height: 44px; width: 38%"></span>
							<span class="skeleton" style="height: 14px; width: 64%"></span>
							<span class="skeleton" style="height: 12px; width: 84%"></span>
						</li>
					{/each}
				</ul>
			{:else if words.length}
				<ul class="word-grid">
					{#each words as word (word.id)}
						<li>
							<a class="word-card" href={`/study/word/${word.id}${known ? '?known=1' : ''}`}>
								<span class="word-hanzi cjk-display">{word.hanzi}</span>
								<span class="word-copy">
									<span class="word-pinyin">{word.pinyin}</span>
									<span class="word-gloss">{word.meanings?.[0] ?? 'no gloss yet'}</span>
								</span>
								<span class="word-badges">
									{#if searching || known}
										<span class="chip">{bandName(word.hsk_band)}</span>
									{/if}
									{#if word.known}
										<span class="chip chip-known">Known</span>
									{:else if word.in_deck}
										<span class="chip">In deck</span>
									{:else}
										<span class="chip chip-new">New</span>
									{/if}
								</span>
								<Icon name="chevron-right" size={16} />
							</a>
						</li>
					{/each}
				</ul>
				<div class="browser-foot">
					<span class="muted tiny">Showing {words.length} of {total}</span>
					{#if words.length < total}
						<button class="btn btn-ghost btn-sm" type="button" onclick={loadMore} disabled={loadingMore}>
							{loadingMore ? 'Loading…' : 'Load more'}
						</button>
					{/if}
				</div>
			{:else}
				<div class="empty-state">
					{#if known && !searching}
						<strong>No words marked known yet</strong>
						<p>Words appear here as you remember them across reviews.</p>
						<a class="btn btn-ghost" href="/revise">Review words</a>
					{:else}
						<strong>No words matched.</strong>
					<p>Try a shorter English gloss, pinyin without tones, or the hanzi itself.</p>
					{/if}
					{#if searching}
						<button class="btn btn-ghost btn-sm" type="button" onclick={() => (query = '')}>
							Clear search
						</button>
					{/if}
				</div>
			{/if}
		</section>

		<aside class="rail" aria-label="Study tools">
			<section class="rail-card test-card">
				<span class="rail-icon"><Icon name="check-circle" size={24} /></span>
				<p class="rail-kicker">Prove it</p>
				<h2 class="rail-title">HSK {shortBandLabel(effectiveBand)} band test</h2>
				<p class="rail-text">
					Twenty items from the database: meaning, reading, listening when voice is on, and
					word order. Pass mark is 80%.
				</p>
				<a class="btn btn-primary btn-sm" href={`/study/test/${effectiveBand}`}>Start the test</a>
			</section>

			<a class="rail-card link-card reader-card" href="/study/reader">
				<span class="rail-icon"><Icon name="book" size={24} /></span>
				<p class="rail-kicker">Read at your level</p>
				<h2 class="rail-title">Graded reader</h2>
				<p class="rail-text">
					Short texts built from the words you know, with new words marked. Tap any hanzi.
				</p>
				<span class="rail-link">Open the reader <Icon name="chevron-right" size={16} /></span>
			</a>

			<a class="rail-card link-card import-card" href="/study/import">
				<span class="rail-icon"><Icon name="upload" size={24} /></span>
				<p class="rail-kicker">From your desk</p>
				<h2 class="rail-title">Import a textbook page</h2>
				<p class="rail-text">
					Upload a PDF page. Qwen vision pulls out the words so you can add them to your deck.
				</p>
				<span class="rail-link">Import a PDF <Icon name="chevron-right" size={16} /></span>
			</a>
		</aside>
	</div>
</main>

<style>
	.study {
		max-width: 1120px;
	}

	.estimate {
		display: grid;
		justify-items: end;
		gap: 1px;
		flex: 0 0 auto;
	}

	.estimate-label {
		font-family: var(--font-display);
		font-size: 1.45rem;
		font-weight: 600;
	}

	.estimate-sub {
		font-size: var(--text-xs);
		color: var(--muted);
	}

	.bands {
		display: grid;
		grid-template-columns: repeat(7, minmax(0, 1fr));
		gap: 8px;
		margin-bottom: 14px;
	}

	.band {
		display: grid;
		gap: 6px;
		min-width: 0;
		padding: 10px 10px 9px;
		border: 1px solid var(--line);
		border-radius: var(--radius-sm);
		background: color-mix(in srgb, var(--card) 55%, transparent);
		color: var(--ink);
		text-align: left;
		transition:
			border-color 140ms ease,
			background-color 140ms ease,
			transform 140ms ease;
	}

	.band:hover {
		background: var(--card-bright);
		border-color: var(--line-strong);
	}

	.band.active {
		border-color: var(--cinnabar);
		background: var(--card-bright);
		box-shadow: inset 0 -3px 0 var(--cinnabar);
	}

	.band-name {
		font-family: var(--font-display);
		font-size: 0.98rem;
		font-weight: 600;
		white-space: nowrap;
	}

	.band-track {
		display: flex;
		height: 7px;
		border-radius: 999px;
		background: color-mix(in srgb, var(--ink) 12%, transparent);
		overflow: hidden;
	}

	.band-fill,
	.band-practised {
		flex: none;
		height: 100%;
	}

	.band-fill {
		background: var(--jade);
	}

	.band-practised {
		background: repeating-linear-gradient(
			-45deg,
			color-mix(in srgb, var(--jade) 62%, var(--card-bright)) 0 2px,
			color-mix(in srgb, var(--jade) 26%, var(--card-bright)) 2px 4px
		);
	}

	/* One word in a band of thousands is thinner than a pixel. Its start still shows. */
	.started {
		min-width: 4px;
	}

	@media (prefers-reduced-motion: no-preference) {
		.band-fill,
		.band-practised {
			transition: width 700ms cubic-bezier(0.2, 0.7, 0.3, 1);
		}
	}

	.band-counts {
		display: flex;
		flex-wrap: wrap;
		gap: 0 8px;
		font-size: var(--text-xs);
		line-height: 1.3;
		color: var(--ink-soft);
		font-variant-numeric: tabular-nums;
	}

	.band-detail {
		display: flex;
		align-items: flex-start;
		justify-content: space-between;
		gap: 14px 24px;
		margin-bottom: 22px;
	}

	.band-now {
		display: grid;
		gap: 4px;
		min-width: 0;
	}

	.band-now strong {
		font-family: var(--font-display);
	}

	.band-next {
		display: grid;
		justify-items: end;
		flex: none;
		gap: 4px;
		max-width: 320px;
	}

	summary {
		width: fit-content;
		min-height: 44px;
		line-height: 44px;
		color: var(--jade-deep);
		font-size: var(--text-sm);
		font-weight: 700;
		cursor: pointer;
	}

	details[open] {
		max-width: 560px;
	}

	table {
		width: 100%;
		margin-bottom: 10px;
		border-collapse: collapse;
		font-size: var(--text-sm);
	}

	th,
	td {
		padding: 8px 0 8px 14px;
		border-bottom: 1px solid var(--line);
		text-align: right;
		white-space: nowrap;
		font-variant-numeric: tabular-nums;
	}

	th:first-child {
		padding-left: 0;
		text-align: left;
		white-space: normal;
	}

	th small {
		display: block;
		color: var(--muted);
		font-weight: 400;
	}

	.band-skeleton {
		min-height: 82px;
		align-content: center;
	}

	.study-grid {
		display: grid;
		grid-template-columns: minmax(0, 1.85fr) minmax(250px, 0.85fr);
		gap: 24px;
		align-items: start;
	}

	.browser-head {
		display: flex;
		align-items: flex-end;
		justify-content: space-between;
		gap: 14px;
		margin-bottom: 12px;
	}

	.browser-head .muted {
		margin-top: 4px;
	}

	.search-box {
		position: relative;
		width: min(260px, 100%);
		flex: 0 1 260px;
	}

	.search-box :global(svg) {
		position: absolute;
		left: 12px;
		top: 50%;
		transform: translateY(-50%);
		color: var(--muted);
		pointer-events: none;
	}

	.search-input {
		width: 100%;
		min-height: 44px;
		padding: 8px 12px 8px 38px;
		border: 1px solid var(--line-strong);
		border-radius: var(--radius-sm);
		background: var(--card-bright);
		font-size: var(--text-sm);
	}

	.search-input:focus {
		outline: none;
		border-color: var(--jade);
		box-shadow: 0 0 0 3px color-mix(in srgb, var(--jade) 16%, transparent);
	}

	.error-row {
		display: flex;
		align-items: center;
		gap: 10px;
		margin-bottom: 12px;
	}

	.error-row .error-box {
		flex: 1;
		margin: 0;
	}

	.word-grid {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
		gap: 10px;
		margin: 0;
		padding: 0;
		list-style: none;
	}

	.word-card {
		display: grid;
		grid-template-columns: auto minmax(0, 1fr) auto;
		grid-template-areas:
			'hanzi copy badge'
			'hanzi copy arrow';
		align-items: center;
		column-gap: 12px;
		row-gap: 4px;
		min-height: 98px;
		padding: 12px 12px 12px 14px;
		border: 1px solid var(--line);
		border-radius: var(--radius-sm);
		background: color-mix(in srgb, var(--card) 64%, transparent);
		color: var(--ink);
		text-decoration: none;
		transition:
			border-color 140ms ease,
			background-color 140ms ease;
	}

	.word-card:hover {
		border-color: var(--cinnabar);
		background: var(--card-bright);
	}

	.word-hanzi {
		grid-area: hanzi;
		font-size: 1.75rem;
		line-height: 1.1;
		color: var(--ink);
	}

	.word-copy {
		grid-area: copy;
		display: grid;
		gap: 2px;
		min-width: 0;
	}

	.word-pinyin {
		font-family: var(--font-display);
		font-style: italic;
		color: var(--cinnabar-deep);
		font-size: 1rem;
	}

	.word-gloss {
		font-size: var(--text-xs);
		color: var(--muted);
		display: -webkit-box;
		-webkit-line-clamp: 2;
		line-clamp: 2;
		-webkit-box-orient: vertical;
		overflow: hidden;
	}

	.word-badges {
		grid-area: badge;
		display: flex;
		flex-wrap: wrap;
		justify-content: flex-end;
		gap: 4px;
	}

	.word-badges .chip {
		min-height: 24px;
		padding: 1px 8px;
		font-size: 0.64rem;
	}

	.word-card :global(svg) {
		grid-area: arrow;
		justify-self: end;
		color: var(--muted);
	}

	.word-skeleton {
		display: grid;
		gap: 8px;
		min-height: 98px;
		padding: 14px;
		border: 1px solid var(--line);
		border-radius: var(--radius-sm);
	}

	.browser-foot {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 10px;
		margin-top: 12px;
	}

	.rail {
		display: grid;
		gap: 12px;
		position: sticky;
		top: 16px;
	}

	.rail-card {
		display: grid;
		gap: 7px;
		padding: 18px;
		border: 1px solid var(--line);
		border-radius: var(--radius-lg);
		background: var(--card);
		color: var(--ink);
		text-decoration: none;
		box-shadow: var(--shadow-flat);
	}

	.test-card {
		background:
			linear-gradient(150deg, color-mix(in srgb, var(--cinnabar) 10%, transparent), transparent 46%),
			var(--card);
		border-color: color-mix(in srgb, var(--cinnabar) 28%, transparent);
	}

	.link-card:hover {
		border-color: var(--jade);
		background: var(--card-bright);
	}

	.rail-icon {
		display: grid;
		place-items: center;
		width: 42px;
		height: 42px;
		border-radius: 50%;
		background: var(--paper);
		color: var(--cinnabar-deep);
	}

	.reader-card .rail-icon {
		color: var(--jade-deep);
	}

	.import-card .rail-icon {
		color: var(--ink);
	}

	.rail-kicker {
		margin-top: 4px;
		font-family: var(--font-display);
		font-style: italic;
		font-size: var(--text-sm);
		color: var(--cinnabar-deep);
	}

	.reader-card .rail-kicker {
		color: var(--jade-deep);
	}

	.rail-title {
		font-family: var(--font-display);
		font-size: 1.35rem;
		font-weight: 600;
		line-height: 1.12;
	}

	.rail-text {
		font-size: var(--text-sm);
		color: var(--ink-soft);
	}

	.rail-card .btn {
		margin-top: 6px;
		justify-self: start;
	}

	.rail-link {
		display: inline-flex;
		align-items: center;
		gap: 4px;
		margin-top: 4px;
		font-size: var(--text-sm);
		font-weight: 700;
		color: var(--jade-deep);
	}

	@media (max-width: 1000px) {
		.study-grid {
			grid-template-columns: 1fr;
		}

		.rail {
			position: static;
			grid-template-columns: repeat(3, minmax(0, 1fr));
			align-items: stretch;
		}
	}

	@media (max-width: 820px) {
		.bands {
			grid-template-columns: repeat(4, minmax(0, 1fr));
		}

		.rail {
			grid-template-columns: 1fr;
		}

		.browser-head {
			flex-direction: column;
			align-items: stretch;
		}

		.search-box {
			flex-basis: auto;
			width: 100%;
		}
	}

	@media (max-width: 560px) {
		.bands {
			grid-template-columns: repeat(3, minmax(0, 1fr));
		}

		.band {
			padding: 8px;
		}

		.band-name {
			font-size: 0.88rem;
		}

		.band-detail {
			flex-direction: column;
		}

		.band-next {
			justify-items: start;
		}

		.word-grid {
			grid-template-columns: 1fr;
		}

		.page-head .estimate {
			justify-items: start;
		}
	}
</style>
