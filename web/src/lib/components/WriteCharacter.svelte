<script lang="ts">
	import { compact, DEFAULT_INK, type InkSettings } from '$lib/ink/brush';
	import { evaluate, type InkReport } from '$lib/ink/evaluate';
	import { loadCharacter, type Character, type InkStroke } from '$lib/ink/strokes';
	import type { Outcome } from '$lib/offline/events';
	import type { Word } from '$lib/types';
	import Icon from './Icon.svelte';
	import InkPad from './InkPad.svelte';
	import Ratings from './Ratings.svelte';
	import SpeakButton from './SpeakButton.svelte';
	import StrokeDemo from './StrokeDemo.svelte';

	let {
		character,
		word = null,
		trace = false,
		gradable = true,
		intervals = {},
		settings = DEFAULT_INK,
		onfinish
	}: {
		character: string;
		word?: Word | null;
		/** Write over the printed character instead of from memory. */
		trace?: boolean;
		gradable?: boolean;
		intervals?: Record<string, number>;
		settings?: InkSettings;
		onfinish: (outcome: Outcome, strokes: InkStroke[]) => void;
	} = $props();

	const SEEN = { clear: 'success', uncertain: 'uncertain', unclear: 'fail' } as const;
	const OWN = ['fail', 'partial', 'success', 'success'] as const;

	let model = $state.raw<Character | null>(null);
	let status = $state<'loading' | 'ready' | 'unsupported' | 'failed'>('loading');
	let strokes = $state.raw<InkStroke[]>([]);
	let checked = $state(false);
	let report = $state.raw<InkReport | null>(null);
	let peeked = $state(false);
	let startedAt = Date.now();

	let aided = $derived(trace || peeked);

	async function load() {
		status = 'loading';
		const wanted = character;
		try {
			const found = await loadCharacter(wanted);
			if (wanted !== character) return;
			model = found;
			status = found ? 'ready' : 'unsupported';
		} catch {
			if (wanted === character) status = 'failed';
		}
	}

	$effect(() => {
		character;
		peeked = false;
		startedAt = Date.now();
		retry();
		void load();
	});

	function check() {
		report = model && strokes.length ? evaluate(strokes, model.lines, aided) : null;
		checked = true;
	}

	function retry() {
		strokes = [];
		checked = false;
		report = null;
	}

	function finish(rating?: number) {
		// On paper, or without stroke data, the learner's own grade is the only evidence.
		const own = rating === undefined ? 'uncertain' : OWN[rating - 1];
		const outcome: Outcome = {
			result: rating === 1 ? 'fail' : report ? SEEN[report.legibility] : own,
			assistance: aided ? 'trace' : 'none',
			rating: aided ? undefined : rating,
			duration_ms: Math.min(3_600_000, Date.now() - startedAt)
		};
		onfinish(outcome, compact(strokes));
	}
</script>

<div class="write">
	{#if word}
		<div class="task">
			<strong>{word.pinyin}</strong>
			<span>{word.meanings.slice(0, 2).join('; ')}</span>
			{#if word.hanzi.length > 1}
				<span lang="zh" class="cjk place"
					>{[...word.hanzi].map((c) => (c === character ? '＿' : c)).join('')}</span
				>
			{/if}
			<SpeakButton text={word.hanzi} name="Hear the word" />
		</div>
	{/if}

	{#if status === 'loading'}
		<div class="skeleton square"></div>
	{:else if status === 'failed'}
		<div class="error-box" role="alert">
			The stroke data could not be loaded.
			<button class="btn btn-quiet btn-sm" type="button" onclick={load}>Try again</button>
		</div>
	{:else}
		<div class:both={checked}>
			<InkPad
				bind:strokes
				{settings}
				guide={aided ? model : null}
				disabled={checked}
				label="Write the character here"
			/>
			{#if checked}
				{#if model}
					<StrokeDemo character={model} autoplay={false} highlight={report?.missing ?? []} />
				{:else}
					<div class="printed cjk" lang="zh">{character}</div>
				{/if}
			{/if}
		</div>

		{#if !checked}
			{#if status === 'unsupported'}
				<p class="muted small">
					There is no stroke data for this character, so you compare it with print yourself.
				</p>
			{/if}
			<div class="tools">
				<button
					class="btn btn-ghost btn-icon"
					type="button"
					aria-label="Undo last stroke"
					disabled={!strokes.length}
					onclick={() => (strokes = strokes.slice(0, -1))}
				>
					<Icon name="undo" size={20} />
				</button>
				<button
					class="btn btn-ghost btn-icon"
					type="button"
					aria-label="Clear"
					disabled={!strokes.length}
					onclick={() => (strokes = [])}
				>
					<Icon name="trash" size={20} />
				</button>
				{#if model && !aided}
					<button class="btn btn-quiet btn-sm" type="button" onclick={() => (peeked = true)}>
						Show me
					</button>
				{/if}
				<button class="btn btn-primary grow" type="button" onclick={check}>
					{strokes.length ? 'Check' : 'I wrote it on paper'}
				</button>
			</div>
		{:else}
			<div class="verdict" role="status">
				{#if report}
					<strong>Shape match · {report.score}/100</strong>
					{#if report.missing.length}
						<span class="muted small">Check the highlighted {report.missing.length === 1 ? 'stroke' : 'strokes'} against your writing.</span>
					{:else if report.excessInk}
						<span class="muted small">Try each stroke in one pass without retracing it.</span>
					{:else if report.score < 90 && report.weakest !== null}
						<span class="muted small">Compare the length and position of stroke {report.weakest + 1} in the replay.</span>
					{/if}
				{:else}
					<strong>Compare your character with this one.</strong>
				{/if}
				{#if report?.order === 'different' && report.firstMoved !== null}
					<span class="muted small">
						Stroke order differs from stroke {report.firstMoved + 1} onward. It doesn't affect your score.
					</span>
				{/if}
			</div>
			{#if gradable && !aided}
				<Ratings {intervals} onrate={finish} />
			{:else}
				<button class="btn btn-primary btn-block" type="button" onclick={() => finish()}>Next</button>
			{/if}
			<button class="btn btn-quiet btn-sm" type="button" onclick={retry}>Write it again</button>
		{/if}
	{/if}
</div>

<style>
	.write {
		display: grid;
		gap: 14px;
		width: min(26.25rem, 100%);
		margin: 0 auto;
	}

	.task {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 4px 12px;
	}

	.task strong,
	.place {
		font-size: 1.35rem;
	}

	.square {
		aspect-ratio: 1;
	}

	.both {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: 12px;
		align-items: start;
	}

	.printed {
		display: grid;
		place-items: center;
		aspect-ratio: 1;
		border: 1px solid var(--line-strong);
		border-radius: var(--radius-sm);
		background: var(--card-bright);
		font-size: clamp(4.5rem, 22vw, 8rem);
		line-height: 1;
	}

	.tools {
		display: flex;
		gap: 8px;
	}

	.verdict {
		display: grid;
		gap: 4px;
	}
</style>
