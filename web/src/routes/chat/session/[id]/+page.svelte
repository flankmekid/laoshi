<script lang="ts">
	import { onMount } from 'svelte';
	import { page } from '$app/state';
	import { api, postJson, ApiError } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import { audioPlayer } from '$lib/audio.svelte';
	import { avatarState } from '$lib/avatar.svelte';
	import { wordPopup } from '$lib/wordpopup.svelte';
	import type {
		Correction,
		EndPayload,
		Message,
		SessionInfo,
		ToneReport,
		Word
	} from '$lib/types';
	import Avatar from '$lib/components/Avatar.svelte';
	import Icon from '$lib/components/Icon.svelte';
	import TokenText from '$lib/components/TokenText.svelte';
	import ToneFeedback from '$lib/components/ToneFeedback.svelte';
	import VoiceRecorder from '$lib/components/VoiceRecorder.svelte';

	let sessionId = $derived(page.params.id ?? '');
	let session = $state<SessionInfo | null>(null);
	let messages = $state<Message[]>([]);
	let loading = $state(true);
	let loadError = $state<string | null>(null);
	let ended = $state(false);
	let endData = $state<EndPayload | null>(null);
	let ending = $state(false);
	let endError = $state<string | null>(null);
	let addingAll = $state(false);
	let addedAll = $state(false);
	let addError = $state<string | null>(null);
	let addedCount = $state(0);
	let draft = $state('');
	let sending = $state(false);
	let sendError = $state<string | null>(null);
	let toneByMessage = $state<Record<string, ToneReport>>({});
	let scroller = $state<HTMLElement | null>(null);
	let messagesEnd = $state<HTMLElement | null>(null);

	let characterName = $derived(appState.me?.character.name || 'laoshi');
	let voiceEnabled = $derived(Boolean(appState.me?.settings.voice_enabled));

	async function fetchEnd() {
		const data = await postJson<EndPayload>(`/api/sessions/${sessionId}/end`);
		endData = data;
		ended = true;
		avatarState.set('proud', 7000);
	}

	async function load() {
		loading = true;
		loadError = null;
		try {
			const data = await api<{ session: SessionInfo; messages: Message[] }>(
				`/api/sessions/${sessionId}`
			);
			session = data.session;
			messages = data.messages;
			if (data.session.ended_at) {
				await fetchEnd();
			} else {
				avatarState.set('neutral');
			}
		} catch (error) {
			loadError = error instanceof ApiError ? error.message : 'Could not open this session.';
		} finally {
			loading = false;
		}
	}

	async function sendText(spoken?: string, report?: ToneReport | null) {
		const text = (spoken ?? draft).trim();
		if (!text || sending || ended) return;
		sending = true;
		sendError = null;
		if (spoken === undefined) draft = '';
		await audioPlayer.unlock();
		try {
			const result = await postJson<{ user_message: Message; assistant_message: Message }>(
				`/api/sessions/${sessionId}/messages`,
				{ text }
			);
			messages = [...messages, result.user_message, result.assistant_message];
			if (report) {
				toneByMessage = { ...toneByMessage, [result.user_message.id]: report };
			}
			if (result.assistant_message.expression) {
				avatarState.set(result.assistant_message.expression, 9000);
			}
			if (
				result.assistant_message.audio_url &&
				appState.me?.settings.voice_enabled
			) {
				await audioPlayer.play(result.assistant_message.audio_url);
			}
		} catch (error) {
			draft = text;
			sendError =
				error instanceof ApiError ? error.message : 'laoshi could not reply. Try again.';
		} finally {
			sending = false;
		}
	}

	function onKeydown(event: KeyboardEvent) {
		if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
			event.preventDefault();
			void sendText();
		}
	}

	async function endChat() {
		if (ending || ended) return;
		ending = true;
		endError = null;
		try {
			await fetchEnd();
			audioPlayer.stop();
		} catch (error) {
			endError = error instanceof ApiError ? error.message : 'Could not close the session.';
		} finally {
			ending = false;
		}
	}

	async function addAll() {
		if (!endData || addingAll || addedAll) return;
		const items = endData.new_words.map((word) => ({ word_id: word.id }));
		if (!items.length) return;
		addingAll = true;
		addError = null;
		try {
			const result = await postJson<{ added: number }>('/api/words/deck', {
				items,
				added_from: 'chat'
			});
			addedCount = result.added;
			addedAll = true;
		} catch (error) {
			addError = error instanceof ApiError ? error.message : 'Could not add the words.';
		} finally {
			addingAll = false;
		}
	}

	async function playMessage(message: Message) {
		if (!message.audio_url) return;
		await audioPlayer.unlock();
		if (audioPlayer.playing && audioPlayer.currentUrl === message.audio_url) {
			audioPlayer.stop();
			return;
		}
		await audioPlayer.play(message.audio_url);
	}

	function openWord(word: Word) {
		wordPopup.show(
			{
				text: word.hanzi,
				lang: 'zh',
				kind: 'word',
				word_id: word.id,
				pinyin: word.pinyin,
				meanings: word.meanings,
				hsk_band: word.hsk_band,
				known: false,
				is_new: true
			},
			'chat'
		);
	}

	function correctionsOf(message: Message): Correction[] {
		return (message.extra?.corrections as Correction[] | undefined) ?? [];
	}

	onMount(() => {
		void load();
		return () => {
			avatarState.set('neutral');
			audioPlayer.stop();
		};
	});

	$effect(() => {
		messages.length;
		if (!messagesEnd) return;
		messagesEnd.scrollIntoView({ block: 'end', behavior: 'smooth' });
	});
</script>

<svelte:head>
	<title>{session?.topic ? `${session.topic} · ` : ''}Chat with {characterName} · laoshi</title>
</svelte:head>

{#if loading}
	<main class="page">
		<div class="empty-state">
			<span class="spinner"></span>
			<strong>Opening the conversation…</strong>
		</div>
	</main>
{:else if loadError}
	<main class="page">
		<a class="back-link" href="/chat"><Icon name="arrow-left" size={18} /> Chat</a>
		<div class="empty-state">
			<strong>{loadError}</strong>
			<p>Try going back and starting a new topic.</p>
		</div>
	</main>
{:else if ended && endData}
	<main class="end-page">
		<div class="end-hero">
			<div class="end-avatar">
				<Avatar />
			</div>
			<div class="end-copy">
				<p class="page-kicker">Lesson complete</p>
				<h1 class="page-title">Good work.</h1>
				{#if endData.summary}
					<p class="summary">{endData.summary}</p>
				{/if}
				{#if endData.warning}
					<p class="notice">{endData.warning}</p>
				{/if}
			</div>
		</div>

		<section class="end-section">
			<div class="section-heading">
				<h2 class="section-title">New words you met</h2>
				{#if endData.new_words.length}
					<button class="btn btn-primary btn-sm" type="button" onclick={addAll} disabled={addingAll || addedAll}>
						{addedAll ? 'Added' : addingAll ? 'Adding…' : 'Add all to deck'}
					</button>
				{/if}
			</div>
			{#if addedAll}
				<p class="added-note" role="status">
					{addedCount > 0
						? `Added ${addedCount} word${addedCount === 1 ? '' : 's'} to your deck.`
						: 'Those words are already in your deck.'}
				</p>
			{/if}
			{#if addError}
				<p class="error-box" role="alert">{addError}</p>
			{/if}
			{#if endData.new_words.length}
				<ul class="new-words">
					{#each endData.new_words as word (word.id)}
						<li>
							<button type="button" class="new-word" onclick={() => openWord(word)}>
								<span class="new-word-hanzi cjk-display">{word.hanzi}</span>
								<span class="new-word-pinyin">{word.pinyin}</span>
								<span class="new-word-gloss">{word.meanings?.[0] ?? ''}</span>
								<span class="new-word-times">×{word.times ?? 1}</span>
							</button>
						</li>
					{/each}
				</ul>
			{:else}
				<p class="muted small">No new words this time — you stayed within what you know.</p>
			{/if}
		</section>

		<section class="end-section">
			<h2 class="section-title">Mistakes to keep in mind</h2>
			{#if endData.corrections.length}
				<ul class="corrections">
					{#each endData.corrections as correction (correction.corrected ?? correction)}
						<li class="correction">
							<span class="correction-top">
								{#if correction.original}
									<span class="was">{correction.original}</span>
									<span class="arrow" aria-hidden="true">→</span>
								{/if}
								<strong>{correction.corrected}</strong>
								{#if correction.category}<span class="chip">{correction.category}</span>{/if}
							</span>
							{#if correction.note}<span class="correction-note">{correction.note}</span>{/if}
						</li>
					{/each}
				</ul>
			{:else}
				<p class="muted small">No corrections needed. Nice control.</p>
			{/if}
		</section>

		<div class="end-actions">
			<a class="btn btn-primary" href="/">Back to home</a>
			<a class="btn btn-ghost" href="/chat/topic">Try another topic</a>
		</div>
	</main>
{:else}
	<main class="chat-page">
		<header class="chat-head">
			<a class="back-link" href="/chat" aria-label="Back to chat options">
				<Icon name="arrow-left" size={20} />
			</a>
			<div class="who">
				<div class="who-avatar"><Avatar /></div>
				<div class="who-copy">
					<span class="who-name">{characterName}</span>
					<span class="who-topic">{session?.topic ?? 'study chat'}</span>
				</div>
			</div>
			<button class="btn btn-quiet btn-sm end-btn" type="button" onclick={endChat} disabled={ending}>
				{ending ? 'Closing…' : 'End'}
			</button>
		</header>

		<section class="transcript" bind:this={scroller} aria-label="Conversation">
			{#each messages as message (message.id)}
				{#if message.role === 'user'}
					<div class="user-turn">
						<div class="msg user">
							<div class="bubble user-bubble">
								{#if message.tokens.length}
									<TokenText tokens={message.tokens} source="chat" />
								{:else}
									{message.text}
								{/if}
							</div>
						</div>
						{#if toneByMessage[message.id]}
							<ToneFeedback report={toneByMessage[message.id]} compact />
						{/if}
					</div>
				{:else}
					<div class="msg assistant">
						<div class="assistant-avatar" aria-hidden="true">老</div>
						<div class="bubble assistant-bubble">
							<TokenText tokens={message.tokens} source="chat" />
							{#if message.audio_url}
								<div class="bubble-tools">
									<button
										type="button"
										class="audio-btn"
										onclick={() => playMessage(message)}
										aria-label="Play laoshi's reply"
									>
										<Icon
											name={audioPlayer.playing && audioPlayer.currentUrl === message.audio_url
												? 'pause'
												: 'volume'}
											size={16}
										/>
										{audioPlayer.playing && audioPlayer.currentUrl === message.audio_url
											? 'Stop'
											: 'Listen'}
									</button>
								</div>
							{/if}
							{#if correctionsOf(message).length}
								<div class="inline-corrections">
									<span class="corrections-label">A small correction</span>
									{#each correctionsOf(message) as correction, index (index)}
										<div class="inline-correction">
											{#if correction.original}
												<span class="was">{correction.original}</span>
												<span class="arrow" aria-hidden="true">→</span>
											{/if}
											<strong>{correction.corrected}</strong>
											{#if correction.category}<span class="chip">{correction.category}</span>{/if}
											{#if correction.note}<span class="correction-note">{correction.note}</span>{/if}
										</div>
									{/each}
								</div>
							{/if}
						</div>
					</div>
				{/if}
			{/each}
			{#if sending}
				<div class="msg assistant">
					<div class="assistant-avatar" aria-hidden="true">老</div>
					<div class="bubble assistant-bubble thinking" role="status">
						<span class="dot"></span><span class="dot"></span><span class="dot"></span>
						<span class="sr-only">{characterName} is thinking</span>
					</div>
				</div>
			{/if}
			<div bind:this={messagesEnd}></div>
		</section>

		<footer class="composer">
			{#if sendError}
				<p class="error-box composer-error" role="alert">{sendError}</p>
			{/if}
			{#if endError}
				<p class="error-box composer-error" role="alert">{endError}</p>
			{/if}
			<form
				class="composer-row"
				onsubmit={(event) => {
					event.preventDefault();
					void sendText();
				}}
			>
				<label class="sr-only" for="chat-input">Message {characterName}</label>
				<textarea
					id="chat-input"
					class="input composer-input"
					rows="1"
					placeholder="Write in English or Chinese…"
					bind:value={draft}
					onkeydown={onKeydown}
					disabled={sending}
				></textarea>
				<button
					class="btn btn-primary send-btn"
					type="submit"
					aria-label="Send message"
					disabled={!draft.trim() || sending}
				>
					<Icon name="send" size={20} />
				</button>
			</form>
			{#if voiceEnabled}
				<div class="voice-row">
					<VoiceRecorder
						disabled={sending}
						ontext={(text, report) => sendText(text, report)}
					/>
				</div>
			{/if}
		</footer>
	</main>
{/if}

<style>
	.chat-page {
		flex: 1;
		display: flex;
		flex-direction: column;
		height: 100dvh;
		min-height: 0;
		background: color-mix(in srgb, var(--card) 34%, transparent);
	}

	.chat-head {
		display: grid;
		grid-template-columns: 48px minmax(0, 1fr) auto;
		align-items: center;
		gap: 12px;
		padding: calc(8px + var(--safe-top)) max(var(--gutter), calc((100% - 920px) / 2)) 10px;
		border-bottom: 1px solid var(--line);
		background: color-mix(in srgb, var(--paper) 86%, transparent);
		backdrop-filter: blur(10px);
	}

	.chat-head .back-link {
		margin-left: 0;
	}

	.who {
		display: flex;
		align-items: center;
		gap: 10px;
		min-width: 0;
	}

	.who-avatar {
		width: 44px;
		flex: 0 0 auto;
	}

	.who-copy {
		display: grid;
		min-width: 0;
		line-height: 1.25;
	}

	.who-name {
		font-family: var(--font-display);
		font-size: 1.15rem;
		font-weight: 600;
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	.who-topic {
		font-size: var(--text-xs);
		color: var(--muted);
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	.end-btn {
		color: var(--cinnabar-deep);
	}

	.transcript {
		flex: 1;
		min-height: 0;
		overflow-y: auto;
		display: flex;
		flex-direction: column;
		gap: 14px;
		padding: 20px max(var(--gutter), calc((100% - 920px) / 2)) 26px;
	}

	.msg {
		display: flex;
		align-items: flex-end;
		gap: 10px;
		max-width: 100%;
	}

	.msg.user {
		justify-content: flex-end;
	}

	.user-turn {
		display: flex;
		flex-direction: column;
		align-items: flex-end;
		gap: 8px;
	}

	.user-turn .msg {
		width: 100%;
	}

	.bubble {
		max-width: min(84%, 620px);
		padding: 12px 16px 13px;
		border: 1px solid var(--line);
		font-size: 1.06rem;
		box-shadow: var(--shadow-flat);
	}

	.assistant-bubble {
		background: var(--card-bright);
		border-radius: 4px var(--radius-lg) var(--radius-lg) var(--radius-lg);
	}

	.user-bubble {
		background: var(--jade);
		border-color: var(--jade-deep);
		color: var(--white);
		border-radius: var(--radius-lg) 4px var(--radius-lg) var(--radius-lg);
	}

	.user-bubble :global(.tok.is-new) {
		background: rgba(255, 255, 255, 0.15);
	}

	.assistant-avatar {
		display: grid;
		place-items: center;
		width: 32px;
		height: 32px;
		flex: 0 0 auto;
		border-radius: 50%;
		background: var(--cinnabar-fill);
		color: var(--white);
		font-family: var(--font-cjk-display);
		font-size: 0.92rem;
		opacity: 0.95;
	}

	.bubble-tools {
		display: flex;
		justify-content: flex-start;
		margin-top: 8px;
	}

	.audio-btn {
		display: inline-flex;
		align-items: center;
		gap: 6px;
		min-height: 44px;
		padding: 0 10px;
		border: 1px solid var(--line);
		border-radius: 999px;
		background: transparent;
		color: var(--jade-deep);
		font-size: var(--text-xs);
		font-weight: 700;
	}

	.audio-btn:hover {
		background: var(--jade-wash);
	}

	.inline-corrections {
		display: grid;
		gap: 6px;
		margin-top: 12px;
		padding-top: 10px;
		border-top: 1px solid var(--line);
		font-size: var(--text-sm);
	}

	.corrections-label {
		font-family: var(--font-display);
		font-style: italic;
		font-size: var(--text-sm);
		color: var(--cinnabar-deep);
	}

	.inline-correction {
		display: flex;
		flex-wrap: wrap;
		align-items: baseline;
		gap: 6px;
	}

	.was {
		text-decoration: line-through;
		text-decoration-color: var(--cinnabar);
		color: var(--muted);
	}

	.arrow {
		color: var(--muted);
	}

	.correction-note {
		flex-basis: 100%;
		font-size: var(--text-xs);
		color: var(--muted);
	}

	.thinking {
		display: inline-flex;
		align-items: center;
		gap: 5px;
		padding-top: 17px;
		padding-bottom: 17px;
	}

	.dot {
		width: 7px;
		height: 7px;
		border-radius: 50%;
		background: var(--muted);
		animation: pulse 1.1s ease-in-out infinite;
	}

	.dot:nth-child(2) {
		animation-delay: 160ms;
	}

	.dot:nth-child(3) {
		animation-delay: 320ms;
	}

	@keyframes pulse {
		0%,
		80%,
		100% {
			opacity: 0.25;
			transform: translateY(0);
		}
		40% {
			opacity: 0.9;
			transform: translateY(-3px);
		}
	}

	.composer {
		display: grid;
		gap: 8px;
		padding: 10px max(var(--gutter), calc((100% - 920px) / 2)) calc(10px + var(--safe-bottom));
		border-top: 1px solid var(--line);
		background: color-mix(in srgb, var(--card) 92%, transparent);
		backdrop-filter: blur(10px);
	}

	.composer-row {
		display: flex;
		align-items: flex-end;
		gap: 10px;
	}

	.composer-input {
		flex: 1;
		min-height: 48px;
		max-height: 160px;
		resize: none;
		line-height: 1.45;
	}

	.send-btn {
		width: 48px;
		min-height: 48px;
		padding: 0;
		flex: 0 0 auto;
	}

	.composer-error {
		margin: 0;
	}

	.voice-row {
		display: flex;
		justify-content: center;
	}

	.end-page {
		width: min(920px, 100%);
		margin: 0 auto;
		padding: calc(22px + var(--safe-top)) var(--gutter) 40px;
		display: grid;
		gap: 28px;
	}

	.end-hero {
		display: grid;
		grid-template-columns: 170px minmax(0, 1fr);
		align-items: center;
		gap: clamp(18px, 4vw, 40px);
	}

	.end-avatar {
		width: 170px;
	}

	.end-copy {
		display: grid;
		gap: 10px;
	}

	.summary {
		max-width: 56ch;
		font-size: 1.06rem;
		color: var(--ink-soft);
		line-height: 1.65;
	}

	.end-section {
		display: grid;
		gap: 14px;
		padding-top: 22px;
		border-top: 1px solid var(--line);
	}

	.section-heading {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 14px;
	}

	.added-note {
		font-size: var(--text-sm);
		color: var(--jade-deep);
		font-weight: 600;
	}

	.new-words {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(190px, 1fr));
		gap: 10px;
		margin: 0;
		padding: 0;
		list-style: none;
	}

	.new-word {
		position: relative;
		display: grid;
		gap: 2px;
		width: 100%;
		min-height: 96px;
		padding: 12px 14px;
		border: 1px solid var(--line);
		border-radius: var(--radius-sm);
		background: var(--card);
		text-align: left;
		color: var(--ink);
	}

	.new-word:hover {
		border-color: var(--cinnabar);
		background: var(--card-bright);
	}

	.new-word-hanzi {
		font-family: var(--font-cjk-display);
		font-size: 1.45rem;
		line-height: 1.15;
	}

	.new-word-pinyin {
		font-family: var(--font-display);
		font-style: italic;
		color: var(--cinnabar-deep);
	}

	.new-word-gloss {
		font-size: var(--text-xs);
		color: var(--muted);
	}

	.new-word-times {
		position: absolute;
		top: 10px;
		right: 12px;
		font-size: 0.68rem;
		color: var(--muted);
	}

	.corrections {
		display: grid;
		gap: 8px;
		margin: 0;
		padding: 0;
		list-style: none;
	}

	.correction {
		display: grid;
		gap: 4px;
		padding: 12px 14px;
		border: 1px solid var(--line);
		border-radius: var(--radius-sm);
		background: color-mix(in srgb, var(--card) 75%, transparent);
		font-size: var(--text-sm);
	}

	.correction-top {
		display: flex;
		flex-wrap: wrap;
		align-items: baseline;
		gap: 6px;
	}

	.end-actions {
		display: flex;
		flex-wrap: wrap;
		gap: 10px;
		padding-top: 4px;
	}

	@media (max-width: 720px) {
		.end-hero {
			grid-template-columns: 104px minmax(0, 1fr);
			align-items: end;
			gap: 16px;
		}

		.end-avatar {
			width: 104px;
		}

		.end-page {
			gap: 20px;
		}

		.bubble {
			max-width: 88%;
		}

		.chat-head {
			padding-left: 12px;
			padding-right: 12px;
		}

		.transcript,
		.composer {
			padding-left: var(--gutter);
			padding-right: var(--gutter);
		}
	}
</style>
