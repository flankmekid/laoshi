<script lang="ts">
	import type { StudyDay } from '$lib/types';

	let { week, stamping = false }: {
		week: StudyDay[];
		/** Press today's stamp, as a study session just earned it. */
		stamping?: boolean;
	} = $props();

	function day(date: string) {
		const [year, month, number] = date.split('-').map(Number);
		return new Date(year, month - 1, number);
	}
	const name = (date: string, weekday: 'narrow' | 'long') => day(date).toLocaleDateString('en', { weekday });
	let now = $derived(week.findIndex((item) => item.today));
</script>

<ol aria-label="This week">
	{#each week as item, index (item.date)}
		<li class:today={item.today} class:ahead={index > now}>
			<span aria-hidden="true">{name(item.date, 'narrow')}</span>
			<span class="day" class:studied={item.studied} class:pressed={stamping && item.today && item.studied}
				aria-hidden="true">{day(item.date).getDate()}</span>
			<span class="sr-only">
				{name(item.date, 'long')}{item.today ? ', today' : ''}: {item.studied
					? 'studied' : index > now ? 'still to come' : item.today ? 'not yet' : 'no study'}
			</span>
		</li>
	{/each}
</ol>

<style>
	ol {
		display: grid;
		grid-template-columns: repeat(7, minmax(0, 1fr));
		gap: 4px;
		width: min(100%, 300px);
		margin: 8px 0 0;
		padding: 0;
		list-style: none;
	}

	li {
		position: relative;
		display: grid;
		justify-items: center;
		gap: 3px;
		font-size: var(--text-xs);
		color: var(--muted);
	}

	.day {
		display: grid;
		place-items: center;
		width: min(30px, 88%);
		aspect-ratio: 1;
		border: 1px solid var(--line-strong);
		border-radius: 8px;
		color: var(--ink);
		font-variant-numeric: tabular-nums;
	}

	.ahead .day {
		border-style: dashed;
		color: var(--muted);
	}

	.today .day {
		outline: 2px solid var(--ink);
		outline-offset: 2px;
	}

	.studied {
		border-color: transparent;
		background: var(--cinnabar-fill);
		color: var(--on-solid);
		font-weight: 700;
		transform: rotate(-4deg);
	}

	@media (prefers-reduced-motion: no-preference) {
		.pressed {
			animation: press 320ms 420ms ease-out backwards;
		}
	}

	@keyframes press {
		from { transform: scale(1.7) rotate(-14deg); opacity: 0; }
		60% { transform: scale(0.9) rotate(-3deg); opacity: 1; }
	}
</style>
