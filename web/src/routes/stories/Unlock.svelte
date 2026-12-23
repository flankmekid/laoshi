<script lang="ts">
	import type { Exchange, World } from '$lib/world.svelte';
	let { world, card }: { world:Exchange; card:World['cards'][number] } = $props();
	let save = $derived(world.data!);
	let checking = $state(false);
	let quiz = $derived(checking && save.quiz?.key===card.id ? save.quiz : undefined);
	async function check() {
		checking = save.quiz?.key===card.id || await world.act('quiz',card.id);
	}
</script>

{#if quiz}
	<p>Check {quiz.index+1} of 5 · Choose the meaning</p>
	<strong lang="zh">{quiz.text}</strong>
	<div class="answers">
		{#each quiz.options as answer,number}
			<button class="btn btn-ghost" disabled={world.busy} onclick={() => world.act('answer',card.id,{number})}>{answer}</button>
		{/each}
	</div>
{:else}
	<p>{card.learned ? 'Lesson completed' : 'Complete the lesson'} · {Math.min(3,card.hits)} of 3 words. Practise any of these: <span lang="zh">{card.missing.join(' · ')}</span></p>
	{#if save.score?.key===card.id}<p role="status">Last check: {save.score.hits} of 5. {save.score.core ? 'You need three.' : 'Review the key sentence.'}</p>{/if}
	<div class="answers">
		<a class="btn btn-primary" href={'/learn/'+card.lesson}>{card.id==='p01' ? 'Lesson: Meeting someone' : 'Lesson: Finding your way'}</a>
		<button class="btn btn-ghost" disabled={world.busy} onclick={check}>{save.quiz?.key===card.id ? 'Resume check' : 'I know this already'}</button>
	</div>
	<small>Three right answers out of five, including the key sentence, open the chapter without the lesson.</small>
{/if}

<style>
	p {margin:0;max-width:46ch}
	strong {font:600 1.7rem var(--font-cjk-display)}
	small {max-width:46ch;color:var(--muted);font-size:var(--text-xs)}
	.answers {display:flex;flex-wrap:wrap;gap:10px}
</style>
