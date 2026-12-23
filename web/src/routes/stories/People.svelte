<script lang="ts">
	import type { Person } from '$lib/chapters';
	let { list }: { list:(Person|undefined)[] } = $props();
</script>

<h2>People</h2>
<ul>
	{#each list as person}
		<li class:unknown={!person}>
			<div class="portrait">{#if person}<img loading="lazy" src={person.portrait} alt=""/>{:else}<span aria-hidden="true">?</span>{/if}</div>
			{#if person}
				<h3>{person.name}</h3><p class="role">{person.role}</p><p>{person.line}</p>
			{:else}<h3>Not met yet</h3>{/if}
		</li>
	{/each}
</ul>

<style>
	h2 {font:500 var(--text-xl) var(--font-display)}
	ul {list-style:none;margin:0;padding:0;display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(min(100%,210px),1fr))}
	li {background:#0f1413b8;border:1px solid #ffffff24;border-radius:18px;overflow:hidden;padding-bottom:16px}
	.portrait {aspect-ratio:1;overflow:hidden;display:grid;place-items:center;background:linear-gradient(#c9b48c33,#0000)}
	img {width:100%;height:210%;object-fit:cover;object-position:top;align-self:start}
	span {font:500 3rem var(--font-display);color:var(--muted)}
	h3 {font:500 1.2rem var(--font-display);margin:12px 16px 0}
	p {margin:6px 16px 0;font-size:var(--text-sm);line-height:1.5}
	.role {margin-top:0;color:#ffdc91;font-size:var(--text-xs)}
	.unknown {opacity:.6}
	@media(max-width:560px) {
		li {display:grid;grid-template-columns:110px 1fr;grid-template-rows:auto auto 1fr;padding:0}
		.portrait {grid-row:1/4;height:132px;aspect-ratio:auto}
		p:last-child {margin-bottom:12px}
	}
</style>
