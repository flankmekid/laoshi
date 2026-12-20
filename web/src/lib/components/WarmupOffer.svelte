<script lang="ts">
	import { sync } from '$lib/offline/sync.svelte';
	import { WARMUP_DAY } from '$lib/study';
	import type { Exercise } from '$lib/types';
	import Icon from './Icon.svelte';

	let count = $state(0);

	function dismiss() {
		count = 0;
		void sync.remember(WARMUP_DAY, new Date().toDateString());
	}

	$effect(() => {
		if (!sync.online || sync.pending) return;
		let stale = false;
		void (async () => {
			if ((await sync.recall<string>(WARMUP_DAY)) === new Date().toDateString()) return;
			const { data, saved } = await sync.read<{ exercises: Exercise[] }>('/api/warmup');
			// A saved copy may be from another day.
			if (!stale) count = saved ? 0 : data.exercises.length;
		})().catch(() => {});
		return () => { stale = true; };
	});
</script>

{#if count}
	<div class="warmup">
		<a href="/warmup">
			<Icon name="lightbulb" size={20} />
			<span>
				<strong>Remember {count === 1 ? 'a word' : `${count} words`} from yesterday?</strong>
				<small>Optional. Your flashcard schedule stays the same.</small>
			</span>
		</a>
		<button class="btn btn-quiet btn-icon" type="button" aria-label="Not today" onclick={dismiss}>
			<Icon name="x" size={18} />
		</button>
	</div>
{/if}

<style>
	.warmup {
		display: flex;
		align-items: center;
		margin-bottom: 8px;
		border: 1px solid var(--line);
		border-radius: var(--radius-sm);
		background: var(--card-bright);
	}

	a {
		flex: 1;
		display: flex;
		align-items: center;
		gap: 12px;
		min-height: 52px;
		padding: 8px 0 8px 14px;
		color: var(--ink);
		font-size: var(--text-sm);
		text-decoration: none;
	}

	.warmup:hover { border-color: var(--jade); }
	a :global(svg) { flex: none; color: var(--jade-deep); }
	span { display: grid; min-width: 0; }
	small { color: var(--ink-soft); }
</style>
