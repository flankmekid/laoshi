<script lang="ts">
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import Starters from '../Starters.svelte';
	import { postJson, ApiError } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import Icon from '$lib/components/Icon.svelte';
	import type { SessionInfo } from '$lib/types';

	const browse = $derived(page.url.searchParams.has('browse'));
	const topics = [
		{ name: 'Daily life', category: 'daily', hanzi: '日常', hint: 'Home, weather and weekend plans' },
		{ name: 'Friends', category: 'friends', hanzi: '朋友', hint: 'Roommates, parties and falling out' },
		{ name: 'Technology', category: 'technology', hanzi: '科技', hint: 'Phones, apps and computers' },
		{ name: 'Food', category: 'food', hanzi: '食物', hint: 'Meals, tastes and ordering' },
		{ name: 'Shopping', category: 'shopping', hanzi: '购物', hint: 'Sizes, bargains and returns' },
		{ name: 'Travel', category: 'travel', hanzi: '旅行', hint: 'Stations, hotels and directions' },
		{ name: 'School', category: 'school', hanzi: '学校', hint: 'Classes, teachers and study' },
		{ name: 'Work', category: 'work', hanzi: '工作', hint: 'First days, deadlines and interviews' },
		{ name: 'Films, music and books', category: 'stories', hanzi: '故事', hint: 'Tastes, spoilers and arguments' },
		{ name: 'Making things', category: 'making', hanzi: '动手', hint: 'Cooking, drawing, photos and code' },
		{ name: 'Culture', category: 'culture', hanzi: '文化', hint: 'Festivals, manners and poems' }
	];

	let custom = $state('');
	let busy = $state<string | null>(null);
	let error = $state<string | null>(null);

	async function start(topic: string, category: string) {
		const chosen = topic.trim();
		if (!chosen || busy) return;
		busy = chosen;
		error = null;
		try {
			const response = await postJson<{ session: SessionInfo }>('/api/chats/roleplay', {
				topic: chosen,
				category
			});
			await goto(`/chat/session/${response.session.id}`);
		} catch (cause) {
			error = cause instanceof ApiError ? cause.message : 'The scene could not start.';
			busy = null;
		}
	}

	let name = $derived(appState.me?.character.name || 'laoshi');
</script>

<svelte:head>
	<title>{browse ? 'All topics' : 'Play a scene'} · laoshi</title>
</svelte:head>

<main class="page">
	<a class="back-link" href="/chat"><Icon name="arrow-left" size={18} /> Chat</a>
	{#if browse}
		<div class="page-head">
			<h1 class="page-title">All topics</h1>
			<button class="btn btn-primary btn-sm" type="button"
				onclick={() => goto('/chat/session/' + crypto.randomUUID() + '?new')}>Write your own</button>
		</div>
		<Starters browse />
	{:else}
	<div class="page-head">
		<div>
			<h1 class="page-title">Play a scene</h1>
			<p class="page-sub">
				Pick a situation. {name} takes one part, you take the other, and {name} speaks first.
			</p>
		</div>
	</div>

	{#if error}
		<p class="error-box" role="alert">{error}</p>
	{/if}

	<section class="topics" aria-label="Topics">
		{#each topics as topic (topic.name)}
			<button
				type="button"
				class="topic"
				onclick={() => start(topic.name, topic.category)}
				disabled={busy !== null}
			>
				<span class="topic-hanzi cjk-display" aria-hidden="true">{topic.hanzi}</span>
				<span class="topic-copy">
					<span class="topic-name">{topic.name}</span>
					<span class="topic-hint">{topic.hint}</span>
				</span>
				<span class="topic-arrow">
					{#if busy === topic.name}<span class="spinner"></span>{:else}<Icon
							name="chevron-right"
							size={18}
						/>{/if}
				</span>
			</button>
		{/each}
	</section>

	<form
		class="custom-topic"
		onsubmit={(event) => {
			event.preventDefault();
			start(custom, 'custom');
		}}
	>
		<label for="custom-topic" class="label">Or describe your own scene</label>
		<div class="custom-row">
			<input
				id="custom-topic"
				class="input"
				placeholder="Returning a jacket that is too small"
				bind:value={custom}
				maxlength="120"
				disabled={busy !== null}
			/>
			<button class="btn btn-ink" type="submit" disabled={busy !== null || !custom.trim()}>
				{busy === custom.trim() && busy ? 'Starting…' : 'Start'}
			</button>
		</div>
	</form>
	{/if}
</main>

<style>
	.topics {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(min(320px, 100%), 1fr));
		gap: 10px;
	}

	.topic {
		display: grid;
		grid-template-columns: 62px minmax(0, 1fr) 30px;
		align-items: center;
		gap: 14px;
		width: 100%;
		min-height: 82px;
		padding: 10px 16px;
		border: 1px solid var(--line);
		border-radius: var(--radius-lg);
		background: var(--card);
		color: var(--ink);
		text-align: left;
		box-shadow: var(--shadow-flat);
		transition:
			border-color 140ms ease,
			transform 140ms ease,
			background-color 140ms ease;
	}

	.topic:hover:not(:disabled) {
		border-color: var(--cinnabar);
		transform: translateX(3px);
		background: var(--card-bright);
	}

	.topic-hanzi {
		display: grid;
		place-items: center;
		width: 58px;
		height: 58px;
		border-radius: var(--radius-sm);
		background: var(--paper-deep);
		color: var(--cinnabar-deep);
		font-size: 1.3rem;
	}

	.topic-copy {
		display: grid;
		gap: 3px;
	}

	.topic-name {
		font-family: var(--font-display);
		font-size: 1.35rem;
		font-weight: 600;
	}

	.topic-hint {
		font-size: var(--text-sm);
		color: var(--muted);
	}

	.topic-arrow {
		display: grid;
		place-items: center;
		color: var(--muted);
	}

	.custom-topic {
		display: grid;
		gap: 8px;
		margin-top: 26px;
		padding-top: 22px;
		border-top: 1px solid var(--line);
	}

	.custom-row {
		display: flex;
		gap: 10px;
	}

	.custom-row .btn {
		flex: 0 0 auto;
	}

	@media (max-width: 560px) {
		.topic {
			grid-template-columns: 50px minmax(0, 1fr) 22px;
			gap: 12px;
			min-height: 72px;
			padding: 8px 12px;
		}

		.topic-hanzi {
			width: 48px;
			height: 48px;
			font-size: 1.1rem;
		}

		.topic-name {
			font-size: 1.18rem;
		}

		.custom-row {
			flex-direction: column;
		}

		.custom-row .btn {
			width: 100%;
		}
	}
</style>
