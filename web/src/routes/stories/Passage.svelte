<script lang="ts">
	import { mandarin, phrases, pieces, type Click } from '$lib/story';
	import { audioPlayer } from '$lib/audio.svelte';
	import { prefs } from './preferences.svelte';
	let { click, named=false, typed=Infinity, past=false, player, speak }: {
		click:Click; named?:boolean; typed?:number; past?:boolean; player:string;
		speak:(click:Click)=>void;
	} = $props();
	let who = $derived(click.beat.who);
	let list = $derived(pieces(click.beat).list);
	let zh = $derived(mandarin(click.beat));
	let open = $state(false);
	let revealed = $state(false);
	// With voices on, listening questions are heard before they are read.
	let masked = $derived(!!click.block.listening && !!zh && prefs.voice && !past && !revealed);
	let speaking = $derived(!past && (audioPlayer.playing || audioPlayer.loading));
	function toggle(event:Event) {
		event.preventDefault();
		event.stopPropagation();
		open = !open;
	}
</script>

{#snippet speaker(label:string)}
	<button class="speaker" class:speaking aria-label={label} onclick={() => speak(click)}>
		<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M3 7.5h3L10.5 4v12L6 12.5H3z" fill="currentColor"/><path d="M13 7.2q2.2 2.8 0 5.6M15.4 5q4 5 0 10" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>
	</button>
{/snippet}

<div class="passage" class:past class:spoken={!!who}>
	{#if named}<span class="who">{who==='Me' ? player : who}</span>{/if}
	{#if masked}
		<span class="masked">{@render speaker('Listen again')}<button class="show" onclick={() => revealed=true}>Show text</button></span>
	{:else}
		<span class="words">
			{#each list as piece}{#if piece.kind==='text'}{@const cut=Math.max(0,typed-piece.from)}{piece.text.slice(0,cut)}{#if cut<piece.text.length}<span class="unseen">{piece.text.slice(cut)}</span>{/if}{:else}<span
				class="phrase" role="button" tabindex="0" lang="zh-CN" aria-expanded={open} aria-label={piece.phrase[0]}
				onclick={toggle} onkeydown={(event) => {if (event.key==='Enter'||event.key===' ') toggle(event);}}
				>{#each piece.chars as {char,sound},i}{@const unseen=piece.from+i>=typed}{#if sound && prefs.pinyin}<ruby class:unseen>{char}<rt>{sound}</rt></ruby>{:else}<span class:unseen>{char}</span>{/if}{/each}</span>{/if}{/each}{#if zh}{@render speaker('Hear this line')}{/if}
		</span>
		{#if zh && (open || prefs.english)}
			<span class="gloss" class:unseen={!open && Number.isFinite(typed)}>{phrases(click.beat).map(([,,en]) => en).join(' · ')}</span>
		{/if}
	{/if}
</div>

<style>
	.passage {position:relative;transition:color .3s}
	.past {color:#fffaf1b8}
	.who {display:block;font:600 .7em/1.5 var(--font-body);letter-spacing:.06em;color:#ffdc91}
	.past .who,.past .phrase {opacity:.8}
	.words {white-space:pre-wrap}
	.unseen {visibility:hidden}
	.phrase {font-family:var(--font-cjk);font-size:1.12em;line-height:2.15;color:#fff0c9;cursor:pointer;border-radius:4px;-webkit-tap-highlight-color:transparent}
	.phrase:hover,.phrase[aria-expanded=true] {color:#ffd87f}
	ruby {ruby-position:over;margin-inline:.045em}
	rt {font:600 .47em/1.1 var(--font-body);color:#ffde9e;text-align:center;padding:0 .09em}
	button {font:inherit;color:inherit;background:none;border:0;padding:0;min-height:0;-webkit-tap-highlight-color:transparent}
	.speaker {position:relative;display:inline-grid;place-items:center;width:1.25em;height:1.25em;margin-left:.3em;vertical-align:-.22em;opacity:.55;text-shadow:none}
	.speaker::before {content:'';position:absolute;inset:-10px}
	.speaker:hover,.speaking {opacity:1;color:#ffd87f}
	.speaker svg {width:100%;filter:drop-shadow(0 1px 2px #000)}
	.masked {display:inline-flex;align-items:center;gap:1em}
	.masked .speaker {width:2em;height:2em;opacity:.95;margin:0}
	.show {font-size:.8em;opacity:.75;text-decoration:underline;text-underline-offset:.3em;padding:.4em}
	.gloss {display:block;font-size:.8em;line-height:1.5;color:#f4e3c2d9;padding-left:.8em;border-left:2px solid #ffdc9199;margin:.15em 0 .3em}
</style>
