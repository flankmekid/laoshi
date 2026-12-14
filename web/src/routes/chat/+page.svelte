<script lang="ts">
	import { onMount } from 'svelte';
	import { api, patchJson, ApiError } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import { avatarState } from '$lib/avatar.svelte';
	import { shortDate } from '$lib/format';
	import type { ChatHistoryItem } from '$lib/types';
	import Avatar from '$lib/components/Avatar.svelte';
	import ConfirmDialog from '$lib/components/ConfirmDialog.svelte';
	import Icon from '$lib/components/Icon.svelte';

	let me = $derived(appState.me);
	let name = $derived(me?.character.name || 'laoshi');
	let chats = $state<ChatHistoryItem[]>([]);
	let historyLoading = $state(true);
	let historyError = $state<string | null>(null);
	let renamingId = $state<string | null>(null);
	let renameDraft = $state('');
	let renaming = $state(false);
	let deleteTarget = $state<ChatHistoryItem | null>(null);
	let deleting = $state(false);

	async function loadChats() {
		historyLoading = true;
		historyError = null;
		try {
			const data = await api<{ chats: ChatHistoryItem[] }>('/api/chats');
			chats = data.chats ?? [];
		} catch (cause) {
			historyError =
				cause instanceof ApiError ? cause.message : 'Could not load your chat history.';
		} finally {
			historyLoading = false;
		}
	}

	function startRename(chat: ChatHistoryItem) {
		renamingId = chat.id;
		renameDraft = chat.title || chat.topic || '';
		historyError = null;
	}

	function cancelRename() {
		renamingId = null;
		renameDraft = '';
	}

	async function saveRename(event: SubmitEvent) {
		event.preventDefault();
		const title = renameDraft.trim();
		if (!renamingId || !title || renaming) return;
		renaming = true;
		historyError = null;
		try {
			const response = await patchJson<{ session: { title?: string | null } }>(
				`/api/sessions/${renamingId}`,
				{ title }
			);
			const savedTitle = response.session.title || title;
			chats = chats.map((chat) =>
				chat.id === renamingId ? { ...chat, title: savedTitle } : chat
			);
			cancelRename();
		} catch (cause) {
			historyError =
				cause instanceof ApiError ? cause.message : 'Could not rename that chat.';
		} finally {
			renaming = false;
		}
	}

	async function confirmDelete() {
		if (!deleteTarget || deleting) return;
		deleting = true;
		historyError = null;
		try {
			await api(`/api/sessions/${deleteTarget.id}`, { method: 'DELETE' });
			chats = chats.filter((chat) => chat.id !== deleteTarget?.id);
			deleteTarget = null;
		} catch (cause) {
			historyError =
				cause instanceof ApiError ? cause.message : 'Could not delete that chat.';
		} finally {
			deleting = false;
		}
	}

	onMount(() => {
		avatarState.set('happy', 9000);
		void loadChats();
		return () => avatarState.set('neutral');
	});
</script>

<svelte:head>
	<title>Chat with laoshi · laoshi</title>
</svelte:head>

<main class="page">
	<div class="entry-grid">
		<section class="host" aria-label="laoshi">
			<p class="page-kicker">Study with {name}</p>
			<h1 class="page-title">Shall we review,<br />or talk about something?</h1>
			<div class="host-avatar">
				<div class="bubble">Pick what fits today. Both choices keep the lesson moving.</div>
				<Avatar />
			</div>
		</section>

		<section class="choices" aria-label="Chat options">
			<a class="choice review" href="/revise">
				<span class="choice-icon"><Icon name="revise" size={26} /></span>
				<span class="choice-copy">
					<span class="choice-kicker">Recap first</span>
					<span class="choice-title">Review with laoshi</span>
					<span class="choice-text">
						Today's due cards, then three to five short prompts using the words you just saw.
						{name} reacts to every answer.
					</span>
					<span class="choice-meta">FSRS cards · reactions · practice</span>
				</span>
				<span class="choice-arrow"><Icon name="chevron-right" size={22} /></span>
			</a>

			<a class="choice talk" href="/chat/topic">
				<span class="choice-icon"><Icon name="chat" size={26} /></span>
				<span class="choice-copy">
					<span class="choice-kicker">Talk it through</span>
					<span class="choice-title">Chat with laoshi</span>
					<span class="choice-text">
						Choose food, travel, technology, school, daily words, or a topic of your own. The
						conversation stays on study goals.
					</span>
					<span class="choice-meta">Topic talk · corrections inline or at the end</span>
				</span>
				<span class="choice-arrow"><Icon name="chevron-right" size={22} /></span>
			</a>
		</section>
	</div>

	<section class="history" aria-label="Chat history">
		<div class="history-head">
			<div>
				<p class="page-kicker">Pick up where you left off</p>
				<h2 class="section-title">Chat history</h2>
			</div>
			{#if !historyLoading && chats.length}
				<span class="history-count">{chats.length} {chats.length === 1 ? 'chat' : 'chats'}</span>
			{/if}
		</div>

		{#if historyError}
			<p class="error-box" role="alert">{historyError}</p>
		{/if}

		{#if historyLoading}
			<div class="history-empty">
				<span class="spinner"></span>
				<span class="muted small">Loading your chats…</span>
			</div>
		{:else if !chats.length}
			<div class="history-empty">
				<Icon name="chat" size={24} />
				<span class="muted small">No chats yet. Start one above and it will stay here.</span>
			</div>
		{:else}
			<ul class="history-list">
				{#each chats as chat (chat.id)}
					<li class="history-item">
						<a class="history-main" href={`/chat/session/${chat.id}`}>
							<span class="history-title-row">
								<span class="history-title">{chat.title || chat.topic || 'New chat'}</span>
								{#if chat.ended_at}<span class="chip ended-chip">Ended</span>{/if}
							</span>
							<span class="history-topic">{chat.topic || 'Chat with laoshi'}</span>
							<span class="history-preview">
								{chat.last_message || 'No messages yet.'}
							</span>
						</a>
						<div class="history-side">
							<span class="history-date">
								{shortDate(chat.last_message_at ?? chat.started_at)}
							</span>
							{#if renamingId === chat.id}
								<form class="rename-form" onsubmit={saveRename}>
									<label class="sr-only" for={`rename-${chat.id}`}>Chat title</label>
									<input
										id={`rename-${chat.id}`}
										class="input rename-input"
										maxlength="120"
										bind:value={renameDraft}
										disabled={renaming}
									/>
									<button class="btn btn-primary btn-sm" type="submit" disabled={renaming}>
										Save
									</button>
									<button class="btn btn-quiet btn-sm" type="button" onclick={cancelRename}>
										Cancel
									</button>
								</form>
							{:else}
								<div class="history-actions">
									<button type="button" onclick={() => startRename(chat)}>Rename</button>
									<button type="button" class="danger-link" onclick={() => (deleteTarget = chat)}>
										Delete
									</button>
								</div>
							{/if}
						</div>
					</li>
				{/each}
			</ul>
		{/if}
	</section>
</main>

{#if deleteTarget}
	<ConfirmDialog
		title="Delete this chat?"
		message="This removes the chat and its messages. Your long-term memories stay."
		confirmLabel="Delete"
		cancelLabel="Cancel"
		busy={deleting}
		danger
		onconfirm={confirmDelete}
		oncancel={() => (deleteTarget = null)}
	/>
{/if}

<style>
	.entry-grid {
		display: grid;
		grid-template-columns: minmax(0, 0.86fr) minmax(0, 1.14fr);
		gap: clamp(24px, 5vw, 64px);
		align-items: center;
		min-height: calc(100dvh - 210px);
	}

	.history {
		display: grid;
		gap: 12px;
		margin-top: clamp(28px, 5vw, 54px);
		padding-top: 22px;
		border-top: 1px solid var(--line);
	}

	.history-head {
		display: flex;
		align-items: flex-end;
		justify-content: space-between;
		gap: 16px;
	}

	.history-count {
		font-size: var(--text-xs);
		font-weight: 700;
		color: var(--muted);
	}

	.history-empty {
		display: flex;
		align-items: center;
		gap: 10px;
		padding: 20px;
		border: 1px dashed var(--line-strong);
		border-radius: var(--radius-sm);
		color: var(--muted);
	}

	.history-list {
		display: grid;
		gap: 8px;
		margin: 0;
		padding: 0;
		list-style: none;
	}

	.history-item {
		display: grid;
		grid-template-columns: minmax(0, 1fr) minmax(150px, auto);
		align-items: center;
		gap: 16px;
		padding: 12px 14px;
		border: 1px solid var(--line);
		border-radius: var(--radius-sm);
		background: color-mix(in srgb, var(--card) 78%, transparent);
	}

	.history-item:hover {
		border-color: var(--line-strong);
		background: var(--card-bright);
	}

	.history-main {
		display: grid;
		gap: 3px;
		min-width: 0;
		color: var(--ink);
		text-decoration: none;
	}

	.history-title-row {
		display: flex;
		align-items: center;
		flex-wrap: wrap;
		gap: 8px;
	}

	.history-title {
		font-family: var(--font-display);
		font-size: 1.1rem;
		font-weight: 600;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.ended-chip {
		color: var(--muted);
		background: var(--sand-wash);
	}

	.history-topic {
		font-size: var(--text-xs);
		color: var(--jade-deep);
		font-weight: 700;
	}

	.history-preview {
		font-size: var(--text-sm);
		color: var(--muted);
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.history-side {
		display: grid;
		justify-items: end;
		gap: 6px;
		min-width: 0;
	}

	.history-date {
		font-size: var(--text-xs);
		color: var(--muted);
		font-variant-numeric: tabular-nums;
	}

	.history-actions {
		display: flex;
		gap: 10px;
	}

	.history-actions button {
		padding: 0;
		border: 0;
		background: transparent;
		color: var(--jade-deep);
		font-size: var(--text-xs);
		font-weight: 700;
	}

	.history-actions .danger-link {
		color: var(--cinnabar-deep);
	}

	.rename-form {
		display: flex;
		flex-wrap: wrap;
		justify-content: flex-end;
		gap: 6px;
		width: 100%;
	}

	.rename-input {
		min-height: 40px;
		width: min(220px, 100%);
	}

	.host {
		align-self: start;
		padding-top: clamp(0px, 5vw, 46px);
	}

	.host-avatar {
		position: relative;
		width: min(300px, 64vw);
		margin: 30px auto 0;
	}

	.host-avatar :global(.avatar-root) {
		width: 100%;
	}

	.bubble {
		position: absolute;
		z-index: 2;
		top: -22px;
		left: -30px;
		width: min(230px, 58vw);
		padding: 12px 14px;
		background: var(--card-bright);
		border: 1px solid var(--line);
		border-radius: var(--radius-lg);
		box-shadow: var(--shadow);
		font-size: var(--text-sm);
		line-height: 1.5;
		transform: rotate(-2deg);
	}

	.choices {
		display: grid;
		gap: 16px;
	}

	.choice {
		display: grid;
		grid-template-columns: auto minmax(0, 1fr) auto;
		align-items: center;
		gap: 16px;
		min-height: 186px;
		padding: 24px;
		border: 1px solid var(--line);
		border-radius: var(--radius-lg);
		color: var(--ink);
		text-decoration: none;
		box-shadow: var(--shadow);
		transition:
			transform 160ms ease,
			border-color 160ms ease,
			background-color 160ms ease;
	}

	.choice:hover {
		transform: translateY(-2px);
		border-color: var(--line-strong);
	}

	.choice:active {
		transform: translateY(0);
	}

	.choice.review {
		background:
			linear-gradient(90deg, color-mix(in srgb, var(--cinnabar) 10%, transparent), transparent 36%),
			var(--card-bright);
		border-left: 4px solid var(--cinnabar);
	}

	.choice.talk {
		background: color-mix(in srgb, var(--card) 72%, transparent);
	}

	.choice-icon {
		display: grid;
		place-items: center;
		width: 58px;
		height: 58px;
		border-radius: 50%;
		background: var(--card);
		border: 1px solid var(--line);
		color: var(--cinnabar-deep);
	}

	.talk .choice-icon {
		color: var(--jade-deep);
	}

	.choice-copy {
		display: grid;
		gap: 5px;
	}

	.choice-kicker {
		font-family: var(--font-display);
		font-style: italic;
		font-size: var(--text-sm);
		color: var(--cinnabar-deep);
	}

	.talk .choice-kicker {
		color: var(--jade-deep);
	}

	.choice-title {
		font-family: var(--font-display);
		font-size: clamp(1.55rem, 2.4vw, 2.05rem);
		font-weight: 600;
		line-height: 1.08;
		letter-spacing: -0.02em;
	}

	.choice-text {
		font-size: var(--text-sm);
		color: var(--ink-soft);
		max-width: 40ch;
	}

	.choice-meta {
		margin-top: 4px;
		font-size: 0.7rem;
		font-weight: 700;
		letter-spacing: 0.04em;
		text-transform: uppercase;
		color: var(--muted);
	}

	.choice-arrow {
		color: var(--muted);
	}

	@media (max-width: 860px) {
		.entry-grid {
			grid-template-columns: 1fr;
			min-height: 0;
			gap: 26px;
		}

		.host {
			padding-top: 0;
		}

		.host-avatar {
			width: min(232px, 58vw);
			margin-top: 26px;
		}

		.bubble {
			left: 50%;
			transform: translateX(-50%) rotate(-1deg);
			top: -28px;
			width: min(260px, 74vw);
		}

		.choice {
			min-height: 0;
			padding: 18px;
			gap: 12px;
		}

		.choice-icon {
			width: 46px;
			height: 46px;
		}

		.choice-text {
			font-size: var(--text-xs);
		}

		.history-item {
			grid-template-columns: 1fr;
			gap: 8px;
		}

		.history-side {
			justify-items: start;
		}

		.rename-form {
			justify-content: flex-start;
		}
	}
</style>
