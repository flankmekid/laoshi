<script lang="ts">
	import { onMount } from 'svelte';
	import { sync } from '$lib/offline/sync.svelte';
	import type { LessonCard } from '$lib/types';
	import type { Lesson, ChooseStep } from '$lib/lesson';
	import SpeakButton from '$lib/components/SpeakButton.svelte';
	import Choose from './[id]/Choose.svelte';

	let { lessons }: { lessons: LessonCard[] } = $props();
	const today = new Date();
	const midnight = new Date(today.getFullYear(), today.getMonth(), today.getDate()).getTime();
	const key = 'daily-lesson-recall';
	const completed = (card: LessonCard) => Date.parse(card.progress?.completed_at ?? '');
	let candidate = $derived(lessons.filter((item) => item.progress?.status === 'complete' &&
		completed(item) < midnight).sort((a, b) => completed(b) - completed(a))[0]);
	let prompt = $state<ChooseStep | null>(null);
	let open = $state(false);
	let ready = $state(false);
	let answered = $state(false);
	let busy = $state(false);
	let error = $state('');

	onMount(() => {
		void sync.recall<number>(key).then((last) => (ready = last !== midnight)).catch(() => {});
	});

	async function review() {
		busy = true;
		error = '';
		try {
			const { data } = await sync.read<Lesson>(`/api/lessons/${candidate.id}`);
			const choices = data.steps.filter((step): step is ChooseStep => step.kind === 'choose' || step.kind === 'listen');
			const silent = choices.filter((step) => !step.say);
			const pool = silent.length ? silent : choices;
			if (!pool.length) {
				error = 'There’s no short exercise for this lesson yet.';
				return;
			}
			const pick = pool[today.getDate() % pool.length];
			const options = [...pick.options];
			for (let i = options.length - 1; i > 0; i--) {
				const j = Math.floor(Math.random() * (i + 1));
				[options[i], options[j]] = [options[j], options[i]];
			}
			prompt = { ...pick, options };
			open = true;
		} catch {
			error = 'Connect to download this lesson first.';
		} finally {
			busy = false;
		}
	}

	async function answer(right: boolean) {
		if (!prompt || answered) return;
		answered = true;
		try {
			await sync.record({ attempt: { source: 'practice', skill: prompt.skill,
				hanzi: prompt.word, result: right ? 'success' : 'fail' } });
			await sync.remember(key, midnight);
		} catch {
			error = 'Couldn’t save this answer.';
		}
	}
</script>

{#if ready && candidate}
	<div class="recall">
		{#if open && prompt}
			<strong>Remember {candidate.title}?</strong>
			{#if prompt.say}<SpeakButton text={prompt.say} name="Hear it" />{/if}
			<Choose prompt={prompt.prompt} options={prompt.options} answer={prompt.answer}
				why={prompt.why} onanswer={answer} />
			<button class="btn btn-quiet btn-sm" onclick={() => answered ? ready = false : open = false}>
				{answered ? 'Done' : 'Later'}
			</button>
		{:else}
			<button class="btn btn-ghost btn-sm" disabled={busy} onclick={review}>
				{busy ? 'Opening…' : `Quick recall · ${candidate.title}`}
			</button>
		{/if}
		{#if error}<p role="status" class="small">{error}</p>{/if}
	</div>
{/if}

<style>
	.recall { display: grid; gap: 12px; margin: 12px 0; }
</style>
