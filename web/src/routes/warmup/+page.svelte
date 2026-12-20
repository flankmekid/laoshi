<script lang="ts">
	import { onMount } from 'svelte';
	import { audioPlayer } from '$lib/audio.svelte';
	import { avatarState } from '$lib/avatar.svelte';
	import { confirmed, type Outcome } from '$lib/offline/events';
	import { sync } from '$lib/offline/sync.svelte';
	import { isPerfect, type Checked } from '$lib/recap';
	import { WARMUP_DAY } from '$lib/study';
	import type { Exercise } from '$lib/types';
	import ExerciseCard from '$lib/components/ExerciseCard.svelte';
	import Icon from '$lib/components/Icon.svelte';
	import StudyRecap from '$lib/components/StudyRecap.svelte';

	let exercises = $state.raw<Exercise[] | null>(null);
	let index = $state(0);
	let error = $state('');
	const answers: Checked[] = [];
	const saves: Promise<boolean>[] = [];
	let recap = $state.raw<{ label: string; perfect: boolean; saved: Promise<boolean> } | null>(null);
	let current = $derived(exercises?.[index]);

	async function load() {
		error = '';
		try {
			exercises = (await sync.read<{ exercises: Exercise[] }>('/api/warmup')).data.exercises;
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'The warm-up could not be loaded.';
		}
	}

	function answered(outcome: Outcome, checked: boolean) {
		answers.push({ outcome, checked });
		// The rating stays out, so this is evidence and never a schedule.
		saves.push(sync.record({
			attempt: { ...outcome, rating: undefined, skill: current!.skill, source: 'practice', word_id: current!.word_id }
		}).then(confirmed));
		audioPlayer.stop();
		index += 1;
		if (index < exercises!.length) return;
		void sync.remember(WARMUP_DAY, new Date().toDateString());
		const right = answers.filter((answer) => answer.outcome.result === 'success').length;
		recap = {
			label: `You remembered ${right} of ${answers.length} from yesterday`,
			perfect: isPerfect(answers),
			saved: Promise.all(saves).then((results) => results.every(Boolean))
		};
		avatarState.set('proud', 6000);
	}

	onMount(() => {
		void load();
		return () => audioPlayer.stop();
	});
</script>

<svelte:head><title>Warm-up · laoshi</title></svelte:head>

<main class="practice-session">
	<header>
		<a class="btn btn-quiet btn-icon" href="/" aria-label="Leave the warm-up"><Icon name="x" size={22} /></a>
		{#if current}
			<progress max={exercises!.length} value={index} aria-label="Progress"></progress>
			<span class="small muted">{index + 1} / {exercises!.length}</span>
		{/if}
	</header>

	{#if error}
		<div class="empty-state">
			<strong>The warm-up could not be loaded</strong>
			<p>{error}</p>
			<button class="btn btn-primary" type="button" onclick={load}>Try again</button>
		</div>
	{:else if !exercises}
		<div class="wait" aria-busy="true"><span class="spinner"></span></div>
	{:else if recap}
		<h1 class="page-title">Yesterday’s words</h1>
		<StudyRecap {...recap} />
		<div class="row wrap">
			<a class="btn btn-primary" href="/study">See Study</a>
			<a class="btn btn-ghost" href="/">Home</a>
		</div>
	{:else if current}
		{#key index}
			<section class="card study-card"><ExerciseCard exercise={current} rated={false} onfinish={answered} /></section>
		{/key}
	{:else}
		<div class="empty-state">
			<strong>Nothing to warm up</strong>
			<p>Words you practise today can come back here tomorrow.</p>
			<a class="btn btn-primary" href="/revise">Review</a>
		</div>
	{/if}
</main>

<style>
	main {
		flex: 1;
		display: grid;
		align-content: start;
		gap: 16px;
		width: min(42.5rem, 100%);
		margin: 0 auto;
		padding: calc(10px + var(--safe-top)) var(--gutter) calc(24px + var(--safe-bottom));
	}

	header { display: flex; align-items: center; gap: 12px; }
	progress { flex: 1; }
	.card { padding: 22px; }
	.wait { display: grid; place-items: center; min-height: 40dvh; }
</style>
