<script lang="ts">
	import { goto } from '$app/navigation';
	import { api, patchJson } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import { shortDate } from '$lib/format';
	import { label } from '$lib/labels';
	import { sync } from '$lib/offline/sync.svelte';
	import type { ChatHistoryItem } from '$lib/types';
	import Icon from '$lib/components/Icon.svelte';
	import Friendship from '$lib/components/Friendship.svelte';
	import Starters from './Starters.svelte';

	let chats = $state.raw<ChatHistoryItem[]>([]);
	let query = $state('');
	let loading = $state(true);
	let error = $state<string | null>(null);
	let version = $state(0);
	let renaming = $state<{ id: string; title: string } | null>(null);
	let removing = $state<ChatHistoryItem | null>(null);
	let dialog = $state<HTMLDialogElement>();
	let busy = $state(false);
	let starterVersion = $state(0);

	let name = $derived(appState.me?.character.name ?? 'laoshi');

	$effect(() => {
		version;
		const search = query.trim();
		let stale = false;
		const timer = setTimeout(
			async () => {
				try {
					const path = search ? `/api/chats?q=${encodeURIComponent(search)}` : '/api/chats';
					const { data } = await sync.read<{ chats: ChatHistoryItem[] }>(path);
					if (!stale) [chats, error] = [data.chats, null];
				} catch (cause) {
					if (!stale) error = cause instanceof Error ? cause.message : 'Your chats did not load.';
				} finally {
					if (!stale) loading = false;
				}
			},
			search ? 250 : 0
		);
		return () => {
			stale = true;
			clearTimeout(timer);
		};
	});

	/** The chat gets its id here and is stored with its first message. */
	const start = () => goto(`/chat/session/${crypto.randomUUID()}?new`);

	async function rename(event: SubmitEvent) {
		event.preventDefault();
		if (!renaming?.title.trim() || busy) return;
		busy = true;
		try {
			await patchJson(`/api/sessions/${renaming.id}`, { title: renaming.title.trim() });
			renaming = null;
			version += 1;
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'That name could not be saved.';
		} finally {
			busy = false;
		}
	}

	async function remove(forget: boolean) {
		const chat = removing;
		if (!chat || busy) return;
		busy = true;
		try {
			await api(`/api/sessions/${chat.id}?forget=${forget}`, { method: 'DELETE' });
			chats = chats.filter((other) => other.id !== chat.id);
			starterVersion += 1;
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'That chat could not be deleted.';
		} finally {
			busy = false;
			dialog?.close();
		}
	}
</script>

<svelte:head>
	<title>Chat · laoshi</title>
</svelte:head>

<main class="page chats">
	<header>
		<h1 class="page-title">Chat</h1>
		<button class="btn btn-primary" type="button" onclick={start}>
			<Icon name="plus" size={19} />
			{label('newChat', appState.me?.settings.ui_immersion).main}
		</button>
	</header>
	<Friendship compact />
	<div class="ways">
		<a href="/voice"><Icon name="mic" size={20} /> Talk out loud</a>
		<a href="/chat/topic"><Icon name="lightbulb" size={20} /> Play a scene</a>
		<a href="/memories"><Icon name="eye" size={20} /> What {name} remembers</a>
	</div>

	{#key starterVersion}
		<div hidden={!!query.trim()}><Starters /></div>
	{/key}
	<input
		class="input"
		type="search"
		placeholder="Search your chats"
		aria-label="Search your chats"
		bind:value={query}
	/>
	{#if error}<p class="error-box" role="alert">{error}</p>{/if}

	{#if loading}
		<div class="skeleton" style="height: 240px"></div>
	{:else if !chats.length && !error}
		<div class="empty-state">
			<strong>{query ? 'No chat mentions that' : 'No chats yet'}</strong>
			{#if !query}<p>Write to {name} about anything. Chats stay here.</p>{/if}
		</div>
	{:else}
		<ul>
			{#each chats as chat (chat.id)}
				<li>
					{#if renaming?.id === chat.id}
						<form onsubmit={rename}>
							<input
								class="input"
								maxlength="120"
								aria-label="Chat name"
								bind:value={renaming.title}
							/>
							<button class="btn btn-primary btn-sm" type="submit" disabled={busy}>Save</button>
							<button class="btn btn-quiet btn-sm" type="button" onclick={() => (renaming = null)}>
								Cancel
							</button>
						</form>
					{:else}
						<a href={`/chat/session/${chat.id}`}>
							<span class="title">
								{#if chat.unread}<span class="dot" role="img" aria-label="Unread"></span>{/if}
								<strong>{chat.title || chat.topic || 'New chat'}</strong>
								{#if chat.mode === 'roleplay'}<span class="chip">Scene</span>{/if}
							</span>
							<span class="preview">{chat.last_message}</span>
						</a>
						<span class="small muted">{shortDate(chat.last_message_at ?? chat.started_at)}</span>
						<button
							class="btn btn-quiet btn-icon"
							type="button"
							aria-label={`Rename ${chat.title || 'chat'}`}
							onclick={() => (renaming = { id: chat.id, title: chat.title || chat.topic || '' })}
						>
							<Icon name="pencil" size={18} />
						</button>
						<button
							class="btn btn-quiet btn-icon"
							type="button"
							aria-label={`Delete ${chat.title || 'chat'}`}
							onclick={() => {
								removing = chat;
								dialog?.showModal();
							}}
						>
							<Icon name="trash" size={18} />
						</button>
					{/if}
				</li>
			{/each}
		</ul>
	{/if}
</main>

<dialog bind:this={dialog} aria-labelledby="delete-title" onclose={() => (removing = null)}>
	<h2 class="section-title" id="delete-title">Delete this chat?</h2>
	<p>
		{name} may also remember facts from it. You can keep those or have {name} forget them. Your
		Notebook and cards stay either way.
	</p>
	<button class="btn btn-danger" type="button" disabled={busy} onclick={() => remove(true)}>
		Delete and forget
	</button>
	<button class="btn btn-ghost" type="button" disabled={busy} onclick={() => remove(false)}>
		Delete, but remember
	</button>
	<button class="btn btn-quiet" type="button" onclick={() => dialog?.close()}>Cancel</button>
</dialog>

<style>
	.chats {
		display: grid;
		grid-template-columns: minmax(0, 1fr);
		gap: 16px;
		max-width: 780px;
	}

	header {
		display: flex;
		flex-wrap: wrap;
		gap: 8px;
		align-items: center;
		justify-content: space-between;
	}

	.ways {
		display: flex;
		flex-wrap: wrap;
		gap: 4px 22px;
	}

	.ways a {
		display: inline-flex;
		align-items: center;
		gap: 8px;
		min-height: 44px;
		font-weight: 600;
	}

	ul {
		margin: 0;
		padding: 0;
		list-style: none;
	}

	li {
		display: flex;
		align-items: center;
		border-top: 1px solid var(--line);
	}

	li > a {
		flex: 1;
		display: grid;
		grid-template-columns: minmax(0, 1fr);
		min-width: 0;
		padding: 14px 12px 14px 0;
		text-decoration: none;
	}

	li > a:hover strong {
		text-decoration: underline;
	}

	.title {
		display: flex;
		align-items: center;
		gap: 8px;
	}

	.title strong,
	.preview {
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.preview {
		color: var(--muted);
		font-size: var(--text-sm);
	}

	.dot {
		flex: none;
		width: 9px;
		height: 9px;
		border-radius: 50%;
		background: var(--cinnabar);
	}

	li form {
		display: flex;
		flex: 1;
		min-width: 0;
		gap: 6px;
		padding: 10px 0;
	}

	dialog {
		width: min(440px, calc(100vw - 32px));
		padding: 24px;
		border: 1px solid var(--line);
		border-radius: var(--radius-lg);
		background: var(--card-bright);
		color: var(--ink);
	}

	dialog[open] {
		display: grid;
		gap: 12px;
	}

	dialog::backdrop {
		background: var(--overlay);
	}

	@media (max-width: 520px) {
		.chats {
			gap: 10px;
		}

		.ways {
			gap: 0 16px;
			font-size: var(--text-sm);
		}

		li form {
			flex-wrap: wrap;
			justify-content: flex-end;
		}

		li > .small {
			display: none;
		}
	}
</style>
