<script lang="ts">
	import { onMount } from 'svelte';
	import { audioPlayer } from '$lib/audio.svelte';
	import SpeakButton from '$lib/components/SpeakButton.svelte';
	import { wordFor, type Design } from '$lib/room';
	let { places, styles, onmark, onclose }: {
		places:string[]; styles:Design; onmark:(mark?:{id:string;right:boolean})=>void; onclose:()=>void;
	} = $props();
	const ROUNDS = 8;
	let order = $state<string[]>([]);
	let at = $state(0);
	let missed = $state<string[]>([]);
	let note = $state('');
	let pinyin = $state(false);
	let waiting = false;
	let timer:ReturnType<typeof setTimeout>;
	let word = $derived(order[at] && wordFor(order[at],styles));

	const say = () => { if (word) void audioPlayer.say(word.display); };
	function begin() {
		const pool = [...places];
		for (let i=pool.length-1;i>0;i--) {
			const j = Math.floor(Math.random()*(i+1));
			[pool[i],pool[j]] = [pool[j],pool[i]];
		}
		order = pool.slice(0,ROUNDS);
		at = 0; missed = []; note = ''; waiting = false;
		say();
	}
	onMount(() => {
		begin();
		return () => { clearTimeout(timer); audioPlayer.stop(); onmark(); };
	});
	export function tap(id:string) {
		if (!word || waiting) return;
		const right = id===order[at];
		onmark({id,right});
		clearTimeout(timer);
		if (right) {
			waiting = true;
			note = `${word.display} · ${word.gloss}`;
			timer = setTimeout(() => {
				onmark(); waiting = false; note = ''; at++;
				if (at<order.length) say();
				else audioPlayer.cue('finish');
			}, 1100);
		} else {
			if (!missed.includes(order[at])) missed.push(order[at]);
			const other = wordFor(id,styles);
			note = `That’s ${other.display}, ${other.gloss}.`;
			timer = setTimeout(() => onmark(), 900);
		}
	}
</script>

<div class="hunt" aria-live="polite">
	{#if word}
		<div class="word">
			{#if pinyin}<small>{word.pinyin}</small>{/if}
			<strong lang="zh">{word.display}</strong>
		</div>
		<SpeakButton text={word.display}/>
		<p>{note || 'Tap it in the room.'}</p>
		<span class="count">{at+1}/{order.length}</span>
		<button class="btn btn-quiet btn-sm" aria-pressed={pinyin} onclick={() => pinyin=!pinyin}>Pinyin</button>
	{:else}
		<p><strong>{order.length-missed.length} of {order.length}</strong> on the first try.
			{#if missed.length}<span>Look again at <span lang="zh">{missed.map(id => wordFor(id,styles).display).join('、')}</span>.</span>{/if}</p>
		<button class="btn btn-primary btn-sm" onclick={begin}>Play again</button>
	{/if}
	<button class="btn btn-quiet btn-sm" onclick={onclose}>{word ? 'Stop' : 'Done'}</button>
</div>

<style>
	.hunt {display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:6px 14px;min-height:64px}
	.word {display:grid;justify-items:center}
	.word strong {font:600 2rem/1.15 var(--font-cjk-display)}
	small,.count {color:var(--muted);font-size:var(--text-sm)}
	p {margin:0;min-width:11em}
</style>
