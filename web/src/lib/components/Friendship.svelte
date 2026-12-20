<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { api, postJson } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import Icon from './Icon.svelte';

	interface Bond {
		level: number;
		label: string;
		points: number;
		start: number;
		next: number | null;
		stories: { id: number; title: string; available: boolean }[];
	}

	let { compact = false }: { compact?: boolean } = $props();
	let bond = $state<Bond | null>(null);
	let error = $state('');
	let busy = $state<number | null>(null);
	let name = $derived(appState.me?.character.name ?? 'Yue');

	async function load() {
		error = '';
		try {
			bond = await api<Bond>('/api/friendship');
		} catch {
			error = 'Friendship progress is unavailable right now.';
		}
	}
	onMount(() => void load());

	async function openStory(id: number) {
		if (busy !== null) return;
		busy = id;
		error = '';
		try {
			const { session } = await postJson<{ session: { id: string } }>(`/api/friendship/stories/${id}`);
			await goto(`/chat/session/${session.id}`);
		} catch {
			error = 'This story couldn’t open. Check your connection and try again.';
		} finally {
			busy = null;
		}
	}
</script>

{#snippet meter(value: Bond)}
	<div class="line">
		<strong>{compact ? 'Friendship' : value.label} · Lv. {value.level}</strong>
		<span class="small">{value.next ? `${value.points} / ${value.next}` : value.label}</span>
	</div>
	<progress aria-label="Friendship with {name}" value={value.next ? value.points - value.start : 1}
		max={value.next ? value.next - value.start : 1}></progress>
{/snippet}

{#if bond && compact}
	<a class="bond" href="/friendship" aria-label="Friendship with {name}, level {bond.level}. View stories">
		{@render meter(bond)}
	</a>
{:else if !compact}
	{#if bond}
		{@render meter(bond)}
		<p class="small muted">Each exchange with {name} earns one point, up to five a day.
			Take as much time away as you like. Your points stay.</p>
		{#if bond.stories.length}
			<h2>Stories from {name}</h2>
			<p class="muted small">Open a story to start a conversation. You can revisit it anytime.</p>
			{#each bond.stories as story (story.id)}
				<button class="story" type="button" disabled={!story.available || busy !== null}
					onclick={() => openStory(story.id)}>
					<strong>{story.title}</strong>
					{#if !story.available}<span class="small">Level {story.id + 2}</span>
					{:else if busy === story.id}Opening…
					{:else}<Icon name="chevron-right" size={18} />{/if}
				</button>
			{/each}
		{/if}
	{:else if !error}
		<p role="status">Loading friendship…</p>
	{/if}
	{#if error}
		<p class="error-box" role="alert">{error}</p>
		{#if !bond}<button class="btn btn-ghost" onclick={load}>Try again</button>{/if}
	{/if}
{/if}

<style>
	.bond { display: grid; align-content: center; min-height: 44px; text-decoration: none; color: var(--ink); font-size: var(--text-sm); }
	.line, .story { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
	.line span { color: var(--muted); }
	progress { display: block; width: 100%; height: 6px; margin: 7px 0; appearance: none; border: 0; border-radius: 6px; overflow: hidden; background: var(--line); }
	progress::-webkit-progress-bar { background: transparent; }
	progress::-webkit-progress-value { background: var(--jade); border-radius: 6px; }
	progress::-moz-progress-bar { background: var(--jade); }
	h2 { margin: 28px 0 6px; font-family: var(--font-display); }
	.story { width: 100%; padding: 18px 0; border: 0; border-bottom: 1px solid var(--line); background: transparent; color: var(--ink); text-align: left; }
	.story:disabled { opacity: 1; color: var(--ink-soft); }
</style>
