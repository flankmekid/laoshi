<script lang="ts">
	import { fade } from 'svelte/transition';
	import { compose, words, type Settings } from '$lib/room';
	let {settings, saver, selected, select, inspecting}:{
		settings:Settings; saver:boolean; selected:string; select:(id:string)=>void; inspecting:boolean
	}=$props();
	let viewport:HTMLDivElement;
	let zoom = $state(false);
	let mobile = $state(true);
	let reduced = $state(true);
	let failed = $state(false);
	let current = $state.raw<ReturnType<typeof compose>>();
	let loadedTier = $state<'mobile'|'desktop'>('mobile');
	let desired = $derived(compose(settings));
	$effect(()=>{
		const small = matchMedia('(max-width: 760px)');
		const still = matchMedia('(prefers-reduced-motion: reduce)');
		function update(){ mobile=small.matches; reduced=still.matches; }
		update();
		small.addEventListener('change',update);
		still.addEventListener('change',update);
		return ()=>{small.removeEventListener('change',update);still.removeEventListener('change',update)};
	});
	// Swap complete stacks only. An earlier, slower request must never replace a newer layout.
	$effect(()=>{
		const target = desired;
		const tier = saver || (mobile && !zoom) ? 'mobile' : 'desktop';
		let cancelled=false;
		failed=false;
		Promise.all(target.layers.map(({files})=>{
			const image=new Image();
			image.src=files[tier];
			return image.decode();
		})).then(()=>{
			if(cancelled)return;
			loadedTier=tier;
			current=target;
		}).catch(()=>{if(!cancelled){failed=true;current=undefined}});
		return ()=>{cancelled=true};
	});
	function toggleZoom(){
		zoom=!zoom;
		requestAnimationFrame(()=>{
			if(!viewport)return;
			viewport.scrollLeft=(viewport.scrollWidth-viewport.clientWidth)/2;
			viewport.scrollTop=(viewport.scrollHeight-viewport.clientHeight)/2;
		});
	}
	function rectangle([x,y,w,h]:number[]=[0,0,1,1]){
		return 'left:'+x*100+'%;top:'+y*100+'%;width:'+w*100+'%;height:'+h*100+'%';
	}
</script>

<button class="zoom btn btn-quiet btn-sm" aria-pressed={zoom} onclick={toggleZoom}>{zoom?'Fit room':'Zoom in'}</button>
<div class="viewport" bind:this={viewport}>
	<div class="studio" class:zoom>
		{#if current}
			{#key current}
				<div class="stack" in:fade={{duration:saver||reduced?0:420}}>
					{#each current.layers as layer}
						<img alt="" src={layer.files[loadedTier]} style={rectangle(layer.crop)} />
					{/each}
					{#if !saver && !reduced}
						{#if current.steam}
							<i class="steam" style:left={current.steam[0]*100+'%'} style:bottom={(1-current.steam[1])*100+'%'}></i>
						{/if}
						{#if settings.atmosphere.startsWith('rain')}
							<div class="rain" style:clip-path={'polygon('+current.window+')'}></div>
						{/if}
					{/if}
				</div>
			{/key}
			{#if inspecting && current===desired}
				{#each current.targets as target}
					{#each target.hit as poly}
						<button class="hit" class:active={target.id===selected} tabindex="-1"
							aria-label={'Inspect '+words[target.id]?.gloss}
							style:clip-path={'polygon('+poly.map(([x,y])=>x*100+'% '+y*100+'%').join(',')+')'}
							onclick={()=>select(target.id)}></button>
					{/each}
				{/each}
			{/if}
		{:else}
			<img class="fallback" alt={settings.visit?"Yue’s study":"Starter studio"} src={desired.fallback.mobile}/>
		{/if}
	</div>
</div>
{#if failed}<p class="small" role="status">Showing the basic room. Reconnect or reload for all layers.</p>{/if}
<style>
	.viewport{width:100%;overflow:auto;aspect-ratio:1;overscroll-behavior:contain}
	.studio{position:relative;aspect-ratio:1;isolation:isolate}
	.studio.zoom{width:160%}
	button.zoom{position:absolute;z-index:2;top:3%;right:2%;background:var(--card);border:1px solid var(--line)}
	.stack,.hit,.fallback,.rain{position:absolute;inset:0;width:100%;height:100%}
	img{position:absolute;max-width:none;pointer-events:none}
	.hit{background:transparent;transition:background .2s}
	.hit.active{background:#ffde9221}
	@media(hover:hover){.hit:hover{background:#fff4d63d}}
	.steam{position:absolute;height:6%;width:1%;border-radius:50%;filter:blur(3px);background:#fff9;animation:rise 3s ease-out infinite}
	.rain{background:repeating-linear-gradient(105deg,transparent 0 11px,#dbf1ff38 11px 12px, transparent 12px 23px);background-size:100% 32px;animation:fall .55s linear infinite}
	@keyframes rise{from{opacity:0;transform:scale(.3)}40%{opacity:.55}to{opacity:0;transform:translate(50%,-55%)}}
	@keyframes fall{to{background-position:0 32px}}
</style>
