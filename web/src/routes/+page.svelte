<script lang="ts">
	import { enter } from '$lib/enter';
	import { onMount } from 'svelte';
	import { goto, replaceState } from '$app/navigation';
	import { page } from '$app/state';
	import { postJson } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import { audioPlayer } from '$lib/audio.svelte';
	import { avatarState } from '$lib/avatar.svelte';
	import { GROUPS, tryOn, type Group } from '$lib/cosmetics';
	import { nextAction } from '$lib/next';
	import { sync } from '$lib/offline/sync.svelte';
	import type { IdleLine, LessonCard, Progress, ReviewQueue, Suggestion, Token } from '$lib/types';
	import Icon from '$lib/components/Icon.svelte';
	import Scene from '$lib/components/Scene.svelte';
	import WarmupOffer from '$lib/components/WarmupOffer.svelte';
	import StoryInvitation from '$lib/components/StoryInvitation.svelte';
	import SpeechBubble from '$lib/components/SpeechBubble.svelte';
	import Quests from './Quests.svelte';
	import RoomShop from './RoomShop.svelte';

	interface Thread {
		id: string;
		text: string;
		translation: string | null;
		tokens: Token[];
		expression: string | null;
	}

	const LINE_MS = 30_000;

	let reading = $state(false);
	let thread = $state<Thread | null>(null);
	let line = $state<IdleLine | null>(null);
	let queue = $state<ReviewQueue | null>(null);
	let lessons = $state<LessonCard[]>([]);
	let waiting = $state(0);
	let planned = $state(false);
	let rewards = $state.raw<Progress | null>(null);
	let audioError = $state<string | null>(null);
	/** Other pages link to a part of the shop with ?shop=. */
	let shopAt = $state(GROUPS.find((group) => group === page.url.searchParams.get('shop')) ?? null);
	let trying = $state<string | null>(null);
	let tried = $derived(trying ? tryOn(trying) : {});

	let me = $derived(appState.me);
	let spoken = $derived(thread ?? line);
	let action = $derived(nextAction(queue, lessons, waiting, Math.max(1, me?.estimate.level ?? 1)));

	// Refresh after queued offline work has landed. Never delay the main action.
	$effect(() => {
		if (!sync.online || sync.pending) return;
		let stale = false;
		void quietly<Progress>('/api/progress').then((data) => {
			if (!stale) rewards = data;
		});
		return () => { stale = true; };
	});

	async function refresh() {
		rewards = await quietly<Progress>('/api/progress');
	}

	function openShop(group: Group) {
		trying = null;
		shopAt = group;
	}

	function closeShop() {
		trying = null;
		shopAt = null;
		if (page.url.search) replaceState('/', page.state);
	}

	/** A missing idle line or plan never blocks Home, so failures only leave a gap. */
	async function quietly<T>(path: string): Promise<T | null> {
		try {
			return (await sync.read<T>(path)).data;
		} catch {
			return null;
		}
	}

	async function nextLine() {
		const data = await quietly<{ line: IdleLine }>('/api/idle-lines/next');
		if (!data || thread || audioPlayer.playing) return;
		line = data.line;
		avatarState.set(line.expression, 6000);
	}

	async function plan() {
		const [cards, path, words] = await Promise.all([
			quietly<ReviewQueue>('/api/review/queue'),
			quietly<{ lessons: LessonCard[] }>('/api/lessons'),
			quietly<{ items: Suggestion[] }>('/api/suggestions')
		]);
		queue = cards;
		lessons = path?.lessons ?? [];
		waiting = words?.items.filter((item) => item.status === 'suggested').length ?? 0;
		planned = true;
	}

	async function dismiss() {
		if (!thread) return;
		const { id } = thread;
		thread = null;
		void nextLine();
		await postJson(`/api/sessions/${id}/dismiss`).catch(() => {});
	}

	async function listen() {
		if (!spoken) return;
		if (audioPlayer.playing) return audioPlayer.stop();
		audioError = null;
		await audioPlayer.unlock();
		if (!(await audioPlayer.say(spoken.text))) audioError = audioPlayer.error;
	}

	onMount(() => {
		let present = true;
		if (!page.url.search && !shopAt) {
			void quietly<{home?:string}>('/api/world').then(world => {
				if (present && page.url.pathname === '/' && !shopAt && !page.url.search && world?.home === 'apartment') {
					void goto('/apartment', {replaceState:true});
				}
			});
		}
		void plan();
		const still = matchMedia('(prefers-reduced-motion: reduce)');
		let finish: ReturnType<typeof setTimeout>;
		const idle = setInterval(() => {
			if (document.hidden || still.matches || thread || audioPlayer.playing) return;
			reading = true;
			finish = setTimeout(() => (reading = false), 6000);
		}, 43000);
		void quietly<{ thread: Thread | null }>('/api/teacher-thread').then((data) => {
			thread = data?.thread ?? null;
			if (thread) avatarState.set(thread.expression, 6000);
			else void nextLine();
		});
		const timer = setInterval(() => {
			if (!document.hidden) void nextLine();
		}, LINE_MS);
		return () => {
			present = false;
			clearInterval(timer);
			clearInterval(idle);
			clearTimeout(finish);
			avatarState.set('neutral');
			audioPlayer.stop();
		};
	});
</script>

<svelte:head>
	<title>laoshi · 老师</title>
</svelte:head>

{#snippet shop()}
	{#if shopAt}<RoomShop bind:group={shopAt} bind:trying onclose={closeShop} onspend={refresh} />{/if}
{/snippet}

<Scene
	activity={reading && !thread ? 'reading' : 'resting'}
	outfit={tried.outfit}
	desk={tried.desk}
	wall={tried.wall}
	glow={trying === 'room-fireflies'}
	onpick={openShop}
	panel={shopAt ? shop : undefined}
>
	{#snippet talk()}
		{#if spoken}
			<SpeechBubble
				compact={!thread && !audioError}
				tokens={spoken.tokens}
				translation={spoken.translation}
				sessionId={thread?.id}
			>
				{#if thread}
					<a class="btn btn-primary btn-sm" href={`/chat/session/${thread.id}`}>Reply</a>
					<button class="btn btn-quiet btn-sm" type="button" onclick={dismiss}>Not now</button>
				{/if}
				<button
					class="btn btn-quiet btn-icon"
					type="button"
					onclick={listen}
					aria-label={audioPlayer.playing ? 'Stop' : 'Listen'}
				>
					<Icon name={audioPlayer.playing ? 'pause' : 'volume'} size={18} />
				</button>
				{#if audioError}<span class="tiny" role="alert">{audioError}</span>{/if}
			</SpeechBubble>
		{/if}
	{/snippet}
	{#snippet below()}
		{#if rewards}
			<Quests progress={rewards} onshop={() => openShop('Outfits')} onrefresh={refresh} />
		{/if}
		<div class="offers">
			<StoryInvitation />
			<WarmupOffer />
		</div>
		<div class="today" use:enter>
			<a class="next" class:pending={!planned} href={action.href}>
				<span>
					<strong>{planned ? action.title : 'Looking at today'}</strong>
					<small>{planned ? action.detail : ' '}</small>
				</span>
				<Icon name="chevron-right" size={22} />
			</a>
			<a class="more" href="/voice"><Icon name="mic" size={20} /> Speak</a>
			{#if me}<a class="more level" href="/study">{me.estimate.label}</a>{/if}
		</div>
	{/snippet}
</Scene>

<style>
	.today {
		display: flex;
		gap: 8px;
	}

	a:not(.btn) {
		display: flex;
		align-items: center;
		gap: 8px;
		min-height: 60px;
		padding: 8px 14px;
		border: 1px solid var(--line);
		border-radius: var(--radius-sm);
		background: var(--card-bright);
		box-shadow: var(--shadow);
		font-size: var(--text-sm);
		font-weight: 700;
		text-decoration: none;
		white-space: nowrap;
	}

	a.next {
		flex: 1;
		justify-content: space-between;
		min-width: 0;
		background: color-mix(in srgb, var(--card-bright) 94%, var(--cinnabar));
		border-inline-start: 4px solid var(--cinnabar);
		color: var(--ink);
		transition: background 160ms ease;
	}

	.next small {
		color: var(--ink-soft);
	}

	.next :global(svg) {
		color: var(--cinnabar);
		flex: none;
	}

	a.next:hover {
		background: var(--cinnabar-wash);
	}

	.pending {
		pointer-events: none;
	}

	.next span {
		display: grid;
		min-width: 0;
	}

	.next strong {
		font-size: var(--text-base);
	}

	.next strong,
	.next small {
		overflow: hidden;
		text-overflow: ellipsis;
	}

	.next small {
		min-height: 1.5em;
		font-weight: 500;
	}

	/* This page cannot scroll, so on a short screen the open quests take the place of the offers. */
	@media (max-height: 760px) {
		:global(details[open]) + .offers {
			display: none;
		}
	}

	/* Progress links to the same page, and the next step needs the room. */
	@media (max-width: 480px), (orientation: landscape) and (max-width: 999px) {
		a.level {
			display: none;
		}
	}

	@media (orientation: landscape) and (max-height: 500px) {
		.offers {
			display: none;
		}
		a:not(.btn) {
			min-height: 44px;
			padding: 4px 8px;
		}
		.next small { display: none; }
	}
</style>
