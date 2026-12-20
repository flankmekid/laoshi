<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { postJson } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import { audioPlayer } from '$lib/audio.svelte';
	import { sync } from '$lib/offline/sync.svelte';
	import { shortDate } from '$lib/format';
	import type { Keepsake } from '$lib/types';
	import Icon from './Icon.svelte';

	let { after, shelf = false }: {
		/** Open by itself, this many milliseconds after it loads. */
		after?: number;
		/** Also show everything earned so far. */
		shelf?: boolean;
	} = $props();

	const GOALS = [10, 50, 100, 250, 500, 1000];
	let sheet: HTMLDialogElement;
	let items = $state.raw<Keepsake[]>([]);
	let opened = $state<string[]>([]);
	let busy = $state(false);
	let error = $state('');
	let waiting = $derived(items.filter((item) => !item.seen && !opened.includes(item.id)));
	let current = $derived(waiting[0]);
	let kept = $derived(items.filter((item) => item.seen || opened.includes(item.id)));
	let next = $derived(GOALS.find((goal) => !items.some((item) => item.id === `known-${goal}`)));

	function show() {
		if (!current || sheet.open) return;
		error = '';
		sheet.showModal();
		ring();
	}

	function ring() {
		if (current) audioPlayer.cue(current.kind === 'letter' ? 'letter' : 'milestone');
	}

	async function open(target: string): Promise<boolean> {
		if (busy) return false;
		busy = true;
		error = '';
		try {
			const result = await postJson<{ opened: string[]; earned: number }>(`/api/keepsakes/${target}/open`);
			opened = [...opened, ...(target === 'all' ? waiting.map((item) => item.id) : [target])];
			if (result.earned) audioPlayer.cue('coins');
			if (!waiting.length) {
				sheet.close();
				void appState.load();
			} else if (!result.earned) ring();
			return true;
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'This did not save. Try again.';
			return false;
		} finally {
			busy = false;
		}
	}

	async function read(item: Keepsake) {
		if (!(await open(item.id))) return;
		sheet.close();
		await goto(`/study/letter/${item.number}`);
	}

	onMount(() => {
		let timer: ReturnType<typeof setTimeout>;
		let gone = false;
		sync.read<{ items: Keepsake[] }>('/api/keepsakes').then(
			({ data, saved }) => {
				if (gone) return;
				items = data.items;
				if (after !== undefined && !saved) timer = setTimeout(show, after);
			},
			() => {}
		);
		return () => {
			gone = true;
			clearTimeout(timer);
		};
	});
</script>

{#if waiting.length}
	<button class="btn btn-ghost waiting" type="button" aria-haspopup="dialog" onclick={show} disabled={!sync.online}>
		<Icon name="book" size={18} />
		{waiting.length} {waiting.length === 1 ? 'keepsake' : 'keepsakes'} to open
	</button>
{/if}

{#if shelf}
	{#if kept.length}
		<ul class="shelf">
			{#each kept as item (item.id)}
				<li>
					<strong>{item.title}</strong>
					<span class="cjk" lang="zh">{item.words.map((word) => word.hanzi).join('、')}</span>
					{#if item.kind === 'letter'}<a class="small" href={`/study/letter/${item.number}`}>Read it again</a>
					{:else}<span class="small muted">{shortDate(item.reached_at)}</span>{/if}
				</li>
			{/each}
		</ul>
	{/if}
	{#if next}<p class="small muted">The next one is at {next.toLocaleString('en')} known words.</p>{/if}
{/if}

<dialog bind:this={sheet} aria-labelledby="keepsake-title">
	{#if current}
		{#key current.id}
			<div class="keepsake">
				<span class="cover" class:letter={current.kind === 'letter'} aria-hidden="true">
					<Icon name={current.kind === 'letter' ? 'file' : 'book'} size={40} />
				</span>
				<h2 class="page-title" id="keepsake-title">{current.title}</h2>
				{#if current.kind === 'letter'}
					<p>You passed the HSK {current.number === 7 ? '7–9' : current.number} band test.
						{appState.me?.character.name ?? 'Yue'} wrote to you.</p>
				{:else if current.words.length}
					<p class="muted small">Some of the words behind it</p>
					<ul class="words">
						{#each current.words as word (word.id)}
							<li>
								<span class="cjk-display" lang="zh">{word.hanzi}</span>
								<span class="small">{word.pinyin}</span>
								<span class="small muted">{word.meaning}</span>
							</li>
						{/each}
					</ul>
				{/if}
				{#if current.kind === 'level'}
					<p class="small muted">You know at least 80% of this band’s words. This is Laoshi’s own count, not an official certificate.</p>
				{/if}
				<button class="btn btn-primary btn-block" type="button" disabled={busy}
					onclick={() => (current!.kind === 'letter' ? read(current!) : open(current!.id))}>
					{current.kind === 'letter' ? 'Read the letter'
						: current.coins ? `Keep it and collect ${current.coins} coins` : 'Keep it'}
				</button>
				{#if waiting.length > 1}
					<button class="btn btn-quiet btn-sm" type="button" disabled={busy} onclick={() => open('all')}>
						Skip, and keep all {waiting.length}
					</button>
				{/if}
				{#if error}<p class="error-box" role="alert">{error}</p>{/if}
			</div>
		{/key}
	{/if}
</dialog>

<style>
	.waiting {
		width: fit-content;
	}

	dialog {
		width: min(420px, calc(100% - 24px));
		max-height: 88dvh;
		margin: auto;
		padding: 28px 22px 20px;
		border: 1px solid var(--line);
		border-radius: var(--radius-lg);
		background: var(--card-bright);
		color: var(--ink);
		overscroll-behavior: contain;
	}

	dialog::backdrop {
		background: var(--overlay);
	}

	.keepsake {
		display: grid;
		justify-items: center;
		gap: 12px;
		text-align: center;
	}

	.cover {
		display: grid;
		place-items: center;
		width: 84px;
		height: 104px;
		border-radius: 4px 10px 10px 4px;
		border-inline-start: 8px solid color-mix(in srgb, var(--jade-fill) 70%, black);
		background: var(--jade-fill);
		color: var(--on-solid);
		box-shadow: var(--shadow);
	}

	.cover.letter {
		width: 112px;
		height: 80px;
		border: 0;
		border-radius: 6px;
		background: var(--sand-wash);
		color: var(--cinnabar);
	}

	ul {
		margin: 0;
		padding: 0;
		list-style: none;
	}

	.words {
		display: flex;
		flex-wrap: wrap;
		justify-content: center;
		gap: 10px 22px;
	}

	.words li {
		display: grid;
		max-width: 11ch;
	}

	.words .cjk-display {
		font-size: 1.8rem;
	}

	.words .muted {
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.shelf li {
		display: flex;
		flex-wrap: wrap;
		align-items: baseline;
		gap: 4px 14px;
		padding: 12px 0;
		border-top: 1px solid var(--line);
	}

	.shelf li > :last-child {
		margin-inline-start: auto;
	}

	@media (prefers-reduced-motion: no-preference) {
		.cover { animation: set-down 520ms cubic-bezier(0.2, 1.3, 0.4, 1) backwards; }
	}

	@keyframes set-down {
		from { transform: translateY(-34px) rotate(-9deg); opacity: 0; }
	}
</style>
