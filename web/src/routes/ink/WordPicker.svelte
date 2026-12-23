<script lang="ts">
	import { onMount } from 'svelte';
	import { hanziIn } from '$lib/ink/strokes';
	import { sync } from '$lib/offline/sync.svelte';
	import { QUEUE } from '$lib/review';
	import type { ReviewQueue } from '$lib/types';

	interface InkWords {
		struggling: string[];
		words: string[];
		total: number;
	}

	let { onpick }: { onpick: (word: string) => void } = $props();

	let struggling = $state.raw<string[]>([]);
	let words = $state.raw<string[]>([]);
	let total = $state(0);
	/** For a learner with no words of their own yet. */
	let starters = $state.raw<string[]>([]);
	let status = $state<'loading' | 'ready' | 'failed'>('loading');
	let loadingMore = $state(false);

	const fetchWords = (offset: number) =>
		sync.read<InkWords>(`/api/ink/words?offset=${offset}`).then(({ data }) => data);

	async function firstWords(): Promise<string[]> {
		try {
			const { data } = await sync.read<ReviewQueue>(QUEUE);
			const queued = [...data.due, ...data.new].map((item) => item.word.hanzi);
			const writable = [...new Set(queued)].filter((word) => hanziIn(word).length).slice(0, 8);
			if (writable.length) return writable;
		} catch {
			// The fixed words below work without a queue.
		}
		return ['月亮', '你好', '喝茶'];
	}

	async function load() {
		status = 'loading';
		try {
			const first = await fetchWords(0);
			struggling = first.struggling;
			words = first.words;
			total = first.total;
			if (!words.length) starters = await firstWords();
			status = 'ready';
		} catch {
			status = 'failed';
		}
	}

	async function more() {
		loadingMore = true;
		try {
			const next = await fetchWords(words.length);
			words = [...new Set([...words, ...next.words])];
			total = next.total;
		} catch {
			status = 'failed';
		} finally {
			loadingMore = false;
		}
	}

	onMount(load);
</script>

{#snippet picks(options: string[])}
	<div class="picks">
		{#each options as option (option)}
			<button class="btn btn-ghost" type="button" lang="zh" onclick={() => onpick(option)}>
				{option}
			</button>
		{/each}
	</div>
{/snippet}

<div class="picker">
	{#if starters.length}
		<p>Type a word above, or start with one of these.</p>
		{@render picks(starters)}
	{:else}
		<p>Type a word above, or write one of yours.</p>
	{/if}

	{#if struggling.length}
		<section>
			<h2 class="section-title">Worth another go</h2>
			<p class="muted small">You forgot these or found them hard lately.</p>
			{@render picks(struggling)}
		</section>
	{/if}

	{#if words.length}
		<section>
			<h2 class="section-title">All your words</h2>
			<p class="muted small">{total} {total === 1 ? 'word' : 'words'} you have met, latest first.</p>
			{@render picks(words)}
			{#if words.length < total}
				<button class="btn btn-quiet btn-sm" type="button" disabled={loadingMore} onclick={more}>
					Show more
				</button>
			{/if}
		</section>
	{/if}

	{#if status === 'loading'}
		<div class="skeleton" style="height: 48px"></div>
	{:else if status === 'failed'}
		<div class="error-box" role="alert">
			Your words could not be loaded.
			<button class="btn btn-quiet btn-sm" type="button" onclick={load}>Try again</button>
		</div>
	{/if}
</div>

<style>
	.picker {
		display: grid;
		gap: 24px;
	}

	section {
		display: grid;
		justify-items: start;
		gap: 12px;
	}

	.picks {
		display: flex;
		flex-wrap: wrap;
		gap: 12px;
	}

	.picks .btn {
		font-family: var(--font-cjk);
		font-size: 1.4rem;
	}
</style>
