<script lang="ts">
	import { stage } from '$lib/seasonArt';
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
	let scene = $derived(line?.scene ?? 'study');
	let seasonal = $derived(!['p01','a01'].includes(chapter));
	let shot = $derived(seasonal && line && world.data ? stage(chapter,line,world.data) : undefined);
	let zoom = $state(false);
	let outfit = $derived(chapter==='w05'||chapter==='w06'?'festival':chapter.startsWith('w')?'winter':chapter==='a06'?'rain':'weekend');
	let volunteer = $derived(line && (seasonal || !line.id || ['meet','photo','walk','reason','key'].includes(line.id))
		? volunteerArt(line.speaker) : undefined);
	let portrait = $derived(volunteer && line ? expression(volunteer,line.pose) : undefined);
	let yue = $derived(seasonal ? line?.speaker==='Yue' : scene==='profile' || scene==='study' || (scene==='evening' && line?.speaker==='Yue'));
	let still = $derived(line?.id==='view');
	let parts = $derived(line?.card ? line.card.split('|') : []);
	const voices:Record<string,string> = {'Lin Haoran':'story:haoran','Xu Ning':'story:ning',Grandma:'story:grandma:v2'};
	function background(vertical:boolean) {
		if (shot?.bg) return shot.bg;
		if (scene==='window') return backgrounds['p01.window_memory'].image;
		if (scene==='studio') return backgrounds['a01.arrival.'+(vertical?'p':'v')].image;
		if (Object.hasOwn(locations,scene)) return locations[scene as keyof typeof locations];
		const arrival = scene==='room' && !line?.id ? 'a01.arrival' : scene==='walk' || scene==='room' ? 'gate.close' : scene==='gate' ? 'gate.wide' : '';
		if (arrival) return backgrounds[arrival+(vertical?'.p':'.v')].image;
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
	let meaning = $state(false);
	let auto = $state(false);
	let voiceError = $state('');
	let reduced = $state(false);
	let previous = $derived(run?.history.at(-1)?.line);
	let listening = $derived(line?.listening ?? ['first','second','station','exit','find'].includes(line?.id ?? ''));
	let next = $derived(line?.choices.length === 1 && line.choices[0][0] === 'Continue');
	// Older saves may have joined syllables. Keep those readings together.
	let reading = $derived.by(() => {
		const syllables = line?.py.match(/[\p{L}\p{M}]+/gu) ?? [];
		let index = 0;
		const chars = Array.from(line?.zh.match(/(?:这|哪)儿|./gu) ?? [], char => ({
			char, sound: /\p{Script=Han}/u.test(char) ? syllables[index++] : undefined
		}));
		return index === syllables.length ? chars : null;
	});
	$effect(() => {
		reduced = !!world.data?.saver || matchMedia('(prefers-reduced-motion: reduce)').matches;
	});
	$effect(() => {
		if (line) { meaning = false; zoom = false; }
	});
	$effect(() => {
		if (!auto || meaning || hidden || log || zoom || world.busy || world.error || !line || line.choices.length !== 1 ||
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
	<dialog bind:this={reader} oncancel={(event)=>{if(zoom){event.preventDefault();zoom=false;}else leave();}} class="reader" aria-label="Story reader" class:quiet={reduced} class:seasonal>
		{#key wide.desktop}
		<picture class:paper={scene==='application'} class:airport={scene==='airport'}>
			<source media={shot?.bg?'(max-aspect-ratio:3/4)':'(orientation:portrait)'} srcset={shot?.bg?.portrait ?? (tall.mobile+' 540w, '+tall.desktop+' 1080w')} />
			<img alt="" class="back" fetchpriority="high" src={wide.desktop} srcset={wide.mobile+' 960w, '+wide.desktop+' 1920w'} />
		</picture>
		{/key}
		{#if shot?.insert}
			{#if !log}
				<button class="illustration" class:zoom aria-label={zoom?'Close illustration':'Enlarge illustration'} aria-expanded={zoom} onclick={()=>zoom=!zoom}>
					<img src={shot.insert.full} alt=""/>
				</button>
			{/if}
		{:else if shot?.actor}
			{#key shot.actor}<img class="actor cast" src={shot.actor} alt="" />{/key}
		{:else if yue && !shot?.remote}
			{#key line.pose}<img class="actor" src={seasonal ? '/yue/v1/'+outfit+'/'+line.pose+'.webp' : '/yue/v1/'+line.pose+'.png'} alt="" />{/key}
		{:else if portrait && !shot?.remote}
			{#key portrait}<img class="actor volunteer" src={portrait} alt="" />{/key}
		{/if}
		{#if line.scene==='room'}
			<img class="key" src={art.key[512]} alt="Your studio key"/>
		{/if}
		{#if still && !log}
			<button class="closing" disabled={world.busy} onclick={() => advance(0)}>{run.replay?'Finish replay':'Save window photo'} ›</button>
			{#if world.error}<p role="alert" class="closing-error">{world.error}</p>{/if}
		{:else}
		<header inert={zoom}>
			<button onclick={leave}>‹ Stories</button>
			<button aria-pressed={py} onclick={() => py=!py}>Pinyin</button>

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
			<div class="shade"></div>
			<div class="dialogue" inert={zoom} bind:this={dialogue}>
			{#if next}
				<button class="forward" aria-label="Advance story" disabled={world.busy} onclick={() => advance(0)}></button>
			{/if}

			{#if scene==='application'}
				<div class="letter">
					<small>留学　 /　 Exchange office</small>
					<h2>{parts[1]}</h2>
					{#if parts[2]}<p>{parts[2]}</p>{/if}
					<div class="stamp" aria-hidden="true">留<br/>学</div>
				</div>
			{/if}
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
				{#if previous && previous.scene===scene && !previous.zh && !parts.length && !listening && !previous.card && previous.en.length < 110}
					<p class="previous" aria-hidden="true">{previous.speaker===line.speaker ? "" : previous.speaker+" · "}{previous.en}</p>
				{/if}
				<div class="name"><strong>{line.speaker}</strong>{run.replay ? ' · Replay' : ''}
					{#if line.zh}<button onclick={say} disabled={audioPlayer.loading}>{audioPlayer.playing ? 'Stop' : audioPlayer.loading ? 'Loading…' : 'Listen'}</button>{/if}
				</div>
				{#key line}
					<div class="sentence" aria-live="polite">
						{#if line.zh && !listening}
							{line.inline?.before ?? ''}<button class="phrase" lang="zh-CN" aria-expanded={meaning} onclick={() => meaning=!meaning}>
								{#if !py}
									{line.zh}
								{:else if reading}
									{#each reading as {char,sound}}{#if sound}<ruby>{char}<rt>{sound}</rt></ruby>{:else}{char}{/if}{/each}
								{:else}
									<ruby>{line.zh}<rt>{line.py}</rt></ruby>
								{/if}
							</button>{line.inline?.after ?? ''}
							{#if meaning}<div class="meaning" lang="en">{line.inline?.meaning ?? line.en}</div>{/if}
						{:else}{line.en}{/if}
					</div>
				{/key}
				{#if voiceError || world.error}<p role="alert">{world.error || voiceError}</p>{/if}
				<div class="answers" class:next>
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
	.closing,.closing-error{position:absolute;background:#231e18df;border-radius:18px;padding:8px 14px;left:50%;transform:translateX(-50%);white-space:nowrap}
	.closing{bottom:calc(25px + var(--safe-bottom))}
	.closing-error{top:35%;white-space:normal}
	.reader:not(.quiet) .closing{animation:appear 1.8s ease-in}
	@keyframes appear{0%,55%{opacity:0}100%{opacity:1}}
	.reader:not(.quiet) .back{animation:enter .35s ease-out}
	.paper .back{filter:blur(6px) brightness(.66)}
	.letter{position:relative;align-self:center;font-size:1rem;width:min(85%,500px);background:#fff8e9;box-shadow:0 12px 36px #20180538;color:#352a20;padding:clamp(20px,4vw,36px);border-radius:4px}
	.letter small{display:block;color:#836b58;border-bottom:1px solid #ccbba6;padding-bottom:12px}
	.letter h2{font:500 clamp(1.25rem,3vw,2rem) var(--font-display);margin:18px 38px 4px 0}
	.stamp{position:absolute;bottom:15%;right:5%;border:2px solid;color:#ab482e;padding:3px;transform:rotate(8deg);line-height:1.1}
	@media(orientation:portrait){.airport .back{height:87%;mask-image:linear-gradient(black 80%,transparent)}}
	@media(max-height:520px){.letter{padding:12px}.stamp{display:none}}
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
	.log {position:absolute;bottom:calc(12px + var(--safe-bottom));left:50%;transform:translateX(-50%);width:min(820px,94%);padding:clamp(14px,2vw,24px);background:#201d19f2;border:1px solid #ebd7b85c;border-radius:20px;max-height:calc(100dvh - 105px - var(--safe-top) - var(--safe-bottom));overflow:auto}
	.log {top:calc(80px + var(--safe-top))}
	.log p {margin:14px 0}
	.name {color:#ffe0a6}
	.shade,.forward {position:absolute;inset:0;width:100%;height:100%;border:0;border-radius:0}
	.shade {background:linear-gradient(165deg,#070e1ac9,#0c13245e 48%,#10142518 85%);z-index:0;pointer-events:none}
	.forward {background:transparent;z-index:-1}
	header {position:relative;z-index:2}
	.dialogue {position:absolute;inset:calc(76px + var(--safe-top)) 5% calc(18px + var(--safe-bottom));overflow-y:auto;z-index:2;
		display:flex;flex-direction:column;align-items:flex-start;gap:12px;padding:2vh 0;
		font:500 clamp(20px,2.1vw,43px)/1.62 var(--font-body);letter-spacing:.025em;
		text-shadow:0 2px 6px #000,0 0 2px #000,1px 1px 1px #000,-1px -1px 1px #000}
	.dialogue > * {flex:none;max-width:100%}
	.dialogue:has(.next) > :not(.forward) {pointer-events:none}
	.dialogue button {pointer-events:auto}
	.dialogue:focus-within {scroll-padding:12px}
	.name {gap:18px;font:600 clamp(15px,1.15vw,22px) var(--font-body);min-height:42px}
	.previous {opacity:.52;margin:0}
	.sentence {white-space:pre-wrap}
	.reader:not(.quiet) .sentence {animation:enter .22s ease-out}
	.phrase {display:inline;background:transparent;border:none;border-radius:0;padding:0;max-width:100%;white-space:normal;
		font:500 1.15em/2.1 var(--font-cjk);text-align:left;text-shadow:inherit;color:#fff4d6;vertical-align:baseline}
	.phrase:hover,.phrase[aria-expanded=true] {color:#ffdc91}
	ruby {ruby-position:over;margin-inline:.045em}
	rt {font:600 .47em/1.1 var(--font-body);color:#ffde9e;text-align:center;padding:0 .09em}
	.meaning {width:fit-content;margin-top:8px;font-size:.8em;background:#101823dc;border-left:3px solid #ffdc91;padding:.35em .75em;white-space:normal}
	.answers {align-self:stretch;justify-content:flex-end;margin-top:auto;padding-top:16px;gap:10px}
	.answers button {font-size:clamp(16px,1vw,21px);padding:12px 20px}
	.answers.next button {background:#1218299c;color:white;border:1px solid #fff6}
	.insert,.letter {text-shadow:none;letter-spacing:normal}
	.insert {width:fit-content;margin:0}
	@media(max-height:600px),(max-width:600px){
		.previous {display:none}
		.dialogue {inset:calc(62px + var(--safe-top)) 5% calc(8px + var(--safe-bottom));gap:6px;}

		.answers button {padding:10px 14px}
		.shade {background:linear-gradient(#050c18c9,#0b142875 45%,#11142124)}
	}
	@media(max-height:520px){.actor {width:48%}.dialogue {left:42%;right:3%;font-size:18px}.key{left:28%;top:50%}}
	@media(max-width:520px){header button {padding:6px 7px;font-size:.8rem;white-space:nowrap}header{gap:4px;padding-inline:6px}.key{left:85%;top:33%}.actor{top:auto;bottom:0;height:73%;object-fit:cover;object-position:center bottom}}
	@media(orientation:portrait){.actor.volunteer{top:5%;height:95%;object-fit:cover}}
	.seasonal .shade{background:linear-gradient(transparent 42%,#0e11165c 64%,#101216ed)}
	.seasonal .actor{top:calc(58px + var(--safe-top));height:calc(100% - 58px - var(--safe-top));object-position:center top;object-fit:contain}
	.seasonal .dialogue{inset:auto max(4%,(100% - 1000px)/2) calc(16px + var(--safe-bottom));max-height:calc(100dvh - 94px - var(--safe-top) - var(--safe-bottom));padding:16px 24px;gap:8px;
		background:linear-gradient(115deg,#16191ff2,#171922df);border:1px solid #fff3;border-radius:16px;box-shadow:0 12px 40px #0003;
		font-size:clamp(18px,1.4vw,25px);line-height:1.45;letter-spacing:.01em;text-shadow:none}
	.seasonal .previous{display:none}
	.seasonal .answers{padding-top:2px}
	.seasonal .name{min-height:24px}
	.seasonal .insert{margin:0;padding:7px 12px}
	.illustration{position:absolute;inset:calc(72px + var(--safe-top)) 10% 36%;padding:0;border:0;border-radius:0;background:transparent;z-index:1}
	.illustration img{width:100%;height:100%;object-fit:contain;filter:drop-shadow(0 6px 20px #0007)}
	.illustration.zoom{inset:0;background:#11141af5;z-index:5;cursor:zoom-out}
	.illustration.zoom::after{content:'×';position:absolute;top:calc(14px + var(--safe-top));right:16px;background:#111b;border-radius:50%;font-size:28px;width:42px}
	.seasonal:has(.illustration) .back{filter:brightness(.5) blur(4px)}
	@media(max-width:600px){
		.seasonal .dialogue{inset-inline:3%;bottom:calc(8px + var(--safe-bottom));font-size:17px;padding:12px;gap:6px}
		.seasonal .answers{gap:6px}
		.seasonal .answers button{font-size:15px;padding:8px 12px}
		.illustration:not(.zoom){inset-inline:4%;bottom:44%}
	}
	@media(max-height:540px) and (orientation:landscape){
		.seasonal .dialogue{inset-inline:44% 2%;padding:10px;font-size:16px}
		.illustration:not(.zoom){inset:65px 58% 8px 2%}
		.seasonal .actor{width:43%}
	}
</style>
