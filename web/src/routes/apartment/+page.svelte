<script lang="ts">
	import { onMount,onDestroy } from 'svelte';
	import { page } from '$app/state';
	import { Exchange } from '$lib/world.svelte';
	import { audioPlayer } from '$lib/audio.svelte';
	import { wordPopup } from '$lib/wordpopup.svelte';
	import { catalog, weather, words, icons, studyItems, type Design } from '$lib/room';
	import Studio from './Studio.svelte';
	const world = new Exchange();
	let save = $derived(world.data);
	let visit = $derived(page.url.searchParams.get('visit')==='yue');
	let night = $state(false);
	let shop = $state(false);
	let selected = $state('desk');
	let preview = $state<{id:string;slot:string}|null>(null);
	let lamp = $state(true);
	let sampling = $state(false);
	let variants = $state<Design>({});
	let atmosphere = $state('');
	let layout = $derived.by(()=>{
		const result:Design={...save?.layout};
		if(preview) result[preview.id]=preview.slot;
		if(variants.tea==='tea') result.tea=result.lamp==='desk_left'?'desk_right':'desk_left';
		return result;
	});
	let word = $derived(words[selected]);
	let place = $derived(visit?'yue':'player');
	const names:Design={desk_minimal:'Minimal desk',desk_traditional:'Traditional desk',chair_upholstered:'Upholstered chair',
		chair_wooden:'Wooden chair',bed_navy:'Navy bedding',bed_cream:'Cream bedding',lamp_modern:'Modern lamp',
		rug_patterned:'Patterned rug',rug_woven:'Woven rug',photo_frame:'Framed photo'};
	function title(id:string){return names[id] || id.replaceAll('_',' ')}
	function sample(id:string){
		const category=id==='tea'?'tea':catalog[id].category;
		const key=category==='decor'?'tea':category;
		if(variants[key]===id)delete variants[key];
		else variants[key]=id;
	}
	function changeMode(mode:string){
		preview=null;
		shop=mode==='shop';
		sampling=mode==='sample';
		variants={};
		atmosphere='';
		selected='desk';
	}
	$effect(()=>{ if (visit) changeMode('inspect'); });
	onMount(()=>{
		const hour=new Date().getHours();
		night=hour<7||hour>=19;
		void world.load();
	});
	onDestroy(()=>audioPlayer.stop());
	function select(id:string){
		if(preview && !visit && !save?.layout?.[id]) return;
		selected=id;shop=false;preview=null;
		if (!world.offline && !save?.seen?.includes(id) && !world.busy) void world.act('inspect',id);
	}
	function details(){
		wordPopup.show({text:word.display,lang:'zh',pinyin:word.pinyin,meanings:[word.gloss]},'review',{sentence:word.example});
	}
	async function confirm(){
		if(!preview)return;
		const {id,slot}=preview;
		const owned=save?.owned?.includes(id);
		if(await world.act(owned?'place':'buy',id,{slot})){
			preview=null;selected='desk';
		}
	}
</script>
<svelte:head><title>Studio · Laoshi</title></svelte:head>
<main class="page room">
	<header>
		<div><p class="page-kicker">Hangzhou · 杭州</p><h1>{visit?'Yue’s study':'Your studio'}</h1></div>
		<a class="btn btn-quiet" href="/?study=1">Study</a>
		<a class="btn btn-quiet" href="/stories">Stories</a>
	</header>
	{#if world.error}<p role="alert" class="error-box">{world.error}<button class="btn btn-quiet" onclick={()=>world.load()}>Reload</button></p>{/if}
	{#if save?.layout}
		{#if world.offline}<p>Offline · Reconnect to save changes.</p>{/if}
		<div class="grid">
			<div class="picture">
				{#key visit}
					<Studio settings={{layout,night,visit,lamp,atmosphere,variants,droop:!!save.droop,growth:save.growth??0}}
						saver={!!save.saver} inspecting={!shop&&!sampling} {selected} {select}/>
				{/key}
				<div class="bar">
					<button class="btn btn-quiet btn-sm" onclick={()=>{night=!night;atmosphere=''}}>{night?'Daylight':'Evening'}</button>
					{#if night&&!visit&&layout.lamp&&!atmosphere}
						<button class="btn btn-quiet btn-sm" onclick={()=>lamp=!lamp}>Lamp {lamp?'off':'on'}</button>
					{/if}
					{#if !visit}<button class="btn btn-quiet btn-sm" onclick={()=>changeMode(shop?'inspect':'shop')}>{shop?'Inspect':'Decorate'}</button>{/if}
					<button class="btn btn-quiet btn-sm" onclick={()=>changeMode(sampling?'inspect':'sample')}>{sampling?'Exit preview':'Try styles'}</button>
				</div>
			</div>
			<section>
				{#if sampling}
					<h2>Style preview</h2>
					<p class="small muted">Experimental lighting and furniture. Changes last until you exit this preview.</p>
					<label>Atmosphere
						<select class="select" bind:value={atmosphere}>
							<option value="">Room lighting</option>
							{#each Object.keys(weather[place]) as key}
								<option value={key} disabled={!visit&&weather[place][key].night&&layout.lamp!=='desk_left'}>{title(key)}</option>
							{/each}
						</select>
					</label>
					{#if !visit}
						{#if layout.lamp!=='desk_left'}<small>Place the lamp on the left for night atmospheres.</small>{/if}
						<div class="samples">
							<button aria-pressed={variants.tea==='tea'} onclick={()=>sample('tea')}>
								<img src={icons.tea[128]} alt="" />Tea set
							</button>
							{#each Object.entries(catalog) as [id,item]}
								<button aria-pressed={Object.values(variants).includes(id)} onclick={()=>sample(id)}>
									<img loading="lazy" src={item.thumbnail[128]} alt="" />{title(id)}
								</button>
							{/each}
						</div>
					{/if}
					<button class="btn btn-quiet" onclick={()=>changeMode('inspect')}>Return to room</button>
				{:else if shop&&!visit}
					<h2>Furnishings · {save.coins} coins</h2>
					{#each Object.entries(save.shop) as [id,item]}
						{@const owned=save.owned?.includes(id)}
						<strong class="item"><img src={icons[id][128]} alt=""/>{words[id].gloss} · {owned?'Owned':item.price+' coins'}</strong>
						<div class="actions">
							{#each item.slots as slot}
								<button class="btn btn-quiet btn-sm" aria-pressed={preview?.id===id&&preview.slot===slot} disabled={save.layout[id]===slot||Object.values(save.layout).includes(slot)} onclick={()=>preview={id,slot}}>{title(slot)}</button>
							{/each}
							{#if save.layout[id]}<button class="btn btn-quiet btn-sm" onclick={()=>preview={id,slot:''}}>Remove</button>{/if}
						</div>
					{/each}
					{#if preview}
						{@const owned=save.owned?.includes(preview.id)}
						<button class="btn btn-primary" disabled={world.busy||world.offline||(!owned&&save.coins<save.shop[preview.id].price)} onclick={confirm}>
							{owned?'Confirm placement':'Buy '+words[preview.id].gloss+' · '+save.shop[preview.id].price+' coins'}
						</button>
						<button class="btn btn-quiet" onclick={()=>preview=null}>Cancel</button>
					{:else}
						<button class="btn btn-quiet" onclick={()=>{selected='desk';void world.act('reset')}}>Reset layout · keep purchases</button>
					{/if}
				{:else}
					<div class="actions">
						{#each visit?studyItems:Object.keys(save.layout) as id}
							<button class="btn btn-sm btn-quiet" aria-pressed={selected===id} onclick={()=>select(id)}>{#if icons[id]&&!visit}<img src={icons[id][128]} alt="" width="34" height="34"/>{/if}{words[id].gloss}</button>
						{/each}
					</div>
					<div aria-live="polite">
						<p class="muted">{word.pinyin}</p><h2 lang="zh">{word.display} <small>{word.gloss}</small></h2>
						<p lang="zh">{word.example}</p><p class="muted small">{word.example_en}</p>
					</div>
					<div class="actions">
						<button class="btn btn-quiet btn-sm" onclick={()=>audioPlayer.say(word.example)}>Listen</button>
						<button class="btn btn-quiet btn-sm" onclick={details}>Word & notebook</button>
					</div>
					{#if selected==='desk'}<a class="btn btn-primary" href="/learn">Continue learning</a>
					{:else if selected==='books'||selected==='journal'}<a class="btn btn-primary" href="/notebook">Open notebook</a>
					{:else if selected==='lamp'&&night}<button class="btn btn-primary" onclick={()=>lamp=!lamp}>Turn lamp {lamp?'off':'on'}</button>
					{:else if selected==='lamp'||selected==='bed'}<button class="btn btn-primary" onclick={()=>night=!night}>Switch lighting</button>
					{:else if selected==='plant'}
						<p class="small">{save.droop?'A little thirsty': ['Newly planted','Young','Growing','Mature'][save.growth??0]}</p>
						<button class="btn btn-primary" disabled={world.busy||save.watered===save.today} onclick={()=>world.act('water')}>{save.watered===save.today?'Watered today':'Water plant'}</button>
					{/if}
				{/if}
				<hr/>
				<button class="btn btn-quiet btn-sm" onclick={()=>world.act('home',save?.home==='apartment'?'study':'apartment')}>{save.home==='apartment'?'Use Study as Home':'Use apartment as Home'}</button>
				<label class="small"><input type="checkbox" checked={save.saver} onchange={e=>world.act('saver','',{number:Number(e.currentTarget.checked)})}/> Battery saver</label>
			</section>
		</div>
	{:else if save}<a href="/stories" class="btn btn-primary">Complete your arrival to get the key</a>
	{:else if !world.error}<div class="spinner"></div>{/if}
</main>
<style>
	.room {max-width:1180px}
	.item{display:flex;align-items:center;gap:12px}
	.item img,.samples img{height:56px;width:56px;object-fit:contain}
	.item,.samples button,option{text-transform:capitalize}
	.samples{display:grid;grid-template-columns:repeat(auto-fit,minmax(90px,1fr));gap:6px;max-height:42dvh;overflow:auto}
	.samples button{display:grid;justify-items:center;align-content:start;border:1px solid var(--line);border-radius:12px;padding:8px;font-size:var(--text-sm)}
	.actions button{min-height:44px}
	section{min-width:0}
	@media(min-width:781px){.picture{position:sticky;top:3rem;align-self:start}}
	header,.bar,.actions {display:flex;align-items:center;gap:6px;flex-wrap:wrap}
	header div{margin-right:auto}
	h1,h2 {font:500 clamp(1.65rem,3vw,2.4rem) var(--font-display)}
	h2 small {font:var(--text-base) var(--font-body)}
	.grid{display:grid;grid-template-columns: minmax(0,1.8fr) minmax(295px,1fr);align-items:center;gap:18px;margin-top:12px}
	.picture{position:relative;min-width:0}
	.bar{justify-content:center;margin-top:0;position:relative}
	section{display:grid;gap:14px;padding:20px;border:1px solid var(--line);border-radius:20px;background:var(--card)}
	[aria-pressed=true]{background:var(--jade-wash);color:var(--jade-deep)}
	hr{height:1px;border:0;background:var(--line)}
	@media(max-width:780px){.grid{grid-template-columns:1fr}.picture{width:min(100%,480px);margin:-5% auto 0}section{padding:14px}}
</style>
