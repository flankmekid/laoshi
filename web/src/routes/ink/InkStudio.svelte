<script lang="ts">
	import { onMount } from 'svelte';
	import { goto, replaceState } from '$app/navigation';
	import { page } from '$app/state';
	import { appState } from '$lib/app.svelte';
	import { compact, DEFAULT_INK, type InkSettings } from '$lib/ink/brush';
	import { available, inkKey, INKS, readInk, SHEETS, type Shop } from '$lib/ink/cosmetics';
	import { COMPONENTS } from '$lib/ink/components';
	import { hanziIn, loadCharacter, type Character, type InkStroke } from '$lib/ink/strokes';
	import type { Outcome } from '$lib/offline/events';
	import { sync } from '$lib/offline/sync.svelte';
	import { QUEUE } from '$lib/review';
	import type { ReviewQueue, Word } from '$lib/types';
	import Icon from '$lib/components/Icon.svelte';
	import InkPad from '$lib/components/InkPad.svelte';
	import StrokeDemo from '$lib/components/StrokeDemo.svelte';
	import WriteCharacter from '$lib/components/WriteCharacter.svelte';
	import Gallery from './Gallery.svelte';

	type Mode = 'watch' | 'trace' | 'recall' | 'free';

	const MODES: { mode: Mode; name: string }[] = [
		{ mode: 'watch', name: 'Watch' },
		{ mode: 'trace', name: 'Trace' },
		{ mode: 'recall', name: 'From memory' },
		{ mode: 'free', name: 'Free' }
	];
	let loadedFor = $state<string | null>(null);

	let mode = $state<Mode>('watch');
	let picked = $state(0);
	let typed = $state('');
	let suggested = $state<string[]>([]);
	let word = $state.raw<Word | null>(null);
	let model = $state.raw<Character | null>(null);
	let unsupported = $state(false);
	let settings = $state<InkSettings>({ ...DEFAULT_INK });
	let strokes = $state.raw<InkStroke[]>([]);
	let owned = $state<string[]>([]);
	let galleryVersion = $state(0);
	/** Remounts the writing area for another try. */
	let round = $state(0);
	let message = $state<string | null>(null);

	let embedded = $derived(page.state.practiceText !== undefined);
	let text = $derived((page.state.practiceText ?? page.url.searchParams.get('text') ?? '').slice(0, 40));
	let characters = $derived([...new Set(hanziIn(text))]);
	let character = $derived(characters[Math.min(picked, characters.length - 1)]);
	let parts = $derived(character ? COMPONENTS[character] : undefined);

	$effect(() => {
		text;
		picked = 0;
		word = null;
		if (characters.length) void describe(text);
	});

	$effect(() => {
		const wanted = character;
		model = null;
		unsupported = false;
		message = null;
		if (!wanted) return;
		loadCharacter(wanted).then(
			(found) => {
				if (wanted !== character) return;
				model = found;
				unsupported = !found;
			},
			() => {
				if (wanted === character) message = 'The stroke data needs a connection the first time.';
			}
		);
	});

	$effect(() => {
		if (!loadedFor || loadedFor !== appState.me?.user.id) return;
		try {
			localStorage.setItem(inkKey(loadedFor), JSON.stringify(settings));
		} catch {
			// A temporary brush still works with storage disabled.
		}
	});

	/** Reading and meaning. Writing works without them. */
	async function describe(wanted: string) {
		try {
			const path = `/api/words?limit=5&q=${encodeURIComponent(wanted)}`;
			const { data } = await sync.read<{ items: Word[] }>(path);
			if (wanted === text) {
				word = data.items.find((item) => [item.hanzi, item.traditional].includes(wanted)) ?? null;
			}
		} catch {
			word = null;
		}
	}

	function open(wanted: string) {
		if (!wanted.trim()) return;
		if (embedded) {
			replaceState('', { ...page.state, practiceText: wanted.trim().slice(0, 40) });
			return;
		}
		const text = encodeURIComponent(wanted.trim().slice(0, 40));
		// Back leaves Ink instead of stepping through every word.
		void goto(`/ink?text=${text}`, { replaceState: true });
	}

	function keep(kind: 'trace' | 'recall' | 'free', drawn: InkStroke[], about: string) {
		if (!drawn.length) return Promise.resolve(null);
		return sync.record({
			ink: {
				id: crypto.randomUUID(),
				mode: kind,
				text: about,
				strokes: drawn,
				settings: $state.snapshot(settings)
			}
		});
	}

	async function finished(outcome: Outcome, drawn: InkStroke[]) {
		const traced = outcome.assistance === 'trace';
		await Promise.all([
			sync.record({
				attempt: {
					...outcome,
					skill: 'handwriting',
					source: 'ink',
					character,
					word_id: word?.id,
					context: text
				}
			}),
			keep(traced ? 'trace' : 'recall', drawn, character)
		]);
		galleryVersion += 1;
		round += 1;
		const next = picked + 1 < characters.length;
		if (next) picked += 1;
		message = sync.online
			? 'Saved in your gallery.'
			: 'Saved on this device. It goes to your gallery when you are back online.';
	}

	async function saveFree() {
		await keep('free', compact(strokes), text);
		strokes = [];
		galleryVersion += 1;
		message = 'Saved in your gallery.';
	}

	onMount(() => {
		void sync.read<ReviewQueue>(QUEUE).then(
			({ data }) => {
				const words = [...data.due, ...data.new].map((item) => item.word.hanzi);
				suggested = [...new Set(words)].filter((item) => hanziIn(item).length).slice(0, 8);
			},
			() => {}
		);
	});

	$effect(() => {
		const user = appState.me?.user.id;
		loadedFor = null;
		owned = [];
		settings = { ...DEFAULT_INK };
		if (!user) return;
		let stale = false;
		void sync.read<Shop>('/api/shop')
			.then(({ data }) => data)
			.catch(() => sync.recall<Shop>('/api/shop'))
			.catch(() => undefined)
			.then((shop) => {
				if (stale) return;
				const unlocked = shop ? available(shop) : [];
				owned = unlocked;
				settings = readInk(localStorage, user, unlocked);
				// Don't erase saved cosmetics if ownership couldn't be checked.
				if (shop) loadedFor = user;
			});
		return () => { stale = true; };
	});
</script>

<svelte:head>
	<title>{text ? `${text} · ` : ''}Ink · laoshi</title>
</svelte:head>

<main class="page ink">
	{#if embedded}
		<div class="return">
			<button class="btn btn-ghost btn-sm" type="button" onclick={() => history.back()}>
				<Icon name="arrow-left" size={18} /> Back to {page.url.pathname.startsWith('/learn/read/') ? 'reading' : 'lesson'}
			</button>
		</div>
	{/if}
	<header>
		<button
			hidden={embedded} class="btn btn-quiet btn-icon back"
			type="button"
			aria-label="Back"
			onclick={() => (history.length > 1 ? history.back() : goto('/'))}
		>
			<Icon name="arrow-left" size={21} />
		</button>
		<h1 class="page-title">Ink</h1>
		<form
			onsubmit={(event) => {
				event.preventDefault();
				open(typed);
			}}
		>
			<label class="sr-only" for="ink-text">Characters to write</label>
			<input
				id="ink-text"
				class="input"
				lang="zh"
				maxlength="40"
				placeholder="Characters to write"
				autocomplete="off"
				bind:value={typed}
			/>
			<button class="btn btn-ink" type="submit" disabled={!hanziIn(typed).length}>Write</button>
		</form>
	</header>

	<div class="modes" role="group" aria-label="Practice mode">
		{#each MODES as item (item.mode)}
			<button
				type="button"
				aria-pressed={mode === item.mode}
				onclick={() => {
					mode = item.mode;
					message = null;
				}}>{item.name}</button
			>
		{/each}
	</div>

	{#if characters.length && mode !== 'free'}
		<div class="subject">
			{#if characters.length > 1}
				<div class="characters" role="group" aria-label="Character">
					{#each characters as option, index (option)}
						<button
							type="button"
							lang="zh"
							aria-pressed={option === character}
							onclick={() => (picked = index)}
							>{mode === 'recall' && option !== character ? '＿' : mode === 'recall' ? index + 1 : option}</button
						>
					{/each}
				</div>
			{/if}
			{#if word && mode !== 'recall'}
				<p><strong>{word.pinyin}</strong> {word.meanings.slice(0, 3).join('; ')}</p>
			{/if}
		</div>
	{/if}

	{#if message}<p class="notice" role="status">{message}</p>{/if}

	{#if mode === 'free'}
		<div class="studio">
			<div class="pad"><InkPad bind:strokes {settings} label="Free writing" /></div>
			<div class="desk">
				<div class="row">
					<button
						class="btn btn-ghost btn-icon"
						type="button"
						aria-label="Undo last stroke"
						disabled={!strokes.length}
						onclick={() => (strokes = strokes.slice(0, -1))}><Icon name="undo" size={20} /></button
					>
					<button
						class="btn btn-ghost btn-icon"
						type="button"
						aria-label="Clear"
						disabled={!strokes.length}
						onclick={() => (strokes = [])}><Icon name="trash" size={20} /></button
					>
					<button
						class="btn btn-primary grow"
						type="button"
						disabled={!strokes.length}
						onclick={saveFree}>Keep this piece</button
					>
				</div>
				<p class="muted small">Free pieces are yours. Nobody grades them.</p>
			</div>
		</div>
	{:else if !character}
		<section class="start">
			<p>Type a word above, or write one from your cards.</p>
			<div class="row wrap">
				{#each suggested.length ? suggested : ['月亮', '你好', '喝茶'] as option (option)}
					<button class="btn btn-ghost pick" type="button" lang="zh" onclick={() => open(option)}>
						{option}
					</button>
				{/each}
			</div>
		</section>
	{:else if mode === 'watch'}
		<div class="studio">
			<div class="pad">
				{#if model}
					<StrokeDemo character={model} />
				{:else if unsupported}
					<div class="printed cjk" lang="zh">{character}</div>
				{:else}
					<div class="skeleton" style="aspect-ratio: 1"></div>
				{/if}
			</div>
			<div class="desk">
				{#if unsupported}
					<p>There is no stroke data for this character yet. You can still write it from memory.</p>
				{/if}
				{#if parts}
					<h2 class="section-title">Inside it</h2>
					<ul>
						{#each parts as [part, role], index (index)}
							<li><span lang="zh" class="cjk">{part}</span> {role}</li>
						{/each}
					</ul>
				{/if}
				<button class="btn btn-primary" type="button" onclick={() => (mode = 'trace')}>
					Trace it
				</button>
			</div>
		</div>
	{:else}
		{#key `${mode}${round}`}
			<WriteCharacter
				{character}
				word={mode === 'recall' ? word : null}
				trace={mode === 'trace'}
				{settings}
				onfinish={finished}
			/>
		{/key}
		{#if mode === 'recall' && !word}
			<p class="muted small center">Write <span lang="zh" class="cjk">{character}</span> without looking at it.</p>
		{/if}
	{/if}

	{#if mode !== 'watch'}
		<details class="settings">
			<summary>Brush and paper</summary>
			<div class="options">
				<label>
					Brush
					<select class="select" bind:value={settings.brush}>
						<option value="brush">Brush</option>
						<option value="pen">Pen</option>
					</select>
				</label>
				<label>
					Width
					<input type="range" min="0.1" max="1" step="0.05" bind:value={settings.size} />
				</label>
				<label>
					Ink
					<select class="select" bind:value={settings.color}>
						<option value="ink">Black</option>
						<option value="cinnabar">Cinnabar</option>
						<option value="jade">Jade</option>
						{#each Object.entries(INKS) as [key, label]}
							{#if owned.includes('ink-' + key)}<option value={key}>{label}</option>{/if}
						{/each}
					</select>
				</label>
				<label>
					Grid
					<select class="select" bind:value={settings.grid}>
						<option value="rice">米 grid</option>
						<option value="cross">田 grid</option>
						<option value="none">None</option>
					</select>
				</label>
				<label>
					Paper
					<select class="select" bind:value={settings.paper}>
						<option value="xuan">Xuan</option>
						<option value="plain">White</option>
						<option value="night">Night</option>
						{#each Object.entries(SHEETS) as [key, label]}
							{#if owned.includes('paper-' + key)}<option value={key}>{label}</option>{/if}
						{/each}
					</select>
				</label>
				{#if owned.some((id) => id.startsWith('seal-'))}
					<label>
						Export seal
						<select class="select" bind:value={settings.seal}>
							<option value="none">None</option>
							{#if owned.includes('seal-yue')}<option value="yue">Study 月</option>{/if}
							{#if owned.includes('seal-spring')}<option value="spring">Spring 春</option>{/if}
						</select>
					</label>
				{/if}
			</div>
			<a href="/progress#shop">Browse ink, paper and seals</a>
		</details>
	{/if}

	{#if appState.me}
		<Gallery
			text={mode === 'free' ? '' : (character ?? '')}
			seal={settings.seal}
			version={galleryVersion}
		/>
	{/if}
	<p class="muted tiny">
		Stroke drawings: Make Me a Hanzi and Arphic Technology,
		<a href="/ink/strokes/ARPHICPL.TXT" target="_blank" rel="noreferrer">Arphic Public License</a>.
	</p>
</main>

<style>
	.ink {
		display: grid;
		gap: 20px;
		max-width: 860px;
	}

	.return {
		position: sticky;
		top: 0;
		z-index: 3;
		background: var(--paper);
		padding-block: 6px;
	}
	.back[hidden] { display: none; }

	header {
		display: flex;
		align-items: center;
		gap: 12px;
	}

	.back {
		margin: 0 -8px 0 -14px;
	}

	/* Wide screens keep the app navigation. */
	@media (min-width: 1000px) {
		.back {
			display: none;
		}
	}

	form {
		display: flex;
		flex: 1 1 260px;
		gap: 8px;
		max-width: 420px;
	}

	form .btn {
		flex: none;
	}

	.modes {
		display: grid;
		grid-template-columns: repeat(4, 1fr);
		border-bottom: 1px solid var(--line-strong);
	}

	.modes button {
		min-height: 48px;
		padding: 4px;
		border: 0;
		border-bottom: 3px solid transparent;
		background: none;
		color: var(--muted);
		font-weight: 700;
	}

	.modes button[aria-pressed='true'] {
		border-color: var(--cinnabar);
		color: var(--ink);
	}

	.subject {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 10px 20px;
	}

	.characters {
		display: flex;
		flex-wrap: wrap;
		gap: 6px;
	}

	.characters button {
		width: 48px;
		height: 48px;
		padding: 0;
		border: 1px solid var(--line-strong);
		border-radius: var(--radius-sm);
		background: var(--card);
		font-family: var(--font-cjk);
		font-size: 1.4rem;
	}

	.characters button[aria-pressed='true'] {
		border-color: var(--cinnabar);
		background: var(--card-bright);
	}

	.studio {
		display: grid;
		gap: 20px;
	}

	.pad {
		width: min(440px, 100%);
		margin: 0 auto;
	}

	.desk,
	.start {
		display: grid;
		align-content: start;
		justify-items: start;
		gap: 12px;
	}

	.desk .row {
		width: 100%;
	}

	.desk ul {
		display: grid;
		gap: 4px;
		margin: 0;
		padding: 0;
		list-style: none;
	}

	.desk .cjk,
	.pick {
		font-size: 1.4rem;
	}

	.pick {
		font-family: var(--font-cjk);
	}

	.printed {
		display: grid;
		place-items: center;
		aspect-ratio: 1;
		border: 1px solid var(--line-strong);
		border-radius: var(--radius-sm);
		background: var(--card-bright);
		font-size: 12rem;
		line-height: 1;
	}

	.settings summary {
		min-height: 44px;
		line-height: 44px;
		font-weight: 600;
		cursor: pointer;
	}

	.options {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
		gap: 12px;
	}

	.options label {
		display: grid;
		gap: 4px;
		font-size: var(--text-sm);
		font-weight: 600;
	}

	input[type='range'] {
		width: 100%;
		min-height: 48px;
		accent-color: var(--jade);
	}

	@media (min-width: 760px) {
		.studio {
			grid-template-columns: 440px minmax(0, 1fr);
		}
	}
</style>
