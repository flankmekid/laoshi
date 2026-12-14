<script lang="ts">
	import { goto } from '$app/navigation';
	import { postJson, ApiError } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import Icon from '$lib/components/Icon.svelte';
	import type { SessionInfo } from '$lib/types';

	const topics = [
		{
			name: 'Daily vocabulary',
			category: 'daily',
			hanzi: '日常',
			hint: 'The words you meet most days'
		},
		{ name: 'Technology', category: 'technology', hanzi: '科技', hint: 'Phones, apps and computers' },
		{ name: 'Food', category: 'food', hanzi: '食物', hint: 'Meals, tastes and ordering' },
		{ name: 'Travel', category: 'travel', hanzi: '旅行', hint: 'Stations, hotels and directions' },
		{ name: 'School', category: 'school', hanzi: '学校', hint: 'Classes, teachers and study' }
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
			const response = await postJson<{ session: SessionInfo }>('/api/sessions', {
				kind: 'chat',
				topic: chosen,
				category
			});
			await goto(`/chat/session/${response.session.id}`);
		} catch (cause) {
			error = cause instanceof ApiError ? cause.message : 'Could not start that conversation.';
			busy = null;
		}
	}

	let name = $derived(appState.me?.character.name || 'laoshi');
</script>

<svelte:head>
	<title>Pick a topic · laoshi</title>
</svelte:head>

<main class="page">
	<a class="back-link" href="/chat"><Icon name="arrow-left" size={18} /> Chat</a>
	<div class="page-head">
		<div>
			<p class="page-kicker">Chat with {name}</p>
			<h1 class="page-title">Choose the ground we stand on.</h1>
			<p class="page-sub">
				{name} will open the conversation, keep it on useful words, and correct you depending on
				your teaching style.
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
		<label for="custom-topic" class="label">Or give {name} your own topic</label>
		<div class="custom-row">
			<input
				id="custom-topic"
				class="input"
				placeholder="My weekend, buying tea, job interviews…"
				bind:value={custom}
				maxlength="120"
				disabled={busy !== null}
			/>
			<button class="btn btn-ink" type="submit" disabled={busy !== null || !custom.trim()}>
				{busy === custom.trim() && busy ? 'Starting…' : 'Start'}
			</button>
		</div>
	</form>
</main>

<style>
	.topics {
		display: grid;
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
