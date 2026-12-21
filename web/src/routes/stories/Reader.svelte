<script lang="ts">
	import { volunteerArt, expression } from '$lib/volunteers';
	import art from '$lib/story-art.json';
	import locations from '$lib/arrival-art.json';
	import { onMount, onDestroy, untrack } from 'svelte';
	import { audioPlayer } from '$lib/audio.svelte';
	import type { Exchange } from '$lib/world.svelte';
	let { world, chapter, leave }: { world:Exchange; chapter:string; leave:()=>void } = $props();
	const backgrounds:Record<string,{image:{mobile:string;desktop:string}}> = art.story;
	let evening = $state(false);
	onMount(()=>{const h=new Date().getHours(); evening=h>=19 || h<7});
	let run = $derived(world.data?.runs[chapter]);
	let line = $derived(run?.line);
	let volunteer = $derived(line && (!line.id || ['meet','photo','walk','reason','key'].includes(line.id))
		? volunteerArt(line.speaker) : undefined);
	let portrait = $derived(volunteer && line ? expression(volunteer,line.pose) : undefined);
	let scene = $derived(line?.scene ?? 'study');
	let yue = $derived(scene==='profile' || scene==='study' || (scene==='evening' && line?.speaker==='Yue'));
	let still = $derived(line?.id==='view');
	let parts = $derived(line?.card ? line.card.split('|') : []);
	const voices:Record<string,string> = {'Lin Haoran':'story:haoran','Xu Ning':'story:ning',Grandma:'story:grandma'};
	function background(vertical:boolean) {
		if (scene==='window') return backgrounds['p01.window_memory'].image;
		if (scene==='studio') return backgrounds['a01.arrival.'+(vertical?'p':'v')].image;
		if (Object.hasOwn(locations,scene)) return locations[scene as keyof typeof locations];
		const shot = scene==='room' && !line?.id ? 'a01.arrival' : scene==='walk' || scene==='room' ? 'gate.close' : scene==='gate' ? 'gate.wide' : '';
		if (shot) return backgrounds[shot+(vertical?'.p':'.v')].image;
		const night = scene==='evening' || (!line?.id && evening);
		return backgrounds['yue.'+(night?'night':'day')+(vertical?'.portrait':'.landscape')].image;
	}
	let wide = $derived(background(false));
	let tall = $derived(background(true));
	let hidden = $state(false);
	let sound = $state(true);
	let dialogue = $state<HTMLDivElement>();
	$effect(() => {
		if (hidden || !sound || world.data?.saver) return;
		return audioPlayer.ambience(scene);
	});
	$effect(() => {
		const cue = line?.cue;
		if (cue && untrack(() => sound && !hidden)) untrack(() => audioPlayer.cue(cue));
		if (dialogue) dialogue.scrollTop = 0;
	});
	let reader = $state<HTMLDialogElement>();
	$effect(() => {
		if (reader && !reader.open) reader.showModal();
	});
	let log = $state(false);
	let py = $state(true);
	let english = $state(true);
	let auto = $state(false);
	let voiceError = $state('');
	let typed = $state(0);
	let reduced = $state(false);
	$effect(() => {
		const text = line?.zh ?? '';
		reduced = !!world.data?.saver || matchMedia('(prefers-reduced-motion: reduce)').matches;
		typed = reduced ? text.length : 0;
		if (!text || reduced) return;
		const timer = setInterval(() => {
			if (typed < text.length) typed++;
			else clearInterval(timer);
		},65);
		return () => clearInterval(timer);
	});
	$effect(() => {
		if (!auto || hidden || log || world.busy || world.error || !line || line.choices.length !== 1 ||
			line.choices[0][0]!=='Continue' || audioPlayer.playing || audioPlayer.loading) return;
		const timer = setTimeout(() => { if (!document.hidden) void advance(0); }, Math.max(4600,line.en.length*95));
		return () => clearTimeout(timer);
	});
	onDestroy(() => audioPlayer.stop());
	async function advance(number:number) {
		audioPlayer.stop();
		voiceError = '';
		if (await world.act('advance',chapter,{number}) && !world.data?.runs[chapter]) leave();
	}
	async function say() {
		if (!line) return;
		try {
			if (audioPlayer.playing) return audioPlayer.stop();
			const current = line;
			if (!await audioPlayer.say(current.zh,voices[current.speaker]) && current === line)
				voiceError = 'Audio unavailable. You can continue reading.';
		} catch { voiceError = 'Audio unavailable. You can continue reading.'; }
	}
</script>

{#if line && run}
	<dialog bind:this={reader} oncancel={leave} class="reader" aria-label="Story reader" class:quiet={reduced}>
		{#key wide.desktop}
		<picture class:paper={scene==='application'} class:airport={scene==='airport'}>
			<source media="(orientation:portrait)" srcset={tall.mobile+' 540w, '+tall.desktop+' 1080w'} />
			<img alt="" class="back" src={wide.desktop} srcset={wide.mobile+' 960w, '+wide.desktop+' 1920w'} />
		</picture>
		{/key}
		{#if yue}
			{#key line.pose}<img class="actor" src={'/yue/v1/'+line.pose+'.png'} alt="" />{/key}
		{:else if portrait}
			{#key portrait}<img class="actor volunteer" src={portrait} alt="" />{/key}
		{/if}
		{#if line.scene==='room'}
			<img class="key" src={art.key[512]} alt="Your studio key"/>
		{/if}
		{#if still && !log}
			<button class="closing" disabled={world.busy} onclick={() => advance(0)}>{run.replay?'Finish replay':'Save window photo'} ›</button>
			{#if world.error}<p role="alert" class="closing-error">{world.error}</p>{/if}
		{:else}
		<header>
			<button onclick={leave}>‹ Stories</button>
			<button aria-pressed={py} onclick={() => py=!py}>Pinyin</button>
			<button aria-pressed={english} onclick={() => english=!english}>EN</button>
			<button aria-pressed={auto} onclick={() => auto=!auto}>Auto</button>
			<button aria-pressed={sound} onclick={() => sound=!sound}>SFX</button>
			<button aria-pressed={log} onclick={() => log=!log}>Log</button>
		</header>
		{#if log}
			<div class="log">
				<h2>Dialogue history</h2>
				{#each run.history as entry}
					<p><strong>{entry.line.speaker}</strong> · {entry.line.zh}<br/>{entry.line.en}</p>
					{#if entry.answer !== 'Continue'}<p>› {entry.answer}</p>{/if}
				{:else}<p>Your conversation begins here.</p>{/each}
				<button onclick={() => log=false}>Return</button>
			</div>
		{:else}
			{#if scene==='profile' && !parts.length}<div class="record">●　Tutor introduction</div>{/if}
			{#if scene==='application'}
				<div class="letter">
					<small>留学　 /　 Exchange office</small>
					<h2>{parts[1]}</h2>
					{#if parts[2]}<p>{parts[2]}</p>{/if}
					<div class="stamp" aria-hidden="true">留<br/>学</div>
				</div>
			{/if}
			<div class="dialogue" bind:this={dialogue}>
				{#if parts.length && scene!=='application'}
					<div class="insert">
						{#if line.id==='horse' || line.id==='slip'}
							<svg viewBox="0 0 100 90" width="70" role="img" aria-label="Yue’s drawing of a horse">
								<path fill="#734334" d="M75 26Q97 31 91 86H58L45 47Z"/>
								<path fill="#cf8658" stroke="#573727" stroke-width="3" d="M30 33Q17 2 28 9L46 21L60 20Q78 -6 76 16L73 33Q77 46 64 58L45 78Q16 88 10 69Q6 58 26 45Z"/>
								<path fill="#f3c59a" d="M11 63Q18 49 37 63T30 79Q10 79 11 63Z"/>
								<path stroke="#422b26" stroke-width="5" stroke-linecap="round" d="M35 32l5 -3m11 1 11 4 M38 41v2m17 -1v2M19 64h1m11 3h1"/>
							</svg>
						{/if}
						<div><small>{parts[0]}</small><b>{parts[1]}</b>{parts[2]??''}</div>
					</div>
				{/if}
				<div class="name"><strong>{line.speaker}</strong>{run.replay ? ' · Replay' : ''}
					{#if line.zh}<button onclick={say} disabled={audioPlayer.loading}>{audioPlayer.playing ? 'Stop' : 'Listen'}</button>{/if}</div>
				<div aria-live="polite"><span class="sr-only">{line.zh}</span>
					{#if line.zh}
					{#if py}<p class="pinyin">{line.py}</p>{/if}
					<p class="han" aria-hidden="true" lang="zh">{line.zh.slice(0,typed)}</p>
					{/if}
					{#if english || !line.zh}<p>{line.en}</p>{/if}
				</div>
				{#if voiceError || world.error}<p role="alert">{world.error || voiceError}</p>{/if}
				<div class="answers">
					{#each line.choices as choice,i}
						<button disabled={world.busy} onclick={() => advance(i)}>{choice[0]} ›</button>
					{:else}
						<button disabled={world.busy} onclick={() => advance(0)}>{run.replay ? 'Finish replay' : 'Finish scene'} ›</button>
					{/each}
				</div>
			</div>
		{/if}
		{/if}
	</dialog>
{/if}
<svelte:document onvisibilitychange={() => {hidden=document.hidden; if(hidden) audioPlayer.stop()}} />
<style>
	.insert{display:flex;align-items:center;gap:14px;background:#fff2d6;color:#493923;border-radius:10px;padding:10px 16px;margin-bottom:12px;font-size:.95rem}
	.insert small,.insert b{display:block}
	.insert small{text-transform:uppercase;letter-spacing:.11em;color:#735740;font-size:.72rem}
	.insert b{font-size:1.18rem;line-height:1.45}
	.record,.closing,.closing-error{position:absolute;background:#231e18df;border-radius:18px;padding:8px 14px;left:50%;transform:translateX(-50%);white-space:nowrap}
	.record{top:calc(76px + var(--safe-top));color:#ffc7a6;font-size:.8rem}
	.closing{bottom:calc(25px + var(--safe-bottom))}
	.closing-error{top:35%;white-space:normal}
	.reader:not(.quiet) .closing{animation:appear 1.8s ease-in}
	@keyframes appear{0%,55%{opacity:0}100%{opacity:1}}
	.reader:not(.quiet) .back{animation:enter .35s ease-out}
	.paper .back{filter:blur(6px) brightness(.66)}
	.letter{position:absolute;left:50%;top:30%;transform:translate(-50%,-50%) rotate(-2deg);width:min(85%,500px);background:#fff8e9;box-shadow:0 12px 36px #20180538;color:#352a20;padding:clamp(20px,4vw,36px);border-radius:4px}
	.letter small{display:block;color:#836b58;border-bottom:1px solid #ccbba6;padding-bottom:12px}
	.letter h2{font:500 clamp(1.25rem,3vw,2rem) var(--font-display);margin:18px 38px 4px 0}
	.stamp{position:absolute;bottom:15%;right:5%;border:2px solid;color:#ab482e;padding:3px;transform:rotate(8deg);line-height:1.1}
	@media(orientation:portrait){.airport .back{height:87%;mask-image:linear-gradient(black 80%,transparent)}}
	@media(max-height:520px){.letter{left:21%;top:50%;width:38%;padding:12px}.stamp{display:none}}
	.reader {margin:0;border:0;padding:0;width:100%;max-width:none;max-height:none;overflow-wrap:anywhere;position:fixed;inset:0;height:100dvh;background:linear-gradient(155deg,#436659,#172d29 60%,#13211f);color:#fffaf1;z-index:100;isolation:isolate;overflow:hidden}
	.back,.actor {position:absolute;inset:0;width:100%;height:100%;object-fit:cover;z-index:-2}
	.actor {object-fit:contain;object-position:center bottom;z-index:-1;animation:enter .2s ease-out}
	.volunteer {top:5%;height:95%;object-position:center top}
	.quiet .actor {animation:none}
	@keyframes enter {from{opacity:.7;transform:translateY(3px)}}
	.key{position:absolute;width:min(24vw,22dvh);top:36%;left:74%;transform:translateX(-50%) rotate(-12deg);filter:drop-shadow(0 6px 12px #23170555)}
	header,.name,.answers {display:flex;align-items:center;gap:6px;flex-wrap:wrap}
	header {padding:calc(var(--safe-top) + 10px) 12px 24px;background:linear-gradient(#0008,transparent);flex-wrap:nowrap;overflow-x:auto}
	header button:first-child,.name strong {margin-right:auto}
	button {font:600 .9rem var(--font-body);color:inherit;background:#211e1bd9;border:1px solid #fff4;padding:9px 13px;border-radius:20px;min-height:42px}
	button[aria-pressed=true],.answers button {background:#fff5e3;color:#31271f}
	.dialogue,.log {position:absolute;bottom:calc(12px + var(--safe-bottom));left:50%;transform:translateX(-50%);width:min(820px,94%);padding:clamp(14px,2vw,24px);background:#201d19f2;border:1px solid #ebd7b85c;border-radius:20px;max-height:calc(100dvh - 105px - var(--safe-top) - var(--safe-bottom));overflow:auto}
	.log {top:calc(80px + var(--safe-top))}
	.log p {margin:14px 0}
	.name,.pinyin {color:#ebc991}
	.han {font:clamp(1.25rem,3vw,1.8rem) var(--font-cjk);margin:3px 0 7px;min-height:1.4em}
	.answers {justify-content:flex-end;margin-top:12px}
	@media(max-height:520px){.actor {width:48%}.dialogue {left:auto;right:2%;transform:none;width:56%}.key{left:39%;top:50%}}
	@media(max-width:520px){header button {padding:6px 7px;font-size:.8rem;white-space:nowrap}header{gap:4px;padding-inline:6px}.key{left:85%;top:33%}.actor{bottom:auto;top:3%;height:77%;object-position:center top}}
	@media(orientation:portrait){.actor.volunteer{top:5%;height:95%;object-fit:cover}}
</style>
