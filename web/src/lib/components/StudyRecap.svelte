<script lang="ts">
	import { onMount } from 'svelte';
	import { Tween } from 'svelte/motion';
	import { cubicOut } from 'svelte/easing';
	import { api } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import { audioPlayer } from '$lib/audio.svelte';
	import { closingLine } from '$lib/recap';
	import type { Progress } from '$lib/types';
	import { poseUrl } from '$lib/yue/assets';
	import Icon from './Icon.svelte';
	import Keepsakes from './Keepsakes.svelte';
	import WeekStrip from './WeekStrip.svelte';

	let { label, saved, perfect = false }: {
		label: string;
		saved: Promise<boolean>;
		/** Every checked answer was right the first time. */
		perfect?: boolean;
	} = $props();
	let face = $state('');
	let progress = $state.raw<Progress | null>(null);
	let pending = $state(false);
	let days = $derived(progress?.streak.current ?? 0);
	let awards = $derived(progress?.receipt ?? []);
	let coins = $derived(awards.reduce((sum, item) => sum + item.coins, 0));
	let xp = $derived(awards.reduce((sum, item) => sum + item.xp, 0));
	const balance = new Tween(0, { duration: 720, easing: cubicOut });

	onMount(() => {
		const controller = new AbortController();
		const { signal } = controller;
		let timer: ReturnType<typeof setTimeout>;
		audioPlayer.cue(perfect ? 'perfect' : 'finish');
		const me = appState.me;
		if (me && me.character.avatar_parts.renderer !== 'rig') {
			poseUrl(me.settings.outfit, 'proud').then((url) => { if (!signal.aborted) face = url; }, () => {});
		}
		const start = performance.now();
		async function settle() {
			if (!(await saved)) {
				pending = true;
				return;
			}
			if (signal.aborted) return;
			const data = await api<Progress>('/api/progress', { signal });
			if (signal.aborted) return;
			progress = data;
			if (!coins) {
				if (data.studied_today) timer = setTimeout(() => audioPlayer.cue('stamp'), 420);
				return;
			}
			const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
			void balance.set(still ? data.coins : data.coins - coins, { duration: 0 });
			timer = setTimeout(() => {
				audioPlayer.cue('coins');
				if (!still) void balance.set(data.coins);
			}, Math.max(0, 500 - (performance.now() - start)));
		}
		void settle().catch(() => { pending = true; });
		return () => {
			controller.abort();
			clearTimeout(timer);
		};
	});
</script>

<div class="recap" class:perfect>
	<div class="seal" aria-hidden="true">
		<Icon name={perfect ? 'star' : 'check'} size={30} />
		{#each Array(10) as _, i}
			<i style:--angle={i * 36 + 'deg'}></i>
		{/each}
	</div>
	<div role="status">
		<strong>{label}</strong>
		{#if perfect}<div class="small">Perfect set, with no hints or skips</div>{/if}
		{#if progress?.studied_today}
			<div class="days">
				<Icon name="star" size={16} />
				{days === 1 ? 'First day of a streak' : days + '-day streak'}
				{#if days && days % 7 === 0}<span>· {days / 7} {days === 7 ? 'week' : 'weeks'}!</span>{/if}
			</div>
			{#if progress.week}<WeekStrip week={progress.week} stamping />{/if}
		{:else if pending}
			<div class="small muted">Check Progress after syncing for your rewards.</div>
		{/if}
		{#if progress && awards.length}
			<div class="payout rise-in">
				{#if coins}
					<span class="wallet"><Icon name="coin" size={20} /> +{coins} coins</span>
					<span aria-hidden="true">Balance {Math.round(balance.current)}</span>
					<span class="sr-only">Balance {progress.coins} coins</span>
				{/if}
				{#if xp}<span>+{xp} XP</span>{/if}
			</div>
			<div class="small muted">{awards.map(item => item.title).join(' · ')}</div>
		{/if}
	</div>
	<p class="closing">
		{#if face}<span class="face" style:background-image={`url("${face}")`} aria-hidden="true"></span>{/if}
		{closingLine(appState.me?.character, perfect)}
	</p>
</div>
{#if progress}<Keepsakes after={1600} />{/if}

<style>
	.recap {
		display: grid;
		grid-template-columns: auto minmax(0, 1fr);
		align-items: center;
		gap: 20px;
		padding: 18px 22px;
		background: linear-gradient(110deg, var(--jade-wash), var(--card) 80%);
		border: 1px solid var(--line);
		border-radius: var(--radius-lg);
		overflow-wrap: anywhere;
	}
	.seal {
		display: grid;
		place-items: center;
		position: relative;
		width: 44px;
		height: 44px;
		background: var(--jade-fill);
		color: white;
		border: 3px double var(--card);
		border-radius: 12px;
		transform: rotate(-8deg);
	}
	i {
		position: absolute;
		background: var(--amber);
		width: 4px;
		height: 7px;
		border-radius: 50%;
		opacity: 0;
	}
	i:nth-of-type(even) { background: var(--jade); }
	.days, .payout, .wallet {
		display: flex;
		align-items: center;
		gap: 6px;
		font-weight: 700;
	}
	.perfect .seal { background: var(--cinnabar-fill); }
	.closing {
		grid-column: 1 / -1;
		display: flex;
		align-items: center;
		gap: 12px;
		padding-top: 12px;
		border-top: 1px solid var(--line);
		font-family: var(--font-display);
		font-style: italic;
	}
	/* Her head in a 768 x 1024 pose. */
	.face {
		flex: none;
		width: 56px;
		height: 56px;
		border-radius: 50%;
		background: var(--card-bright) no-repeat -28px -6px / 113px auto;
	}
	.days { flex-wrap: wrap; color: var(--jade); margin-top: 3px; }
	.payout { flex-wrap: wrap; gap: 4px 14px; margin: 8px 0 3px; font-variant-numeric: tabular-nums; }
	.wallet { color: var(--chip-new-ink); background: var(--sand-wash); border-radius: 20px; padding: 3px 9px; }
	@media (prefers-reduced-motion: no-preference) {
		.seal { animation: stamp 380ms ease-out; }
		i { animation: scatter 560ms 110ms ease-out; }
		.wallet :global(svg) { animation: spin 640ms ease-out; }
	}
	@keyframes stamp {
		from { transform: scale(1.45) rotate(-19deg); opacity: 0; }
		45% { transform: scale(.88) rotate(-6deg); }
	}
	@keyframes scatter {
		0% { transform: rotate(var(--angle)) translateY(-20px); opacity: 0; }
		25% { opacity: 1; }
		100% { transform: rotate(var(--angle)) translateY(-42px) scale(.3); opacity: 0; }
	}
	@keyframes spin { from { transform: rotateY(-360deg); } }
</style>
