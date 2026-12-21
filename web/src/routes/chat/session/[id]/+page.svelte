<script lang="ts">
	import { tick, untrack } from 'svelte';
	import { replaceState } from '$app/navigation';
	import { page } from '$app/state';
	import { api, postJson } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import { audioPlayer } from '$lib/audio.svelte';
	import { Conversation } from '$lib/chat/conversation.svelte';
	import { sync } from '$lib/offline/sync.svelte';
	import type { ChatScenario, SessionInfo, ToneReport } from '$lib/types';
	import Bubble from '$lib/components/Bubble.svelte';
	import Icon from '$lib/components/Icon.svelte';
	import ToneFeedback from '$lib/components/ToneFeedback.svelte';
	import VoiceRecorder from '$lib/components/VoiceRecorder.svelte';

	interface Attachment {
		id: string;
		preview: string;
	}

	const MAX_IMAGES = 4;

	let chat = $state.raw(untrack(() => new Conversation(page.params.id!)));
	let draft = $state('');
	let attachments = $state<Attachment[]>([]);
	let uploading = $state(false);
	let error = $state<string | null>(null);
	let openError = $state<string | null>(null);
	let tones = $state<ToneReport | null>(null);
	let panel = $state<HTMLElement>();
	let scroller = $state<HTMLElement>();
	let picker = $state<HTMLInputElement>();
	let composer = $state<HTMLTextAreaElement>();
	let changing = $state(false);

	let name = $derived(appState.me?.character.name ?? 'laoshi');
	let voice = $derived(Boolean(appState.me?.settings.voice_enabled));
	let scenario = $derived(chat.session?.meta?.scenario as ChatScenario | undefined);
	let ended = $derived(Boolean(chat.session?.ended_at));
	let empty = $derived(!chat.loading && !chat.messages.length && !chat.outgoing);
	let sendable = $derived(
		!chat.queued && !chat.loading && !changing && !ended && !uploading &&
		sync.online && (draft.trim() !== '' || attachments.length > 0)
	);

	async function open(conversation: Conversation) {
		openError = null;
		try {
			await conversation.load(page.url.searchParams.has('new'));
		} catch (cause) {
			openError = cause instanceof Error ? cause.message : 'This chat could not be opened.';
		}
	}

	$effect(() => {
		const id = page.params.id!;
		return untrack(() => {
			if (chat.id !== id) {
				draft = '';
				attachments.forEach((image) => URL.revokeObjectURL(image.preview));
				attachments = [];
				chat = new Conversation(id);
			}
			const current = chat;
			void open(current);
			return () => {
				current.close();
				untrack(() => {
					attachments.forEach((image) => URL.revokeObjectURL(image.preview));
					attachments = [];
				});
				audioPlayer.stop();
			};
		});
	});

	// Stay at the newest bubble, unless the learner scrolled up to read.
	let pinned = true;

	// iOS can pan the layout viewport while the keyboard shrinks the visible area.
	$effect(() => {
		const viewport = window.visualViewport;
		const element = panel;
		const log = scroller;
		if (!viewport || !element || !log) return;
		const fit = () => {
			if (viewport.scale !== 1) return;
			element.style.height = viewport.height + 'px';
			element.style.top = viewport.offsetTop + 'px';
		};
		const observer = new ResizeObserver(() => {
			if (pinned) log.scrollTop = log.scrollHeight;
		});
		observer.observe(log);
		fit();
		viewport.addEventListener('resize', fit);
		viewport.addEventListener('scroll', fit);
		return () => {
			observer.disconnect();
			viewport.removeEventListener('resize', fit);
			viewport.removeEventListener('scroll', fit);
		};
	});

	$effect(() => {
		chat.messages;
		chat.outgoing;
		chat.busy;
		chat.failure;
		if (pinned) void tick().then(() => scroller?.scrollTo({ top: scroller.scrollHeight }));
	});

	function onscroll() {
		if (!scroller) return;
		pinned = scroller.scrollHeight - scroller.scrollTop - scroller.clientHeight < 80;
	}

	async function earlier() {
		const before = scroller?.scrollHeight ?? 0;
		try {
			await chat.earlier();
			await tick();
			scroller?.scrollBy({ top: scroller.scrollHeight - before });
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'Earlier messages did not load.';
		}
	}

	$effect(() => {
		if (!chat.queued) return;
		if (!sync.online || chat.failure) chat.queued = false;
		else if (!chat.busy && chat.takeQueued()) untrack(() => void send());
	});

	async function send() {
		if (!sendable) return;
		if (chat.busy) return chat.queue();
		const current = chat;
		const text = draft.trim();
		const images = attachments;
		draft = '';
		attachments = [];
		error = null;
		pinned = true;
		await chat.send(text, images.map((image) => image.id));
		images.forEach((image) => URL.revokeObjectURL(image.preview));
		if (chat !== current || page.params.id !== current.id) return;
		if (page.url.searchParams.has('new') && chat.session) replaceState(page.url.pathname, {});
		if (chat.failure && !chat.failure.retry && chat.outgoing) {
			// Nothing was stored, so the words go back where they can be changed.
			draft = [chat.takeBack(), draft].filter(Boolean).join('\n');
		}
	}

	function onkeydown(event: KeyboardEvent) {
		if (event.key !== 'Enter' || event.shiftKey || event.isComposing) return;
		// Touch keyboards have no Shift+Enter, so there Enter starts a new line.
		if (matchMedia('(pointer: coarse)').matches) return;
		event.preventDefault();
		void send();
	}

	async function attach(files: Iterable<File>) {
		if (chat.queued || uploading) return;
		const current = chat;
		const images = [...files].filter((file) => file.type.startsWith('image/'));
		if (!images.length) return;
		uploading = true;
		error = null;
		try {
			for (const file of images.slice(0, MAX_IMAGES - attachments.length)) {
				const form = new FormData();
				form.append('image', file);
				const { id } = await api<{ id: string }>('/api/images', { method: 'POST', body: form });
				if (chat !== current || page.params.id !== current.id) return;
				attachments.push({ id, preview: URL.createObjectURL(file) });
			}
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'The picture could not be added.';
		} finally {
			uploading = false;
			if (picker) picker.value = '';
		}
	}

	function detach(image: Attachment) {
		attachments = attachments.filter((other) => other.id !== image.id);
		URL.revokeObjectURL(image.preview);
		// An unsent picture expires on the server anyway.
		void api(`/api/images/${image.id}`, { method: 'DELETE' }).catch(() => {});
	}

	function onpaste(event: ClipboardEvent) {
		const files = event.clipboardData?.files;
		if (files?.length) {
			event.preventDefault();
			void attach(files);
		}
	}

	async function reopen() {
		try {
			chat.session = (
				await postJson<{ session: SessionInfo }>(`/api/sessions/${chat.id}/reopen`)
			).session;
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'This chat could not be reopened.';
		}
	}

	async function otherScene() {
		changing = true;
		error = null;
		try {
			const result = await postJson<{ session: SessionInfo; turn_id: string }>(
				`/api/sessions/${chat.id}/scenario`
			);
			chat.session = result.session;
			pinned = true;
			void chat.follow(result.turn_id);
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'The scene could not be changed.';
		} finally {
			changing = false;
		}
	}

	function heard(text: string, report?: ToneReport | null) {
		// Speech recognition makes mistakes, so the learner sees the words before they are sent.
		draft = draft ? `${draft} ${text}` : text;
		tones = report ?? null;
		composer?.focus({ preventScroll: true });
	}
</script>

<svelte:head>
	<title>{chat.session?.title || 'Chat'} · laoshi</title>
</svelte:head>

<main class="chat" bind:this={panel}>
	<header>
		<a class="btn btn-quiet btn-icon" href="/chat" aria-label="All chats">
			<Icon name="arrow-left" size={21} />
		</a>
		<h1>{chat.session?.title || name}</h1>
		{#if voice}
			<a class="btn btn-quiet btn-icon" href={`/voice?chat=${chat.id}`} aria-label={`Talk with ${name}`}>
				<Icon name="headphones" size={21} />
			</a>
		{/if}
	</header>
	{#if scenario}
		<div class="scene">
			<p><strong>{scenario.setting}</strong> You are the {scenario.user_role}.</p>
			<button
				class="btn btn-quiet btn-sm"
				type="button"
				disabled={changing || chat.busy || ended}
				onclick={otherScene}>{changing ? 'Changing' : 'Another scene'}</button
			>
		</div>
	{/if}

	<div class="transcript" bind:this={scroller} {onscroll} {onpaste} role="log" aria-label="Messages">
		{#if chat.hasMore}
			<button class="btn btn-quiet btn-sm earlier" type="button" onclick={earlier}>
				Earlier messages
			</button>
		{/if}
		{#if openError}
			<div class="empty-state">
				<strong>This chat could not be opened</strong>
				<p>{openError}</p>
				<button class="btn btn-primary" type="button" onclick={() => open(chat)}>Try again</button>
			</div>
		{:else if chat.loading && !chat.messages.length}
			<div class="waiting"><span class="spinner"></span></div>
		{:else if empty}
			<p class="opening">Say anything, in Chinese, English or both. You start.</p>
		{/if}

		{#each chat.messages as message (message.id)}
			<Bubble {message} />
		{/each}
		{#if chat.outgoing}
			<p class="outgoing">{chat.outgoing.text || 'Sending your picture'}</p>
		{/if}
		{#if chat.busy}
			<p class="writing muted small" role="status">
				{chat.searching ? `${name} is looking it up` : `${name} is writing`}
				<i></i><i></i><i></i>
			</p>
		{/if}
		{#if chat.failure}
			<div class="error-box" role="alert">
				{chat.failure.detail}
				{#if chat.failure.retry}
					<button class="btn btn-quiet btn-sm" type="button" onclick={() => chat.again()}>
						Try again
					</button>
				{/if}
				{#if chat.failure.code === 'daily_budget'}
					<a class="btn btn-quiet btn-sm" href="/revise">Practise without AI</a>
				{/if}
			</div>
		{/if}
	</div>

	<footer>
		{#if error}<p class="error-box" role="alert">{error}</p>{/if}
		{#if tones}
			<div class="tones">
				<ToneFeedback report={tones} compact />
				<button class="btn btn-quiet btn-sm" type="button" onclick={() => (tones = null)}>Hide</button>
			</div>
		{/if}
		{#if ended}
			<button class="btn btn-primary btn-block" type="button" onclick={reopen}>Continue this chat</button>
		{:else if !openError}
			{#if attachments.length}
				<ul class="attachments">
					{#each attachments as image (image.id)}
						<li>
							<img src={image.preview} alt="To be sent" />
							<button type="button" disabled={chat.queued} aria-label="Remove picture" onclick={() => detach(image)}>
								<Icon name="x" size={16} />
							</button>
						</li>
					{/each}
				</ul>
			{/if}
			<form
				onsubmit={(event) => {
					event.preventDefault();
					void send();
				}}
			>
				<input
					bind:this={picker}
					type="file"
					accept="image/*"
					multiple
					hidden
					onchange={(event) => attach(event.currentTarget.files ?? [])}
				/>
				<button
					class="btn btn-quiet btn-icon"
					type="button"
					aria-label="Add a picture"
					disabled={chat.queued || uploading || attachments.length >= MAX_IMAGES}
					onclick={() => picker?.click()}
				>
					{#if uploading}<span class="spinner"></span>{:else}<Icon name="image" size={21} />{/if}
				</button>
				<label class="sr-only" for="message">Message {name}</label>
				<textarea
					id="message"
					class="input"
					rows="1"
					maxlength="4000"
					placeholder={chat.busy ? 'Queue message' : 'Message'}
					readonly={chat.queued}
					bind:this={composer}
					bind:value={draft}
					{onkeydown}
					{onpaste}
				></textarea>
				{#if chat.queued}
					<button class="btn btn-quiet" type="button" aria-label="Cancel queue" onclick={() => (chat.queued = false)}>
						Cancel
					</button>
				{:else}
					<button
						class="btn btn-primary"
						class:btn-icon={!chat.busy}
						type="submit"
						aria-label={chat.busy ? 'Queue message' : 'Send'}
						disabled={!sendable}
					>
						{#if chat.busy}Queue{:else}<Icon name="send" size={20} />{/if}
					</button>
				{/if}
			</form>
			{#if chat.queued}<p class="small muted" role="status">Queued until {name} finishes replying.</p>{/if}
			{#if !sync.online}
				<p class="small muted">You are offline. Your words stay here until you can send them.</p>
			{:else if voice}
				<VoiceRecorder disabled={chat.busy} ontext={heard} />
			{/if}
		{/if}
	</footer>
</main>

<style>
	.chat {
		display: grid;
		grid-template-rows: auto auto minmax(0, 1fr) auto;
		position: fixed;
		inset: 0 0 auto;
		grid-template-columns: minmax(0, 1fr);
		overflow: clip;
		height: 100dvh;
		width: min(820px, 100%);
		margin: 0 auto;
	}

	header {
		display: flex;
		align-items: center;
		gap: 6px;
		padding: calc(6px + var(--safe-top)) 8px 6px;
		border-bottom: 1px solid var(--line);
	}

	h1 {
		flex: 1;
		overflow: hidden;
		font-family: var(--font-body);
		font-size: 1.05rem;
		letter-spacing: 0;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.scene {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 10px;
		padding: 6px var(--gutter);
		background: var(--jade-wash);
		font-size: var(--text-sm);
	}

	.transcript {
		grid-row: 3;
		grid-template-columns: minmax(0, 1fr);
		overflow-x: hidden;
		display: grid;
		align-content: start;
		gap: 12px;
		padding: 16px var(--gutter);
		overflow-y: auto;
		overscroll-behavior: contain;
	}

	.earlier {
		justify-self: center;
	}

	.waiting {
		display: grid;
		place-items: center;
		min-height: 30dvh;
	}

	.opening {
		padding: 18vh 0 0;
		text-align: center;
		font-size: 1.15rem;
	}

	.outgoing {
		justify-self: end;
		max-width: 88%;
		padding: 9px 15px;
		border-radius: 18px 18px 5px 18px;
		background: var(--jade-wash);
		font-size: 1.1rem;
		opacity: 0.65;
		white-space: pre-wrap;
		overflow-wrap: anywhere;
	}

	.writing i {
		display: inline-block;
		width: 5px;
		height: 5px;
		margin-left: 3px;
		border-radius: 50%;
		background: currentColor;
		animation: breathe 1.1s ease-in-out infinite;
	}

	.writing i:nth-of-type(2) {
		animation-delay: 150ms;
	}

	.writing i:nth-of-type(3) {
		animation-delay: 300ms;
	}

	@keyframes breathe {
		50% {
			opacity: 0.25;
		}
	}

	footer {
		grid-row: 4;
		display: grid;
		gap: 8px;
		padding: 8px var(--gutter) calc(10px + var(--safe-bottom));
		border-top: 1px solid var(--line);
		background: var(--paper);
	}

	form {
		display: flex;
		align-items: flex-end;
		gap: 6px;
		margin-left: -10px;
	}

	textarea.input {
		flex: 1 1 0;
		font-size: max(16px, var(--text-base));
		min-width: 0;
		field-sizing: content;
		max-height: min(34dvh, 128px);
		resize: none;
		line-height: 1.5;
	}

	.attachments {
		display: flex;
		flex-wrap: wrap;
		gap: 8px;
		margin: 0;
		padding: 0;
		list-style: none;
	}

	.attachments li {
		position: relative;
	}

	.attachments img {
		display: block;
		width: 72px;
		height: 72px;
		object-fit: cover;
		border-radius: var(--radius-sm);
	}

	.attachments button {
		position: absolute;
		top: -8px;
		right: -8px;
		display: grid;
		place-items: center;
		width: 32px;
		height: 32px;
		padding: 0;
		border: 0;
		border-radius: 50%;
		background: var(--solid);
		color: var(--on-solid);
	}

	.tones {
		display: flex;
		align-items: start;
		gap: 8px;
		max-height: 30dvh;
		overflow: auto;
	}
</style>
