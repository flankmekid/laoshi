<script lang="ts">
	import { onDestroy, onMount, tick } from 'svelte';
	import { fade } from 'svelte/transition';
	import { page } from '$app/state';
	import { audioPlayer } from '$lib/audio.svelte';
	import { BLURBS, SEASONS, cover, gallery, people, places, recap, season } from '$lib/chapters';
	import { CREDIT, music } from '$lib/music.svelte';
	import { map } from '$lib/story-art.json';
	import { Exchange } from '$lib/world.svelte';
	import StoryProfile from '$lib/components/StoryProfile.svelte';
	import Gallery from './Gallery.svelte';
	import People from './People.svelte';
	import Reader from './Reader.svelte';
	import Unlock from './Unlock.svelte';

	const TABS = ['Story','Memories','People','Profile'] as const;
	const world = new Exchange();
	let save = $derived(world.data);
	let tab = $state<typeof TABS[number]>('Story');
	let active = $state('');
	let selected = $state('p01');
	let finished = $state('');
	let replay = $state(false);
	let calm = $state(false);
	let away = $state(false);
	let strip = $state<HTMLOListElement>();

	let index = $derived(Math.max(0, save?.cards.findIndex(c => c.id===selected) ?? 0));
	let card = $derived(save?.cards[index]);
	let next = $derived(save?.cards.find(c => !c.complete));
	let act = $derived(season(selected));
	// Locked chapters stay a surprise, so the last open one keeps the background.
	let scenery = $derived(save && cover(card?.ready || card?.complete ? selected : next?.id ?? selected, save));
	const number = (at:number) => String(at+1).padStart(2,'0');

	onMount(() => {
		calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
		if (page.url.searchParams.has('profile')) tab = 'Profile';
		void world.load().then(() => {
			const requested = page.url.searchParams.get('chapter');
			choose(save?.cards.find(c => c.id===requested)?.id ?? current());
		});
	});
	onDestroy(() => music.play());
	$effect(() => {
		if (!active) music.play(music.enabled && !save?.saver && !away ? 'water-lily' : undefined);
	});

	const current = () => (save?.cards.find(c => !c.complete) ?? save?.cards.at(-1))?.id ?? 'p01';
	function choose(id:string) {
		selected = id;
		void tick().then(() => {
			const tile = strip?.querySelector<HTMLElement>('[aria-current]');
			strip?.scrollTo({left:(tile?.offsetLeft ?? 0)-(strip.clientWidth-(tile?.offsetWidth ?? 0))/2, behavior:calm ? 'auto' : 'smooth'});
		});
	}
	async function start(id:string) {
		void audioPlayer.unlock();
		if (await world.act('start',id)) { active = id; finished = ''; replay = !!save?.runs[id]?.replay; }
	}
	function leave() {
		if (!save?.runs[active] && !replay) {
			finished = active;
			if (active!=='visit') choose(current());
		}
		active = '';
	}
	function announce(id:string) {
		if (id==='visit') return 'Visit saved.';
		if (id==='a01') return 'Welcome home. Your studio is ready.';
		const gift = Object.values(save?.shop ?? {}).some(item => item.gift===id);
		return `${save?.cards.find(c => c.id===id)?.title} finished. There’s a new memory${gift ? ', and something for your studio' : ''}.`;
	}
</script>

<svelte:head><title>Stories · Laoshi</title></svelte:head>
<svelte:document onvisibilitychange={() => away=document.hidden} onpointerdown={() => {if (!active) music.resume();}}/>

{#if scenery}
	<div class="backdrop" class:calm class:dim={tab!=='Story'} aria-hidden="true">
		{#key scenery.wide.desktop}
			<picture transition:fade={{duration:calm ? 0 : 900}}>
				<source media="(max-aspect-ratio:3/4)" srcset={`${scenery.tall.mobile} 540w, ${scenery.tall.desktop} 1080w`}/>
				<img alt="" src={scenery.wide.desktop} srcset={`${scenery.wide.mobile} 960w, ${scenery.wide.desktop} 1920w`}/>
			</picture>
		{/key}
	</div>
{/if}
<main class="page on-art stories">
	<header>
		<div class="heading"><h1>The exchange year</h1><p>Hangzhou · <span lang="zh">杭州</span></p></div>
		<nav aria-label="Stories">
			{#each TABS as name}<button aria-pressed={tab===name} onclick={() => tab=name}>{name}</button>{/each}
		</nav>
	</header>
	{#if world.error}<p role="alert" class="error-box">{world.error} <button class="btn btn-quiet" onclick={() => world.load()}>Refresh</button></p>{/if}

	{#if save && card}
		{#if world.offline}<p class="muted">Saved copy. Connect to continue.</p>{/if}
		{#if tab==='Memories'}
			<Gallery slots={gallery(save)}/>
		{:else if tab==='People'}
			<People list={people(save)}/>
		{:else if tab==='Profile'}
			<div class="panel"><StoryProfile {world} close={() => tab='Story'}/></div>
		{:else}
			<section class="chapter" aria-label="Chapter">
				{#if finished}<p class="finished" role="status">{announce(finished)}</p>{/if}
				<p class="when">{SEASONS[act]} · Chapter {index+1}</p>
				{#if card.unlocked || card.ready}
					<h2>{card.title==='?' ? 'Locked' : card.title}</h2>
					{#if card.unlocked}
						<p class="blurb">{BLURBS[card.id]}</p>
						{#if card.complete}
							<ul class="recap">{#each recap(card.id,save) as line}<li>{line}</li>{/each}</ul>
						{/if}
						<div class="actions">
							<button class="btn btn-primary play" disabled={world.busy} onclick={() => start(card.id)}>{save.runs[card.id] ? 'Continue' : card.complete ? 'Play again' : 'Begin'}</button>
							{#if next && next.id!==card.id}
								<button class="btn btn-ghost" onclick={() => choose(next.id)}>Go to chapter {save.cards.indexOf(next)+1}</button>
							{/if}
						</div>
					{:else}<Unlock {world} {card}/>{/if}
				{:else}
					<h2>Not yet</h2>
					<p class="blurb">Finish chapter {index} to open this one.</p>
					{#if next}<div class="actions"><button class="btn btn-ghost" onclick={() => choose(next.id)}>Go to chapter {save.cards.indexOf(next)+1}</button></div>{/if}
				{/if}
			</section>

			<section aria-label="Chapters">
				<div class="seasons">
					{#each SEASONS as label,n}
						{@const group=save.cards.filter(c => season(c.id)===n)}
						<button aria-pressed={act===n} onclick={() => choose((group.find(c => !c.complete) ?? group[0]).id)}>
							{label} <small>{group.filter(c => c.complete).length}/{group.length}</small>
						</button>
					{/each}
				</div>
				<ol class="strip" bind:this={strip}>
					{#each save.cards as c,i (c.id)}
						{#if season(c.id)===act}
							{@const open=c.unlocked || c.ready}
							<li><button class="tile" class:locked={!open} aria-current={selected===c.id || undefined} onclick={() => choose(c.id)}>
								<img src={cover(c.id,save).wide.mobile} alt=""/>
								<span class="name"><b>{number(i)}</b> {c.unlocked ? c.title : open ? 'Locked' : '?'}</span>
								{#if c.complete}<span class="mark"><svg viewBox="0 0 16 16" role="img" aria-label="Finished"><path d="m3.5 8.5 3 3 6-7"/></svg></span>
								{:else if save.runs[c.id]}<span class="mark word">In progress</span>{/if}
							</button></li>
						{/if}
					{/each}
				</ol>
			</section>

			<section class="places" aria-label="Places" style:background-image={`linear-gradient(#0d1312c9,#0d1312c9),url(${map.images[1024]})`}>
				<h3>Places</h3>
				<div class="spots">
					{#each places(save) as {name,note,image,href,visit}}
						{#snippet spot()}<img loading="lazy" src={image} alt=""/><span><b>{name}</b><small>{note}</small></span>{/snippet}
						{#if visit}<button class="spot" disabled={world.busy} onclick={() => start('visit')}>{@render spot()}</button>
						{:else}<a class="spot" {href}>{@render spot()}</a>{/if}
					{/each}
				</div>
			</section>
		{/if}
		<footer>
			<button aria-pressed={music.enabled} onclick={() => music.setEnabled(!music.enabled)}>Music {music.enabled ? 'on' : 'off'}</button>
			<small>{CREDIT.titles} by <a href={CREDIT.site} target="_blank" rel="noreferrer">{CREDIT.artist}</a>, <a href={CREDIT.licence} target="_blank" rel="license noreferrer">CC BY 4.0</a>, {CREDIT.changes}.</small>
		</footer>
		{#if active}<Reader {world} chapter={active} {leave}/>{/if}
	{:else if !world.error}<div class="spinner"></div>{/if}
</main>

<style>
	.backdrop {position:fixed;inset:0 0 0 var(--rail);z-index:-1;overflow:hidden;background:#101615}
	.backdrop picture,.backdrop img {position:absolute;inset:0;width:100%;height:100%}
	.backdrop img {object-fit:cover;animation:drift 44s ease-in-out infinite alternate}
	.backdrop::after {content:'';position:absolute;inset:0;transition:background-color .4s;
		background:linear-gradient(90deg,#090d0fd9,#090d0f73 45%,#090d0f1f 75%),linear-gradient(#090d0f80,#090d0f00 24%,#090d0f00 45%,#090d0fd9)}
	.dim::after {background-color:#090d0fb8}
	.calm img {animation:none}
	@keyframes drift {to {transform:scale(1.07) translate(-1%,1%)}}

	.stories {width:min(1560px,100%);flex:1;display:flex;flex-direction:column;gap:clamp(16px,2.4vh,26px);padding-inline:clamp(16px,4vw,64px)}
	header {display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:6px 24px}
	h1 {font:500 var(--text-xl) var(--font-display)}
	.heading p {margin:0;font-size:var(--text-sm);color:var(--muted)}
	nav,.seasons {display:flex;gap:2px}
	nav button,.seasons button,footer button {background:none;border:0;color:var(--muted);font:600 var(--text-base) var(--font-body);min-height:44px;padding:0 14px;border-radius:0;box-shadow:inset 0 -2px #0000}
	nav button:hover,.seasons button:hover {color:var(--ink)}
	nav button[aria-pressed=true],.seasons button[aria-pressed=true] {color:var(--ink);box-shadow:inset 0 -2px #ffdc91}
	.seasons small {font-weight:500;opacity:.75}

	.chapter {flex:1;display:flex;flex-direction:column;align-items:flex-start;justify-content:flex-end;gap:12px;min-height:clamp(250px,42vh,520px);text-shadow:0 1px 10px #000a}
	.chapter p,.recap {margin:0}
	.when {color:#ffdc91;font-weight:600}
	h2 {font:500 clamp(2.3rem,5.4vw,4.6rem)/1.05 var(--font-display);letter-spacing:-.02em;max-width:14em}
	.blurb {font-size:clamp(1.05rem,1.3vw,1.3rem);line-height:1.5;max-width:34em}
	.recap {list-style:none;padding:0 0 0 14px;border-left:2px solid #ffdc91a6;line-height:1.6;color:var(--muted)}
	.finished {background:#0d1312d9;border:1px solid #ffdc9173;border-radius:12px;padding:10px 16px}
	.actions {display:flex;flex-wrap:wrap;gap:10px;margin-top:6px;text-shadow:none}
	.play {min-width:168px;min-height:54px;font-size:1.1rem}

	.strip {list-style:none;margin:6px 0 0;padding:4px;display:flex;gap:12px;overflow-x:auto;scrollbar-width:none;position:relative}
	.strip li {flex:1 0 clamp(150px,13vw,230px);max-width:260px}
	.tile {position:relative;display:block;width:100%;aspect-ratio:16/10;padding:0;border:0;border-radius:12px;overflow:hidden;color:#fffaf1;background:#101615;outline:1px solid #ffffff3d}
	.tile[aria-current] {outline:3px solid #ffdc91}
	.tile img {width:100%;height:100%;object-fit:cover;transition:transform .4s}
	.tile:hover img {transform:scale(1.05)}
	.locked img {filter:blur(9px) brightness(.4) saturate(.5);transform:scale(1.15)!important}
	.name {position:absolute;inset:auto 0 0;padding:26px 12px 9px;text-align:left;font:600 var(--text-sm)/1.25 var(--font-body);background:linear-gradient(#0000,#090d0fe0)}
	.name b {color:#ffdc91;margin-right:.2em}
	.mark {position:absolute;top:8px;right:8px;display:grid;place-items:center;min-width:24px;height:24px;border-radius:12px;background:#ffdc91;color:#2d251c}
	.mark svg {width:14px;fill:none;stroke:currentColor;stroke-width:2.4;stroke-linecap:round;stroke-linejoin:round}
	.word {padding:0 10px;font:700 .75rem var(--font-body)}

	.places {border-radius:20px;border:1px solid var(--line);padding:14px 16px 16px;background-size:cover;background-position:center}
	h3 {font:500 var(--text-lg) var(--font-display);margin-bottom:10px}
	.spots {display:grid;gap:10px;grid-template-columns:repeat(auto-fit,minmax(min(100%,210px),1fr))}
	.spot {display:flex;align-items:center;gap:12px;padding:8px;min-height:72px;border:1px solid #ffffff2b;border-radius:14px;background:#0d1312b3;color:inherit;font:inherit;text-align:left;text-decoration:none}
	.spot:hover {background:#26302d}
	.spot img {width:84px;height:60px;object-fit:cover;border-radius:9px;flex:none}
	.spot b,.spot small {display:block}
	.spot small {color:var(--muted);font-size:var(--text-xs)}

	.panel {background:#121817eb;border:1px solid var(--line);border-radius:20px;padding:clamp(16px,2vw,28px);max-width:900px}
	footer {display:flex;flex-wrap:wrap;align-items:center;gap:2px 12px;color:var(--muted);margin-top:auto}
	footer button {padding:0;font-size:var(--text-sm)}
	footer small {font-size:.75rem}
	footer a {color:inherit}
	@media(max-width:760px) {
		.backdrop::after {background:linear-gradient(#090d0f99,#090d0f40 22%,#090d0fd1 58%,#090d0ff2)}
		header {gap:0}
		nav {width:100%;justify-content:space-between}
		nav button {padding:0 4px}
		.chapter {min-height:clamp(260px,46vh,420px)}
		.strip {margin-inline:calc(-1*clamp(16px,4vw,64px));padding-inline:clamp(16px,4vw,64px)}
		.play {flex:1}
		.spots {grid-template-columns:1fr 1fr}
		.spot {flex-direction:column;align-items:stretch;gap:6px}
		.spot img {width:100%;height:76px}
	}
	@media(prefers-reduced-motion:reduce) {.tile img {transition:none}}
</style>
