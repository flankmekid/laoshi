<script lang="ts">
	import { onDestroy, onMount, tick, untrack } from 'svelte';
	import { fade } from 'svelte/transition';
	import art from '$lib/story-art.json';
	import { audioPlayer } from '$lib/audio.svelte';
	import { music } from '$lib/music.svelte';
	import { mandarin, opensPage, pieces, plain, rest, transcript, tune, type Click } from '$lib/story';
	import { backdrop, illustration, performer } from '$lib/storyStage';
	import type { Exchange } from '$lib/world.svelte';
	import Backlog from './Backlog.svelte';
	import Card from './Card.svelte';
	import Menu from './Menu.svelte';
	import Passage from './Passage.svelte';
	import { prefs } from './preferences.svelte';
	let { world, chapter, leave }: { world:Exchange; chapter:string; leave:()=>void } = $props();

	const voices:Record<string,string> = {'Lin Haoran':'story:haoran','Xu Ning':'story:ning',Grandma:'story:grandma:v2'};
	// A tap meant for the text must not land on an answer that has just appeared under it.
	const GUARD = 350;

	// The reader moves through a loaded run on its own and reports back at page turns.
	const loaded = () => {
		const run = world.data!.runs[chapter];
		return {...transcript(run), blocks:run.blocks, replay:run.replay};
	};
	let run = $state.raw(untrack(loaded));
	let first = $state(untrack(() => run.start));
	let at = $state(untrack(() => run.start));
	let typed = $state(0);
	let panel = $state<''|'menu'|'log'|'zoom'|'bare'>('');
	let auto = $state(false);
	let skipping = $state(false);
	let answering = $state(-1);
	let ending = $state(false);
	let settled = $state(false);
	let full = $state(false);
	let probing = $state(false);
	let away = $state(false);
	let voiceError = $state('');
	let evening = $state(false);
	let calm = $state(false);
	let reader = $state<HTMLDialogElement>();
	let page = $state<HTMLDivElement>();

	let clicks = $derived(run.clicks);
	let click = $derived(clicks[at]);
	let block = $derived(click.block);
	let next = $derived<Click|undefined>(clicks[at+1]);
	let length = $derived(pieces(click.beat).length);
	let done = $derived(typed >= length);
	let choices = $derived(!next && block.choices.length ? block.choices : undefined);
	let still = $derived(block.id==='view');
	let save = $derived(world.data!);
	let saver = $derived(!!save.saver);
	let player = $derived(save.profile?.preferred || 'Me');
	let scenery = $derived(backdrop(chapter,block,save,evening));
	let actor = $derived(performer(chapter,clicks,at,save));
	let picture = $derived(illustration(chapter,block,save));
	const view = (each:Click) => backdrop(chapter,each.block,save).wide.desktop + (illustration(chapter,each.block,save)?.full ?? '');
	const opens = (before:Click, after:Click) => opensPage(before,after,view(before)!==view(after));
	let turning = $derived(!!next && (full || opens(click,next)));
	const named = (index:number) => !!clicks[index].beat.who &&
		(index===first || clicks[index-1].beat.who!==clicks[index].beat.who);

	onMount(() => {
		const hour = new Date().getHours();
		evening = hour>=19 || hour<7;
		calm = saver || matchMedia('(prefers-reduced-motion: reduce)').matches;
		prefs.restore();
		reader!.showModal();
		reader!.focus();
		arrive();
		const resized = new ResizeObserver(() => void measure());
		resized.observe(reader!);
		return () => resized.disconnect();
	});
	onDestroy(() => audioPlayer.stop());

	/** Lay out the next line unseen to learn whether it still fits this page. */
	async function measure() {
		if (!next || opens(click,next)) { full = false; return; }
		probing = true;
		await tick();
		if (page) full = page.scrollHeight > page.clientHeight+2;
		probing = false;
	}
	$effect(() => {
		void [at, first, clicks, prefs.pinyin, prefs.english];
		void untrack(measure);
	});

	// Typing
	$effect(() => {
		void click;
		if (panel==='log' || away || untrack(() => done)) return;
		if (calm || skipping || prefs.rate===Infinity) { typed = Infinity; return; }
		let frame = 0;
		let before = performance.now();
		const step = (now:number) => {
			typed += (now-before)/1000*prefs.rate;
			before = now;
			if (!done) frame = requestAnimationFrame(step);
		};
		frame = requestAnimationFrame(step);
		return () => cancelAnimationFrame(frame);
	});
	$effect(() => {
		settled = false;
		if (!done || (!choices && !still)) return;
		if (page && choices) void tick().then(() => page?.scrollTo({top:page.scrollHeight}));
		const timer = setTimeout(() => settled = true, still ? 2400 : GUARD);
		return () => clearTimeout(timer);
	});

	// Automatic reading
	$effect(() => {
		if (!done || !next || panel || away || !(auto || skipping)) return;
		if (!skipping && (audioPlayer.playing || audioPlayer.loading)) return;
		const timer = setTimeout(advance, skipping ? 90 : rest(click.beat));
		return () => clearTimeout(timer);
	});
	$effect(() => { if (!next) skipping = false; });

	// Sound
	$effect(() => {
		if (away || saver || !audioPlayer.effects) return;
		return audioPlayer.ambience(block.scene);
	});
	$effect(() => music.play(music.enabled && !saver && !away ? tune(chapter,block) : undefined));
	$effect(() => music.duck(audioPlayer.playing));
	$effect(() => {
		if (calm) return;
		for (const src of new Set(clicks.slice(at+1,at+12).map((_,i) => performer(chapter,clicks,at+1+i,save)?.src)))
			if (src) new Image().src = src;
	});

	/** Start the line that `at` points to. */
	function arrive() {
		typed = 0;
		voiceError = '';
		audioPlayer.stop();
		if (skipping) return;
		if (click.first && block.cue) audioPlayer.cue(block.cue);
		if (prefs.voice && mandarin(click.beat)) void speak(click);
	}
	function advance() {
		if (!done) { typed = Infinity; return; }
		if (next) {
			if (turning) {
				first = at+1;
				page?.scrollTo({top:0});
			}
			at += 1;
			arrive();
			if (first===at) void report();
			else void tick().then(() => page?.scrollTo({top:page.scrollHeight}));
		} else if (!choices && (settled || !still)) void finish();
	}
	async function finish() {
		if (ending) return;
		ending = true;
		if (still && !calm) await new Promise(resolve => setTimeout(resolve,1100));
		if (!await answer(0)) ending = false;
	}

	// Saving
	let queue:Promise<unknown> = Promise.resolve();
	function queued<T>(job:()=>Promise<T>) {
		const result = queue.then(job);
		queue = result.catch(() => {});
		return result;
	}
	/** Blocks read since the last save, or -1 when another device has gone somewhere else. */
	function unsaved(until:Click) {
		const saved = world.data?.runs[chapter]?.blocks[0].id;
		const from = run.blocks.findIndex(each => each.id===saved);
		return from<0 ? -1 : run.blocks.indexOf(until.block)-from;
	}
	function report() {
		const reached = click;
		return queued(async () => {
			const skip = unsaved(reached);
			return skip<=0 || world.act('advance',chapter,{skip});
		});
	}
	async function answer(number:number) {
		if (answering>=0) return false;
		answering = number;
		const reached = click;
		const saved = await queued(async () => {
			const skip = unsaved(reached);
			return skip>=0 && world.act('advance',chapter,{number,skip});
		});
		answering = -1;
		if (!world.data?.runs[chapter]) { leave(); return true; }
		if (saved || unsaved(reached)<0) {
			run = loaded();
			first = at = run.start;
			page?.scrollTo({top:0});
			arrive();
		}
		return saved;
	}
	function exit() {
		void report();
		leave();
	}

	async function speak(line:Click) {
		voiceError = '';
		if (audioPlayer.playing) return audioPlayer.stop();
		const failed = !await audioPlayer.say(mandarin(line.beat),voices[line.beat.who]).catch(() => false);
		if (failed && audioPlayer.error) voiceError = 'Audio unavailable. You can continue reading.';
	}
	function show(name:typeof panel) {
		panel = panel===name ? '' : name;
		if (!panel) reader?.focus();
	}
	function skim() {
		show('');
		skipping = true;
		if (done) advance();
	}

	const control = (event:Event) => (event.target as Element).closest('button,a,input,label,[role=button],.backlog,.menu');
	function pressed(event:MouseEvent) {
		if (control(event)) return;
		if (skipping) skipping = false;
		else if (panel) show('');
		else advance();
	}
	function key(event:KeyboardEvent) {
		if (event.ctrlKey || event.metaKey || event.altKey || panel==='menu' || panel==='log') return;
		const answers = settled && done && choices;
		const number = Number(event.key)-1;
		switch (event.key) {
			case 'Enter': case ' ':
				if (control(event)) return;
			// falls through
			case 'ArrowRight': case 'ArrowDown':
				if (event.repeat) break;
				if (panel) show('');
				else advance();
				break;
			case 'ArrowUp': case 'PageUp': show('log'); break;
			case 'h': show('bare'); break;
			case 'm': show('menu'); break;
			case 'a': auto = !auto; break;
			default:
				if (!answers || !(number in answers)) return;
				void answer(number);
		}
		event.preventDefault();
	}
	function wheel(event:WheelEvent) {
		if (panel || event.deltaY>=0 || (page && page.scrollTop>0)) return;
		show('log');
	}
</script>

<svelte:document onvisibilitychange={() => {
	away = document.hidden;
	if (away) { audioPlayer.stop(); void report(); }
}} />

{#snippet options(click:Click)}
	<div class="answers" inert={!settled} class:ready={settled}>
		{#each click.block.choices as [label],i}
			<button class:picked={answering===i} onclick={() => answer(i)}>{label}</button>
		{/each}
	</div>
{/snippet}

<!-- svelte-ignore a11y_no_noninteractive_element_interactions, a11y_no_noninteractive_tabindex -->
<dialog bind:this={reader} class="reader" class:calm class:still class:ending tabindex="-1" aria-label="Story reader"
	onclick={pressed} onkeydown={key} onwheel={wheel}
	oncontextmenu={(event) => {if (panel!=='log') {event.preventDefault(); show('menu');}}}
	oncancel={(event) => {event.preventDefault(); if (panel) show(''); else exit();}}>
	{#key scenery.wide.desktop}
		<picture class:paper={block.scene==='application'} class:framed={picture}
			transition:fade={{duration:calm?0:600}}>
			<source media="(max-aspect-ratio:3/4)" srcset={`${scenery.tall.mobile} 540w, ${scenery.tall.desktop} 1080w`} />
			<img alt="" fetchpriority="high" src={scenery.wide.desktop} srcset={`${scenery.wide.mobile} 960w, ${scenery.wide.desktop} 1920w`} />
		</picture>
	{/key}
	{#if actor && !picture}
		{#key actor.src}<img class="actor {actor.kind}" src={actor.src} alt="" transition:fade={{duration:calm?0:180}} />{/key}
	{/if}
	{#if block.scene==='room'}<img class="key" src={art.key[512]} alt="Your studio key"/>{/if}

	{#if !still}
		<div class="veil" class:bare={panel==='bare'}></div>
		<div class="sheet" class:bare={panel==='bare'} bind:this={page} inert={!!panel}>
			{#key first}
				<div class="text">
					{#if first===run.start && clicks[first-1]?.answer}<p class="chosen">{clicks[first-1].answer}</p>{/if}
					{#if picture}
						<button class="picture" aria-label="Enlarge illustration" onclick={() => show('zoom')}><img src={picture.full} alt=""/></button>
					{/if}
					{#each clicks.slice(first,at+1) as line,i (first+i)}
						{@const index=first+i}
						{#if line.first && line.block.card}<Card block={line.block}/>{/if}
						<div class="line">
							<Passage click={line} named={named(index)} typed={index===at?typed:Infinity} past={index<at} {player} {speak}/>
							{#if index===at && done && !choices}
								<span class="glyph" class:turning={turning || !next} aria-hidden="true">
									{#if turning || !next}
										<svg viewBox="0 0 20 20"><path d="M4 2.5h8l4 4v11H4z" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/><path d="M12 2.5v4h4" fill="currentColor"/></svg>
									{:else}
										<svg viewBox="0 0 20 20"><path d="M4 7h12l-6 7z" fill="currentColor"/></svg>
									{/if}
								</span>
							{/if}
						</div>
					{/each}
					{#if choices && done}{@render options(click)}{/if}
					{#if probing && next}
						<div class="probe" aria-hidden="true" inert>
							{#if next.first && next.block.card}<Card block={next.block}/>{/if}
							<div class="line"><Passage click={next} named={named(at+1)} {player} {speak}/><span class="glyph turning"></span></div>
							{#if at+2===clicks.length && next.block.choices.length}{@render options(next)}{/if}
						</div>
					{/if}
				</div>
			{/key}
		</div>
		{#if voiceError || world.error}<p class="problem" role="alert">{world.error || voiceError}</p>{/if}
		<nav class:bare={panel==='bare'} aria-label="Reader">
			{#if auto || skipping}<span class="mode">{skipping ? 'Skipping' : 'Auto'}</span>{/if}
			<button aria-label="Backlog" onclick={() => show('log')}><svg viewBox="0 0 24 24"><path d="M5 7h14M5 12h14M5 17h9"/></svg></button>
			<button aria-label="Menu" aria-expanded={panel==='menu'} onclick={() => show('menu')}><svg viewBox="0 0 24 24"><path d="M6 12h.01M12 12h.01M18 12h.01" stroke-width="3"/></svg></button>
		</nav>
	{:else}
		{#if world.error}<p class="problem" role="alert">{world.error}</p>{/if}
		{#if settled}<span class="glyph turning closing" aria-hidden="true"><svg viewBox="0 0 20 20"><path d="M4 2.5h8l4 4v11H4z" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M12 2.5v4h4" fill="currentColor"/></svg></span>{/if}
	{/if}

	<p class="sr-only" aria-live="polite">{click.beat.who ? (click.beat.who==='Me'?player:click.beat.who)+': ' : ''}{plain(click.beat)}</p>
	{#if !choices && !panel}<button class="sr-only" tabindex="-1" onclick={advance}>{next ? 'Next line' : 'Finish scene'}</button>{/if}

	{#if panel==='zoom' && picture}
		<button class="zoom" aria-label="Close illustration" onclick={() => show('')}><img src={picture.full} alt=""/></button>
	{:else if panel==='log'}
		<Backlog clicks={clicks.slice(0,at+1)} {player} {speak} close={() => show('')}/>
	{:else if panel==='menu'}
		<Menu bind:auto skip={run.replay ? skim : undefined} {saver} log={() => show('log')} hide={() => show('bare')} leave={exit}/>
	{/if}
</dialog>

<style>
	:global(html:has(.reader[open])) {overflow:hidden}
	.reader {position:fixed;inset:0;width:100%;height:100dvh;max-width:none;max-height:none;margin:0;border:0;padding:0;z-index:100;isolation:isolate;overflow:hidden;
		background:#101c1c;color:#fffaf1;overflow-wrap:anywhere;outline:0;cursor:default;
		-webkit-tap-highlight-color:transparent;-webkit-user-select:none;user-select:none;-webkit-touch-callout:none}
	button {font:600 .9rem var(--font-body);color:inherit;background:none;border:0;padding:0;-webkit-tap-highlight-color:transparent}
	picture,picture img,.actor,.veil {position:absolute;inset:0;width:100%;height:100%}
	picture {z-index:-3}
	picture img {object-fit:cover}
	.paper img {filter:blur(6px) brightness(.66)}
	.framed img {filter:brightness(.5) blur(4px)}
	.actor {z-index:-2;object-fit:contain;object-position:center bottom}
	.volunteer {top:5%;height:95%;object-position:center top}
	.key {position:absolute;width:min(24vw,22dvh);top:36%;left:74%;transform:translateX(-50%) rotate(-12deg);filter:drop-shadow(0 6px 12px #23170555);z-index:-1}
	.veil {z-index:-1;background:linear-gradient(90deg,#060c16b8,#070d179e 55%,#070d1759);transition:opacity .25s}
	.bare {opacity:0!important;pointer-events:none}

	.sheet {position:absolute;inset:calc(var(--safe-top) + clamp(56px,9dvh,96px)) 0 calc(var(--safe-bottom) + clamp(20px,5dvh,56px));padding:0 clamp(22px,8vw,150px);
		overflow-y:auto;scrollbar-width:none;transition:opacity .25s;
		font:500 clamp(18px,.7vw + 14px,29px)/1.85 var(--font-body);letter-spacing:.015em;text-shadow:0 1px 4px #000c,0 0 2px #000a}
	.text {max-width:37em;animation:turned .35s ease-out}
	@keyframes turned {from {opacity:0}}
	.calm .text {animation:none}
	.line {margin-bottom:.3em}
	.chosen {margin:0 0 .5em;color:#ffdc91b8}
	.chosen::before {content:'› '}
	.line :global(.passage) {display:inline}
	.glyph {display:inline-block;width:.78em;margin-left:.45em;color:#ffdc91;animation:wait 1s ease-in-out infinite alternate}
	.glyph svg {display:block;width:100%}
	.glyph.turning {width:.9em;animation-name:turn}
	@keyframes wait {to {transform:translateY(.22em)}}
	@keyframes turn {from {transform:rotate(-4deg)} to {transform:rotate(9deg) translateY(-.1em)}}
	.calm .glyph {animation:none}
	.closing {position:absolute;right:calc(28px + env(safe-area-inset-right));bottom:calc(28px + var(--safe-bottom));width:22px;opacity:.8}
	.probe {visibility:hidden}

	.answers {display:flex;flex-direction:column;align-items:flex-start;gap:10px;margin:.9em 0 .4em;opacity:0;transition:opacity .25s}
	.answers.ready {opacity:1}
	.answers button {font:600 .95em/1.4 var(--font-body);text-align:left;text-shadow:none;background:#0d141ec9;border:1px solid #ffdc9188;border-radius:12px;padding:.65em 1.15em;min-height:46px;max-width:100%}
	.answers button:hover,.answers button:focus-visible,.answers .picked {background:#fff0cf;color:#2d251c}

	nav {position:absolute;top:calc(var(--safe-top) + 8px);right:10px;display:flex;align-items:center;transition:opacity .25s}
	nav button {width:46px;height:46px;opacity:.6}
	nav button:hover,nav button[aria-expanded=true] {opacity:1}
	nav svg {width:24px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;filter:drop-shadow(0 1px 3px #000)}
	.mode {font-size:.78rem;letter-spacing:.08em;color:#ffdc91;margin-right:6px}
	.problem {position:absolute;left:50%;bottom:calc(14px + var(--safe-bottom));transform:translateX(-50%);margin:0;background:#3a1914ee;border-radius:14px;padding:8px 16px;font-size:.9rem;width:max-content;max-width:90%}

	.picture {display:block;width:100%;height:clamp(128px,38dvh,460px);margin-bottom:.6em;cursor:zoom-in}
	.picture img,.zoom img {width:100%;height:100%;object-fit:contain;filter:drop-shadow(0 6px 20px #0007)}
	.zoom {position:absolute;inset:0;width:100%;background:#0d1117f5;z-index:5;cursor:zoom-out}
	.reader::after {content:'';position:absolute;inset:0;background:#05070a;opacity:0;pointer-events:none;transition:opacity 1s;z-index:8}
	.ending.still::after {opacity:1}

	@media(min-aspect-ratio:5/4) {
		.actor {left:22%;width:78%}
	}
	@media(max-aspect-ratio:3/4) {
		.veil {background:#070d17a3}
		.actor {top:auto;height:73%;object-fit:cover}
		.actor.volunteer {top:5%;height:95%}
		.key {left:85%;top:33%}
	}
	@media(max-height:520px) {
		.sheet {font-size:17px;line-height:1.7;inset:calc(var(--safe-top) + 14px) 0 calc(var(--safe-bottom) + 10px);padding-right:110px}
	}
</style>
