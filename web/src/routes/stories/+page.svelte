<script lang="ts">
	import { onMount } from 'svelte';
	import { page } from '$app/state';
	import { Exchange } from '$lib/world.svelte';
	import StoryProfile from '$lib/components/StoryProfile.svelte';
	import {map,story,key} from '$lib/story-art.json';
	import locations from '$lib/arrival-art.json';
	import { audioPlayer } from '$lib/audio.svelte';
	import { volunteerArt } from '$lib/volunteers';
	import { souvenir } from '$lib/seasonArt';
	import Reader from './Reader.svelte';
	const world = new Exchange();
	let save = $derived(world.data);
	let profile = $state(false);
	let active = $state('');
	let quiz = $state('');
	let selected = $state('p01');
	let finished = $state('');
	let replay = $state(false);
	let stall = $derived(save?.cards.some(c=>c.id==='a05' && c.complete));
	const seasons = ['Prologue','Autumn','Winter'];
	const season = (id:string) => id.startsWith('w') ? 2 : id.startsWith('a') ? 1 : 0;
	let act = $derived(season(selected));
	let memories = $derived.by(() => {
		const picks = save?.story_choices ?? {};
		const entries:Record<string,string> = {
			a02: picks.a02?.includes('bedside')?'A delivery label on the nightstand':'Two rackets in the courtyard tree',
			a03: save?.question==='lake'?'A saxophone across West Lake':'Bowls at the serving hatch',
			a04: picks.a04?.includes('carry')?'Two lids and a listening favor':'A clean take in the courtyard',
			a05: 'The last score before Grandma wiped the board',
			a06: picks.a06?.includes('picture')?'A photograph rescued from the rain':'A marked bus ticket',
			w01: picks.w01?.includes('rack')?'Six prints and a browsing rack':'Photographs in the menu holders',
			w02: picks.w02?.includes('repeat')?'A repeat mark in pencil':'A new title pasted over the old one',
			w03: picks.w03?.includes('sour')?'Card night rice · Half the vinegar':'Card night rice · Half the chili oil',
			w04: picks.w04?.includes('dates')?'Saturdays circled in ink':'A strip from page 97',
			w05: picks.w05?.includes('bench')?'Family photo · By the window':'Family photo · By the kitchen',
			w06: 'The courtyard just after the flash'
		};
		return Object.entries(entries).filter(([id])=>picks[id]);
	});
	function current() {
		return save?.cards.find(c=>!c.complete)?.id ?? save?.cards.at(-1)?.id ?? 'p01';
	}
	onMount(() => {
		profile = page.url.searchParams.has('profile');
		void world.load().then(() => {
			const requested = page.url.searchParams.get('chapter');
			selected = save?.cards.find(c=>c.id===requested)?.id ?? current();
		});
	});
	async function start(id:string) {
		void audioPlayer.unlock();
		if (await world.act('start',id)) { active = id; finished = ''; replay = !!save?.runs[id]?.replay; }
	}
	async function test(id:string) {
		if (save?.quiz?.key === id || await world.act('quiz',id)) quiz=id;
	}
	function leave() {
		if (!save?.runs[active]) {
			finished=replay ? '' : active;
			if (!replay && active!=='visit') selected=current();
		}
		active='';
	}
</script>
<svelte:head><title>Stories · Laoshi</title></svelte:head>
<main class="page stories">
	<header>
		<div><p class="page-kicker">Hangzhou · 杭州</p><h1>The exchange year</h1></div>
		<button class="btn btn-quiet btn-sm" onclick={() => profile=!profile}>{profile ? 'Close' : 'Profile'}</button>
	</header>
	{#if world.error}<p role="alert" class="error-box">{world.error} <button class="btn btn-quiet" onclick={() => world.load()}>Refresh</button></p>{/if}
	{#if save}
		{#if world.offline}<p class="muted">Saved copy · Connect to continue.</p>{/if}
		{#if profile}
			<section class="box"><StoryProfile {world} close={() => profile=false} /></section>
		{:else}
			<div class="spread">
				<div class="map">
					<img class="city" src={map.images[1024]} srcset={map.images[1024]+' 1024w, '+map.images[2048]+' 2048w'} sizes="(max-width:760px) 100vw, 620px" alt="Hangzhou" />
					<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
						<path d={`M${map.anchors.yue_study[0]*100} ${map.anchors.yue_study[1]*100} Q47 35 ${map.anchors.campus[0]*100} ${map.anchors.campus[1]*100}`} fill="none" stroke="#984732" stroke-width=".65" stroke-dasharray="1 1.4"/>
					</svg>
					{#if save.layout}
						<a class="pin home" href="/apartment" aria-label="Your studio" style:left={map.anchors.studio[0]*100+'%'} style:top={map.anchors.studio[1]*100+'%'}><img alt="" src={key[128]} /></a>
					{/if}
					{#each save.cards.slice(0,2) as c}
						{@const xy=c.id==='p01'?map.anchors.yue_study:map.anchors.campus}
						<button class="pin" style:left={xy[0]*100+'%'} style:top={xy[1]*100+'%'} class:chosen={selected===c.id} onclick={()=>selected=c.id} aria-label={c.unlocked?c.title:'Locked chapter '+c.id}>
							{c.unlocked ? (c.id==='p01' ? '01' : '02') : '?'}
						</button>
					{/each}
				</div>
				<section class="box path">
					<p class="page-kicker">A year in Hangzhou · {save.cards.filter(c=>c.complete).length}/{save.cards.length}</p>
					<nav aria-label="Story seasons">
						{#each seasons as label,n}
							{@const group=save.cards.filter(c=>season(c.id)===n)}
							{#if group.length}
								<button class="btn btn-quiet btn-sm" aria-pressed={act===n} onclick={()=>selected=(group.find(c=>!c.complete)??group[0]).id}>{label}</button>
							{/if}
						{/each}
					</nav>
					{#if finished}<p role="status">{finished==='p01' ? 'Window memory saved.' : finished==='a01' ? 'Welcome home. Your studio is ready.' : finished==='w06' ? 'Winter complete · Fireworks' : finished==='visit' ? 'Visit saved.' : 'Chapter complete.'}</p>{/if}
					{#each save.cards as c, i}
						{#if season(c.id)===act}
						<article>
							<button class="title" aria-expanded={selected===c.id} onclick={()=>selected=c.id}>
								<span>{String(i+1).padStart(2,'0')} {c.title}</span><small>{save.runs[c.id] ? 'Resume' : c.complete ? 'Complete' : c.unlocked ? 'Ready' : 'Locked'}</small>
							</button>
							{#if selected===c.id}
								{#if c.unlocked}
									<p class="muted small">{c.id==='p01' ? 'Late summer · An online lesson' : c.id==='a01' ? 'Autumn · Arrival in Hangzhou' : seasons[act]+' · Hangzhou'}</p>
									<button class="btn btn-primary" disabled={world.busy} onclick={()=>start(c.id)}>{save.runs[c.id] ? 'Resume' : c.complete ? 'Replay' : 'Begin'}</button>
								{:else if c.ready}
									<p>{c.learned ? 'Lesson completed' : 'Complete the lesson'} · {Math.min(3,c.hits)}/3 words</p>
									<p class="muted small">Practise any of these until you have three correct. {c.missing.join(' · ')}</p>
									<a class="btn btn-primary" href={'/learn/'+c.lesson}>{i ? 'Finding your way' : 'Meeting someone'}</a>
									{#if save.quiz?.key===c.id && quiz===c.id}
										{@const q=save.quiz}
										<p class="small">Check {q.index+1}/5 · Choose the meaning</p>
										<strong lang="zh">{q.text}</strong>
										{#each q.options as answer,n}
											<button class="btn btn-quiet" disabled={world.busy} onclick={()=>world.act('answer',c.id,{number:n})}>{answer}</button>
										{/each}
									{:else}
										{#if save.score?.key===c.id}<p role="status">Last check · {save.score.hits}/5. {save.score.core ? 'Try for three correct.' : 'Review the key sentence.'}</p>{/if}
										<button class="btn btn-quiet" disabled={world.busy} onclick={()=>test(c.id)}>{save.quiz?.key===c.id ? 'Resume check' : 'Already know this? Take a check'}</button>
										<small>Three of five, including the key sentence, unlocks the scene without the lesson.</small>
									{/if}
								{:else}<p>Finish chapter {i} to reveal this stop.</p>{/if}
							{/if}
						</article>
						{/if}
					{/each}
					{#if stall}
						<button class="btn btn-quiet" disabled={world.busy} onclick={()=>start('visit')}>{save.runs.visit?'Resume visit':'Visit Grandma’s stall'} · {save.visits?.length ?? 0}/3</button>
						<small>{save.keepsakes?.includes('celadon')?'Celadon tea set received': 'Help with tea, tend the plants and stay for supper.'}</small>
					{/if}
					{#if save.layout}
						<a class="btn btn-primary" href="/apartment">Visit your studio</a>
						<a class="btn btn-quiet" href="/apartment?visit=yue">Visit Yue’s study</a>
					{/if}
					<a class="btn btn-quiet" href="/friendship">Friendship with Yue</a>
				</section>
			</div>
			{#if save.question}
				<details class="box"><summary>Memories · The view from Yue’s window</summary>
					<img loading="lazy" src={story['p01.window_memory'].image.mobile} srcset={story['p01.window_memory'].image.desktop+' 2x'} alt="Trees and rooftops outside the study" />
					<p>You asked about {save.question==='lake' ? 'West Lake' : 'Yue’s favorite food'}.</p>
					{#if save.layout}
						<div class="keepsakes">
							<img loading="lazy" alt="Campus gate" src={volunteerArt(save.volunteer)?.photo ?? story['a01.gate_photo_plate'].image.mobile}/>
							{#if save.gate_choice}
								<img loading="lazy" alt={save.gate_choice==='wait'?'The print shop':'The bicycle passage'}
									src={locations[save.gate_choice==='wait'?'printshop':'passage'].mobile}/>
							{/if}
							<img loading="lazy" alt="Studio key" src={key[512]}/>
						</div>
						<p>{save.volunteer} met you {save.gate_choice==='wait'?'by the print shop':save.gate_choice==='find'?'at the end of the bicycle passage':'at the gate'} and gave you your key.</p>{/if}
					{#each memories as [id,memory]}
						<p class="memory"><img loading="lazy" src={souvenir(id,save)} alt=""/><small>{id.toUpperCase()}</small> {memory}</p>
					{/each}
				</details>
			{/if}
		{/if}
		{#if active}<Reader {world} chapter={active} {leave} />{/if}
	{:else if !world.error}<div class="spinner"></div>{/if}
</main>
<style>
	.stories {max-width:1120px;display:grid;gap:18px;align-content:start}
	header,.title {display:flex;justify-content:space-between;align-items:center;gap:8px}
	h1 {font:500 clamp(1.7rem,5vw,2.7rem) var(--font-display)}
	.spread {display:grid;grid-template-columns:1.35fr 1fr;gap:16px}
	.map {position:relative;aspect-ratio:16/9;align-self:start;border-radius:22px;overflow:hidden}
	svg {position:absolute;width:100%;height:100%}
	.pin {position:absolute;left:31%;top:67%;transform:translate(-50%,-50%);background:#fff8e6;color:#633f2c;border:3px solid #fff8e6;border-radius:50%;width:48px;height:48px;box-shadow:0 3px 14px #35200d38;font-weight:700}
	.map .city {position:absolute;inset:0;margin:0;height:100%}
	.home{display:grid;place-items:center}
	.home img{margin:0}
	.keepsakes{display:flex;align-items:center;gap:14px}
	.memory{display:flex;gap:12px;align-items:center;border-top:1px solid var(--line);padding-top:10px}
	.memory img{width:clamp(64px,18%,130px);aspect-ratio:4/3;object-fit:cover;margin:0}
	.keepsakes img{width:min(29%,190px);min-width:0}
	.chosen {background:#943e2a;color:white}
	.box {background:var(--card);border:1px solid var(--line);border-radius:20px;padding:20px}
	.path,article {display:grid;gap:10px;align-content:start}
	nav {display:flex;flex-wrap:wrap;gap:4px}
	nav button[aria-pressed=true]{background:#943e2a;color:white}
	article {border-bottom:1px solid var(--line);padding-bottom:14px}
	.title {font:500 1.15rem var(--font-display);color:var(--ink);text-align:left;min-height:44px}
	small {font:var(--text-sm) var(--font-body);color:var(--muted)}
	summary {cursor:pointer;font-weight:600}
	img {width:100%;border-radius:12px;margin:12px 0}
	@media(max-width:760px){.spread{grid-template-columns:1fr;gap:0}.map{min-height:0;aspect-ratio:16/9}.path{margin-top:-18px;position:relative}}
</style>
