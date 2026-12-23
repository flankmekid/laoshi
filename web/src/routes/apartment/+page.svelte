<script lang="ts">
	import { onDestroy, onMount } from 'svelte';
	import { fade } from 'svelte/transition';
	import { page } from '$app/state';
	import { audioPlayer } from '$lib/audio.svelte';
	import { gallery } from '$lib/chapters';
	import Icon from '$lib/components/Icon.svelte';
	import MemoryViewer from '$lib/components/MemoryViewer.svelte';
	import SpeakButton from '$lib/components/SpeakButton.svelte';
	import { arrange, compose, outside, postcard, sky, weather, wordFor } from '$lib/room';
	import { wordPopup } from '$lib/wordpopup.svelte';
	import { Exchange } from '$lib/world.svelte';
	import Decorate from './Decorate.svelte';
	import Hunt from './Hunt.svelte';
	import Studio from './Studio.svelte';

	const NOW = 'now';
	const SKIES:Record<string,string> = {[NOW]:'Right now','':'Daylight',overcast_morning:'Grey morning',rain_afternoon:'Rain',
		sunset:'Sunset',clear_night:'Night',rain_night:'Rainy night',spring:'Spring',autumn:'Autumn',winter:'Winter'};
	const world = new Exchange();
	let save = $derived(world.data);
	let visit = $derived(page.url.searchParams.get('visit')==='yue');
	let panel = $state<''|'decorate'|'light'|'hunt'|'more'>('');
	let selected = $state('');
	let picked = $state('');
	let light = $state(NOW);
	let lamp = $state(true);
	let clock = $state(new Date());
	let mark = $state<{id:string;right:boolean}>();
	let hunt = $state<Hunt>();
	let viewer = $state<MemoryViewer>();

	let atmosphere = $derived(light===NOW ? sky(clock) : light);
	let night = $derived(!!weather.player[atmosphere]?.night);
	// Something that isn't owned yet is tried out in the room before it is bought.
	let arrangement = $derived.by(() => {
		const layout = save?.layout ?? {}, styles = save?.styles ?? {};
		if (panel!=='decorate' || !picked || !save || save.owned?.includes(picked)) return {layout,styles};
		return arrange(layout,styles,picked,save.shop[picked]);
	});
	let settings = $derived({...arrangement,visit,lamp,atmosphere,droop:!!save?.droop,growth:save?.growth ?? 0});
	let places = $derived(compose(settings).targets.map(target => target.id));
	let styles = $derived(visit ? {} : arrangement.styles);
	let word = $derived(selected ? wordFor(selected,styles) : undefined);
	let memories = $derived(save ? gallery(save).filter(slot => !!slot) : []);

	onMount(() => {
		void world.load();
		const timer = setInterval(() => clock = new Date(), 60_000);
		return () => clearInterval(timer);
	});
	onDestroy(() => audioPlayer.stop());
	$effect(() => { void visit; show(''); });

	function show(name:typeof panel) {
		panel = name; picked = ''; selected = '';
	}
	function select(id:string) {
		if (panel==='hunt') return hunt?.tap(id);
		if (panel) show('');
		selected = selected===id ? '' : id;
		if (selected && !world.offline && !save?.seen?.includes(id) && !world.busy) void world.act('inspect',id);
	}
	function details() {
		if (word) wordPopup.show({text:word.display,lang:'zh',pinyin:word.pinyin,meanings:[word.gloss]},'review',{sentence:word.example});
	}
</script>

<svelte:head><title>Studio · Laoshi</title></svelte:head>
<svelte:window onkeydown={(event) => {if (event.key==='Escape') show('');}}/>

{#key outside(atmosphere).desktop}
	<img class="outside" class:rainy={atmosphere==='rain_night'} src={outside(atmosphere).mobile} alt="" transition:fade={{duration:600}}/>
{/key}
<main class="on-art home">
	<header>
		<h1 class="sr-only">{visit ? 'Yue’s study' : 'Your studio'}</h1>
		{#if save?.layout}
			<nav aria-label="Rooms">
				<a href="/apartment" aria-current={visit ? undefined : 'page'}>Your studio</a>
				<a href="/apartment?visit=yue" aria-current={visit ? 'page' : undefined}>Yue’s study</a>
			</nav>
			<p class="coins"><Icon name="coin" size={18}/> {save.coins}<span class="sr-only"> coins</span></p>
		{/if}
	</header>

	{#if save?.layout}
		{#snippet card()}
			{#if word}
				<article>
					<button class="close" aria-label="Close" onclick={() => selected=''}><Icon name="x" size={18}/></button>
					<p class="pinyin">{word.pinyin}</p>
					<div class="term"><strong lang="zh">{word.display}</strong><span>{word.gloss}</span><SpeakButton text={word.display}/></div>
					<p lang="zh" class="example">{word.example}</p>
					<p class="english">{word.example_en}</p>
					<div class="actions">
						{#if selected==='desk'}<a class="btn btn-primary btn-sm" href="/learn">Study here</a>
						{:else if selected==='books' || selected==='journal'}<a class="btn btn-primary btn-sm" href="/notebook">Your notebook</a>
						{:else if selected==='lamp' && night}<button class="btn btn-primary btn-sm" onclick={() => lamp=!lamp}>Turn it {lamp ? 'off' : 'on'}</button>
						{:else if selected==='lamp' || selected==='bed'}<button class="btn btn-primary btn-sm" onclick={() => light=night ? '' : 'clear_night'}>{night ? 'Morning' : 'Evening'}</button>
						{:else if selected==='decor' && styles.decor==='photo_frame'}<button class="btn btn-primary btn-sm" onclick={() => viewer?.open(1)}>Look through your photos</button>
						{:else if selected==='plant'}<button class="btn btn-primary btn-sm" disabled={world.busy || save.watered===save.today} onclick={() => world.act('water')}>{save.watered===save.today ? 'Watered today' : save.droop ? 'It’s thirsty. Water it' : 'Water it'}</button>{/if}
						<button class="btn btn-quiet btn-sm" onclick={details}>More about this word</button>
					</div>
				</article>
			{/if}
		{/snippet}
		{#key visit}
			<Studio {settings} saver={!!save.saver} {selected} {mark} {card} select={panel==='decorate' ? undefined : select}
				fresh={panel ? [] : places.filter(id => id!==selected && !save.seen?.includes(id))}/>
		{/key}

		<section class="dock" class:open={panel}>
			{#if world.error}<p role="alert">{world.error} <button class="btn btn-quiet btn-sm" onclick={() => world.load()}>Reload</button></p>{/if}
			{#if world.offline}<p>Offline. Reconnect to save changes.</p>{/if}
			{#if panel==='decorate'}
				<Decorate {save} busy={world.busy || world.offline} bind:picked act={(op,key='',extra={}) => world.act(op,key,extra)}/>
			{:else if panel==='light'}
				<ul class="skies">
					{#each Object.entries(SKIES) as [id,name]}
						{@const key=id===NOW ? sky(clock) : id}
						<li><button aria-pressed={light===id} onclick={() => light=id}>
							<span class="sky" class:yue={visit} style:background-image={`url(${postcard(visit ? 'yue' : 'player',key)})`}></span>{name}
						</button></li>
					{/each}
				</ul>
			{:else if panel==='hunt'}
				<Hunt bind:this={hunt} {places} {styles} onmark={(next) => mark=next} onclose={() => show('')}/>
			{:else if panel==='more'}
				<div class="more">
					<button class="btn btn-ghost btn-sm" disabled={world.busy} onclick={() => world.act('home',save.home==='apartment' ? 'study' : 'apartment')}>{save.home==='apartment' ? 'Open the app in Yue’s study room' : 'Open the app here'}</button>
					<a class="btn btn-ghost btn-sm" href="/?study=1">Go to the home screen</a>
					<label><input type="checkbox" checked={save.saver} onchange={(event) => world.act('saver','',{number:Number(event.currentTarget.checked)})}/> Battery saver</label>
				</div>
			{/if}
			<nav class="tools" aria-label="Studio">
				{#if !visit}<button aria-pressed={panel==='decorate'} onclick={() => show(panel==='decorate' ? '' : 'decorate')}><Icon name="brush" size={20}/>Decorate</button>{/if}
				<button aria-pressed={panel==='light'} onclick={() => show(panel==='light' ? '' : 'light')}><Icon name="lightbulb" size={20}/>Light</button>
				<button aria-pressed={panel==='hunt'} onclick={() => show(panel==='hunt' ? '' : 'hunt')}><Icon name="search" size={20}/>Word hunt</button>
				<button aria-pressed={panel==='more'} onclick={() => show(panel==='more' ? '' : 'more')}><Icon name="sliders" size={20}/>More</button>
			</nav>
		</section>
		<MemoryViewer bind:this={viewer} {memories}/>
	{:else if world.error}<p role="alert" class="locked">{world.error} <button class="btn btn-ghost" onclick={() => world.load()}>Reload</button></p>
	{:else if save}<div class="locked"><p>Your studio is waiting in Hangzhou. You get the key at the end of The Wrong Gate.</p><a href="/stories" class="btn btn-primary">Go to Stories</a></div>
	{:else}<div class="spinner"></div>{/if}
</main>

<style>
	.outside {position:fixed;inset:0 0 0 var(--rail);z-index:-1;width:calc(100% - var(--rail));height:100%;object-fit:cover;filter:blur(9px) brightness(.5) saturate(.85);transform:scale(1.05);transition:filter 1s}
	.outside.rainy {filter:blur(9px) brightness(.17) saturate(.6) hue-rotate(20deg)}
	.home {flex:1;min-height:0;display:grid;grid-template:auto minmax(0,1fr) auto / minmax(0,1fr);padding:0 var(--gutter) calc(10px + var(--scene-dock,0px))}
	header {display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:48px}
	header nav {display:flex}
	header a {display:grid;place-items:center;min-height:44px;padding:0 14px;color:var(--muted);font:500 var(--text-lg) var(--font-display);text-decoration:none}
	header a[aria-current] {color:var(--ink);box-shadow:inset 0 -2px var(--gold)}
	.coins {display:flex;align-items:center;gap:6px;margin:0;font-weight:700;color:var(--gold)}

	article {position:relative;padding:14px 16px;border:1px solid var(--line);border-radius:18px;background:#141a18f2;box-shadow:0 18px 40px #0008}
	article p {margin:0}
	.close {position:absolute;top:4px;right:4px;display:grid;place-items:center;width:44px;height:44px;border:0;background:none;color:var(--muted)}
	.pinyin {color:var(--gold)}
	.term {display:flex;align-items:center;gap:10px}
	.term strong {font:600 2.1rem/1.2 var(--font-cjk-display);white-space:nowrap}
	.example {font-size:1.1rem;margin-top:6px!important}
	.english {color:var(--muted);font-size:var(--text-sm)}
	.actions {display:flex;flex-wrap:wrap;gap:4px;margin-top:10px}

	.dock {width:fit-content;max-width:100%;margin-inline:auto;padding:6px 14px;border:1px solid var(--line);border-radius:22px;background:#121816d9}
	.dock.open {width:min(1180px,100%)}
	.dock > p {margin:4px 0;text-align:center;font-size:var(--text-sm)}
	.tools {display:flex;justify-content:center;gap:4px}
	.tools button {display:flex;align-items:center;justify-content:center;gap:8px;min-height:48px;padding:0 18px;border:0;border-radius:14px;background:none;color:var(--muted);font:600 var(--text-sm) var(--font-body)}
	.tools button:hover {color:var(--ink)}
	.tools button[aria-pressed=true] {color:var(--ink);background:#ffffff1f}
	.skies {list-style:none;margin:4px 0;padding:2px;display:flex;gap:8px;overflow-x:auto;scrollbar-width:thin}
	.skies li {flex:1 0 98px}
	.skies button {width:100%;padding:4px 4px 8px;border:1px solid var(--line);border-radius:12px;background:#ffffff0f;color:var(--ink);font:600 var(--text-xs) var(--font-body)}
	.skies button[aria-pressed=true] {border-color:var(--gold);background:#ffdc9124}
	/* The window, close up. */
	.sky {display:block;aspect-ratio:1.36;margin-bottom:6px;border-radius:8px;background-size:330%;background-position:74% 34%}
	.sky.yue {background-position:9% 40%}
	.more {display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:10px 16px;padding:8px 0}
	.more label {display:flex;align-items:center;gap:8px;min-height:44px}
	.locked {grid-row:2;place-self:center;display:grid;justify-items:center;gap:14px;max-width:34ch;text-align:center}
	.spinner {grid-row:2;place-self:center}
	/* A phone on its side: the room takes the height and the tools stand beside it. */
	@media(max-height:500px) and (max-width:999px) {
		.home {grid-template:minmax(0,1fr) / minmax(0,1fr) auto;gap:10px;margin-top:-50px}
		header {position:absolute;z-index:31;top:calc(12px + var(--safe-top));left:180px;right:150px}
		.dock {align-self:end;max-height:calc(100% - 60px);overflow:auto}
		.dock.open {width:min(46vw,420px)}
		.tools {flex-direction:column}
		.open .tools {flex-direction:row}
		.tools button {min-height:44px;padding:0 12px}
		.open .tools button {font-size:0;gap:0}
	}
	@media(max-width:560px) {
		.home {padding-inline:10px}
		.dock {padding:4px 6px}
		.tools button {flex:1;flex-direction:column;gap:2px;padding:6px 2px;font-size:var(--text-xs)}
	}
</style>
