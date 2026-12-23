<script lang="ts">
	import { untrack, type Snippet } from 'svelte';
	import { fade } from 'svelte/transition';
	import { compose, onTop, wordFor, type Settings } from '$lib/room';
	let { settings, saver, selected, fresh=[], mark, select, card }: {
		settings:Settings; saver:boolean; selected:string;
		/** Things the learner has not looked at yet. */
		fresh?:string[];
		/** A right or wrong answer to show on something in the room. */
		mark?:{id:string;right:boolean};
		select?:(id:string)=>void;
		/** Shown beside the selected thing. */
		card?:Snippet;
	} = $props();

	// The part of the square canvas that the room fills. Both rooms share it.
	const LEFT = .0385, TOP = .1615, WIDTH = .923, HEIGHT = .677;
	const CARD = 290;
	let viewport = $state<HTMLDivElement>();
	let across = $state(0);
	let down = $state(0);
	let cardHeight = $state(0);
	let reduced = $state(true);
	let failed = $state(false);
	let current = $state.raw<ReturnType<typeof compose>>();
	let tier = $state<'mobile'|'desktop'>('mobile');
	let desired = $derived(compose(settings));
	let fading = $derived(saver || reduced ? 0 : 420);
	let wanted = $derived(desired.layers.map(({files}) => files.mobile).join());
	let shown = $state('');
	// A phone held upright shows part of the room at a useful size, and the rest by swiping.
	let upright = $derived(across<down*.95);
	let width = $derived(Math.min(across*(upright ? 1.75 : .97), down*.97*WIDTH/HEIGHT));
	let canvas = $derived(width/WIDTH);

	$effect(() => {
		const still = matchMedia('(prefers-reduced-motion: reduce)');
		const update = () => reduced = still.matches;
		update();
		still.addEventListener('change',update);
		return () => still.removeEventListener('change',update);
	});
	// Swap complete stacks only. An earlier, slower request must never replace a newer layout.
	$effect(() => {
		if (!canvas) return;
		const key = wanted;
		const target = untrack(() => desired);
		const size = saver || canvas*devicePixelRatio<1000 ? 'mobile' : 'desktop';
		let cancelled = false;
		failed = false;
		Promise.all(target.layers.map(({files}) => {
			const image = new Image();
			image.src = files[size];
			return image.decode();
		})).then(() => {
			if (cancelled) return;
			tier = size;
			current = target;
			shown = key;
		}).catch(() => { if (!cancelled) { failed = true; current = undefined; } });
		return () => { cancelled = true; };
	});

	/** Where something is, in pixels from the corner of the room. */
	function bounds(id:string) {
		const points = desired.targets.find(target => target.id===id)?.hit.flat();
		if (!points) return;
		const xs = points.map(([x]) => (x-LEFT)*canvas), ys = points.map(([,y]) => (y-TOP)*canvas);
		return {left:Math.min(...xs), right:Math.max(...xs), top:Math.min(...ys), bottom:Math.max(...ys)};
	}
	let box = $derived(bounds(selected));
	$effect(() => {
		const middle = box ? (box.left+box.right)/2 : width/2;
		if (viewport && width>across) viewport.scrollTo({left:middle-across/2,
			behavior:untrack(() => reduced) || !box ? 'auto' : 'smooth'});
	});
	let spot = $derived.by(() => {
		if (!box || upright) return '';
		const edge = (across-width)/2, height = width*HEIGHT/WIDTH;
		const right = edge+box.right+14;
		const x = right+CARD<across ? right : Math.max(4,edge+box.left-CARD-14);
		const y = (down-height)/2+(box.top+box.bottom)/2-cardHeight/2;
		return `left:${x}px;top:${Math.max(4,Math.min(y,down-cardHeight-4))}px;width:${CARD}px`;
	});
	// The card covers the lower part of an upright phone, so what it describes moves clear of it.
	let lift = $derived(card && box && upright ? Math.max(0,(down-width*HEIGHT/WIDTH)/2+box.bottom-(down-cardHeight-16)) : 0);
	const rectangle = ([x,y,w,h]:number[]=[0,0,1,1]) => `left:${x*100}%;top:${y*100}%;width:${w*100}%;height:${h*100}%`;
	const outline = (shape:number[][]) => 'polygon('+shape.map(([x,y]) => x*100+'% '+y*100+'%').join(',')+')';
</script>

<div class="stage">
	<div class="viewport" bind:this={viewport} bind:clientWidth={across} bind:clientHeight={down}>
		<div class="room" style:transform={lift ? `translateY(${-lift}px)` : undefined} style:width={width+'px'} style:height={width*HEIGHT/WIDTH+'px'}>
			<div class="canvas" style:width={canvas+'px'} style:height={canvas+'px'} style:left={-LEFT*canvas+'px'} style:top={-TOP*canvas+'px'}>
				{#if current}
					<!-- The old picture stays underneath until the new one covers it. -->
					{#key shown}
						<div class="fill" in:fade={{duration:fading}} out:fade={{delay:fading,duration:0}}>
							{#each current.layers as layer}<img alt="" src={layer.files[tier]} style={rectangle(layer.crop)}/>{/each}
							{#if !saver && !reduced}
								{#if current.steam}<i class="steam" style:left={current.steam[0]*100+'%'} style:bottom={(1-current.steam[1])*100+'%'}></i>{/if}
								{#if settings.atmosphere.startsWith('rain')}<div class="fill rain" style:clip-path={'polygon('+current.window+')'}></div>{/if}
							{/if}
						</div>
					{/key}
					{#if select && shown===wanted}
						{#each desired.targets as {id,hit} (id)}
							{#each hit as shape,part}
								<button class="fill hit" class:active={id===selected} class:right={mark?.id===id && mark.right} class:wrong={mark?.id===id && !mark.right}
									tabindex={part ? -1 : 0} aria-label={'Choose the '+wordFor(id,settings.visit ? {} : settings.styles).gloss} style:clip-path={outline(shape)} onclick={() => select(id)}></button>
							{/each}
						{/each}
						{#each desired.targets.filter(target => fresh.includes(target.id)) as {id,hit} (id)}
							{@const [x,y]=onTop(hit[0])}
							<i class="dot" style:left={x*100+'%'} style:top={y*100+'%'}></i>
						{/each}
					{/if}
				{:else if failed}
					<img class="fill" alt={settings.visit ? 'Yue’s study' : 'Your studio'} src={desired.fallback.mobile}/>
				{/if}
			</div>
		</div>
	</div>
	{#if card && box}<div class="card" class:sheet={upright} style={spot} bind:clientHeight={cardHeight}>{@render card()}</div>{/if}
	{#if failed}<p class="failed" role="status">Showing the basic room. Reconnect or reload to see your own.</p>{/if}
</div>

<style>
	.stage {position:relative;min-height:0;height:100%}
	.viewport {position:absolute;inset:0;overflow:auto hidden;display:grid;place-content:safe center;scrollbar-width:none;overscroll-behavior:contain}
	.room {position:relative;overflow:hidden;transition:transform .3s}
	.canvas,.canvas img {position:absolute;max-width:none}
	.canvas img {pointer-events:none}
	.fill {position:absolute;inset:0;width:100%;height:100%}
	.hit {border:0;padding:0;background:#0000;transition:background .2s;-webkit-tap-highlight-color:transparent}
	.hit:focus-visible,.hit.active {background:#ffde9238}
	.hit.right {background:#8fe0a880}
	.hit.wrong {background:#ff6d5270}
	@media(hover:hover) {.hit:hover {background:#fff4d642}}
	.dot {position:absolute;width:12px;height:12px;margin:-6px;border-radius:50%;background:#fffaf1;box-shadow:0 0 0 5px #fffaf147;pointer-events:none;animation:pulse 2.4s ease-in-out infinite}
	.card {position:absolute;z-index:2}
	.sheet {inset:auto 0 4px}
	.failed {position:absolute;inset:auto 0 8px;text-align:center;font-size:var(--text-sm)}
	.steam {position:absolute;height:6%;width:1%;border-radius:50%;filter:blur(3px);background:#fff9;animation:rise 3s ease-out infinite}
	.rain {background:repeating-linear-gradient(105deg,transparent 0 11px,#dbf1ff38 11px 12px, transparent 12px 23px);background-size:100% 32px;animation:fall .55s linear infinite}
	@keyframes rise {from{opacity:0;transform:scale(.3)}40%{opacity:.55}to{opacity:0;transform:translate(50%,-55%)}}
	@keyframes fall {to{background-position:0 32px}}
	@keyframes pulse {50%{box-shadow:0 0 0 10px #fffaf11a}}
	@media(prefers-reduced-motion:reduce) {.dot {animation:none} .room {transition:none}}
</style>
