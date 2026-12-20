<script lang="ts">
	import { onMount } from 'svelte';
	import { appState } from '$lib/app.svelte';
	import { sync } from '$lib/offline/sync.svelte';
	import Icon from './Icon.svelte';

	interface Story {
		id: number;
		title: string;
		available: boolean;
	}

	let story = $state<Story | null>(null);
	let key = $derived(`stories-seen:${appState.me?.character.id}`);

	onMount(() => {
		let gone = false;
		void (async () => {
			const { data } = await sync.read<{ stories: Story[] }>('/api/friendship');
			const seen = (await sync.recall<number>(key)) ?? -1;
			const newest = data.stories.filter((item) => item.available).at(-1);
			if (!gone && newest && newest.id > seen) story = newest;
		})().catch(() => {});
		return () => { gone = true; };
	});

	function dismiss() {
		if (story) void sync.remember(key, story.id);
		story = null;
	}
</script>

{#if story && appState.me?.settings.familiarity !== 'reserved'}
	<div class="invite">
		<a href="/friendship" onclick={dismiss}>
			<Icon name="book" size={18} /> {appState.me?.character.name} has a story: {story.title}
		</a>
		<button class="btn btn-quiet btn-icon" type="button" aria-label="Not now" onclick={dismiss}>
			<Icon name="x" size={18} />
		</button>
	</div>
{/if}

<style>
	.invite {
		display: flex;
		align-items: center;
		margin-bottom: 8px;
		border: 1px solid var(--line);
		border-radius: var(--radius-sm);
		background: var(--card-bright);
		font-size: var(--text-sm);
	}

	a {
		flex: 1;
		display: flex;
		align-items: center;
		gap: 10px;
		min-height: 44px;
		padding: 4px 0 4px 14px;
		color: var(--ink);
		text-decoration: none;
	}
</style>
