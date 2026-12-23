<script lang="ts">
	import { mandarin, phrases, plain, type Click } from '$lib/story';
	let { clicks, player, speak, close }: {
		clicks:Click[]; player:string; speak:(click:Click)=>void; close:()=>void;
	} = $props();
	let list = $state<HTMLDivElement>();
	$effect(() => {
		if (!list) return;
		list.scrollTop = list.scrollHeight;
		list.focus();
	});
</script>

<section class="backlog" aria-label="Backlog">
	<header><h2>Backlog</h2><button onclick={close}>Close</button></header>
	<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
	<div class="list" bind:this={list} tabindex="0" role="log" aria-live="off">
		{#each clicks as click,i}
			{@const {beat,block,answer}=click}
			{#if i && clicks[i-1].block.scene!==block.scene}<hr/>{/if}
			<div class="entry" class:narration={!beat.who}>
				<span class="who">{beat.who && (beat.who!==clicks[i-1]?.beat.who) ? (beat.who==='Me' ? player : beat.who) : ''}</span>
				<div>
					<p>
						{#each beat.text as part}{#if typeof part==='string'}{part}{:else}<span lang="zh-CN">{part[0]}</span>{/if}{/each}
						{#if mandarin(beat)}<button class="hear" aria-label={'Hear '+plain(beat)} onclick={() => speak(click)}>▸ Hear</button>{/if}
					</p>
					{#each phrases(beat) as [,py,en]}<small>{py}<br/>{en}</small>{/each}
				</div>
			</div>
			{#if answer && answer!=='Continue'}<p class="answer">› {answer}</p>{/if}
		{/each}
	</div>
</section>

<style>
	.backlog {position:absolute;inset:0;z-index:6;background:#0b1016f0;display:grid;grid-template-rows:auto 1fr;cursor:auto;user-select:text;-webkit-user-select:text}
	header {display:flex;justify-content:space-between;align-items:center;gap:12px;width:min(860px,100%);margin:auto;padding:calc(var(--safe-top) + 14px) 20px 10px}
	h2 {font:500 1.3rem var(--font-display);margin:0}
	button {font:600 .9rem var(--font-body);color:inherit;background:none;border:1px solid #fff4;border-radius:20px;padding:8px 16px;min-height:42px}
	.list {overflow-y:auto;overscroll-behavior:contain;outline:0;padding:10px max(20px,calc(50vw - 410px)) calc(40px + var(--safe-bottom))}
	.entry {display:grid;grid-template-columns:7.5em 1fr;gap:16px;margin:0 0 12px;line-height:1.65}
	.who {color:#ffdc91;font-weight:600;font-size:.86rem;padding-top:.2em}
	.narration {color:#fffaf1b3}
	p {margin:0}
	small {display:block;font-size:.84rem;color:#f4e3c2b0;margin-top:2px}
	.hear {border:0;min-height:0;padding:4px 8px;color:#ffdc91;font-size:.8rem}
	.answer {margin:0 0 16px calc(7.5em + 16px);color:#ffdc91}
	hr {border:0;border-top:1px solid #fff2;margin:22px 0}
	@media(max-width:600px){.entry{grid-template-columns:1fr;gap:0}.answer{margin-left:0}.who:empty{display:none}}
</style>
