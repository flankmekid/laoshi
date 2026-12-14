<script lang="ts">
	import { onMount } from 'svelte';
	import { page } from '$app/state';
	import { api, postJson, ApiError } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import { audioPlayer } from '$lib/audio.svelte';
	import { avatarState } from '$lib/avatar.svelte';
	import { wordPopup } from '$lib/wordpopup.svelte';
	import type {
		ChatScenario,
		Correction,
		EndPayload,
		Message,
		SessionInfo,
		ToneReport,
		Word
	} from '$lib/types';
	import Avatar from '$lib/components/Avatar.svelte';
	import ConfirmDialog from '$lib/components/ConfirmDialog.svelte';
	import Icon from '$lib/components/Icon.svelte';
	import TokenText from '$lib/components/TokenText.svelte';
	import Translation from '$lib/components/Translation.svelte';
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
	let confirmEnd = $state(false);
	let reopening = $state(false);
	let reopenError = $state<string | null>(null);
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
	let nextLocalMessageId = -1;

	let characterName = $derived(appState.me?.character.name || 'laoshi');
	let voiceEnabled = $derived(Boolean(appState.me?.settings.voice_enabled));
	let translationMode = $derived(appState.me?.translation_mode ?? 'off');
	let scenario = $derived(
		(session?.meta as { scenario?: ChatScenario } | undefined)?.scenario ?? null
	);
	let scenarioBusy = $state(false);
	let scenarioError = $state<string | null>(null);
	let readAloudId = $state<number | null>(null);
	let readAloudLoadingId = $state<number | null>(null);
	let readAloudErrorId = $state<number | null>(null);
	let readAloudError = $state<string | null>(null);
	let readAudioUrls = $state<Record<number, string>>({});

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
				ended = true;
				avatarState.set('neutral');
				try {
					endData = await postJson<EndPayload>(`/api/sessions/${sessionId}/end`);
				} catch {
					endData = null;
				}
			} else {
				ended = false;
				endData = null;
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
		const pending: Message = {
			id: nextLocalMessageId--,
			session_id: sessionId,
			role: 'user',
			text,
			tokens: [],
			extra: { type: 'chat_user' }
		};
		messages = [...messages, pending];
		try {
			await audioPlayer.unlock();
			const result = await postJson<{
				user_message: Message;
				assistant_message: Message;
				title?: string | null;
			}>(
				`/api/sessions/${sessionId}/messages`,
				{ text }
			);
			messages = [
				...messages.filter((message) => message.id !== pending.id),
				result.user_message,
				result.assistant_message
			];
			if (report) {
				toneByMessage = { ...toneByMessage, [result.user_message.id]: report };
			}
			if (result.title && session) {
				session = { ...session, title: result.title };
			}
			if (result.assistant_message.expression) {
				avatarState.set(result.assistant_message.expression, 9000);
			}
			if (
				result.assistant_message.audio_url &&
				appState.me?.settings.voice_enabled
			) {
				readAloudId = null;
				await audioPlayer.play(result.assistant_message.audio_url);
			}
		} catch (error) {
			messages = messages.filter((message) => message.id !== pending.id);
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
			confirmEnd = false;
		} catch (error) {
			endError = error instanceof ApiError ? error.message : 'Could not close the session.';
			confirmEnd = false;
		} finally {
			ending = false;
		}
	}

	async function reopenChat() {
		if (reopening || !ended) return;
		reopening = true;
		reopenError = null;
		try {
			const data = await postJson<{ session: SessionInfo }>(
				`/api/sessions/${sessionId}/reopen`
			);
			session = data.session;
			ended = false;
			endData = null;
			avatarState.set('neutral');
		} catch (error) {
			reopenError =
				error instanceof ApiError ? error.message : 'Could not reopen this chat.';
		} finally {
			reopening = false;
		}
	}

	async function newScenario() {
		if (scenarioBusy || ended || sending) return;
		scenarioBusy = true;
		scenarioError = null;
		try {
			const result = await postJson<{
				session: SessionInfo;
				scenario: ChatScenario;
				message?: Message | null;
				warning?: string;
			}>(`/api/sessions/${sessionId}/scenario`);
			session = result.session;
			if (result.message) {
				messages = [...messages, result.message];
				if (result.message.expression) {
					avatarState.set(result.message.expression, 9000);
				}
				if (result.message.audio_url && appState.me?.settings.voice_enabled) {
					readAloudId = null;
					await audioPlayer.unlock();
					await audioPlayer.play(result.message.audio_url);
				}
			}
			if (result.warning) scenarioError = result.warning;
		} catch (error) {
			scenarioError =
				error instanceof ApiError ? error.message : 'Could not change the scenario.';
		} finally {
			scenarioBusy = false;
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

	async function toggleReadAloud(message: Message) {
		const sameMessage = readAloudId === message.id;
		if (
			sameMessage &&
			(audioPlayer.playing || readAloudLoadingId === message.id)
		) {
			audioPlayer.stop();
			readAloudId = null;
			readAloudLoadingId = null;
			return;
		}
		audioPlayer.stop();
		readAloudId = message.id;
		readAloudLoadingId = message.id;
		readAloudErrorId = null;
		readAloudError = null;
		try {
			let url = readAudioUrls[message.id] ?? '';
			if (!url) {
				const result = await postJson<{ audio_url: string }>('/api/voice/tts', {
					text: message.text
				});
				url = result.audio_url;
				readAudioUrls = { ...readAudioUrls, [message.id]: url };
			}
			if (readAloudId !== message.id) return;
			await audioPlayer.unlock();
			const ok = await audioPlayer.play(url);
			if (!ok) {
				readAloudErrorId = message.id;
				readAloudError = audioPlayer.error ?? 'Audio could not be played.';
			}
		} catch (error) {
			if (readAloudId !== message.id) return;
			readAloudErrorId = message.id;
			readAloudError =
				error instanceof ApiError ? error.message : 'Audio could not be played.';
		} finally {
			if (readAloudLoadingId === message.id) readAloudLoadingId = null;
		}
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
	<title
		>{session?.title || session?.topic
			? `${session?.title || session?.topic} · `
			: ''}Chat with {characterName} · laoshi</title
	>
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
					<span class="who-line">
						<span class="who-topic">{session?.title || session?.topic || 'study chat'}</span>
						{#if ended}<span class="ended-label">Ended</span>{/if}
					</span>
				</div>
			</div>
			{#if ended}
				<button class="btn btn-primary btn-sm" type="button" onclick={reopenChat} disabled={reopening}>
					{reopening ? 'Opening…' : 'Continue'}
				</button>
			{:else}
				<button
					class="btn btn-quiet btn-sm end-btn"
					type="button"
					onclick={() => (confirmEnd = true)}
					disabled={ending}
				>
					{ending ? 'Closing…' : 'End'}
				</button>
			{/if}
		</header>

		{#if scenario}
			<div class="scenario-banner" role="status">
				<div class="scenario-copy">
					<span class="scenario-label">Scenario</span>
					<span class="scenario-text">
						<strong>{scenario.setting}</strong> · you are the {scenario.user_role}
					</span>
				</div>
				<button
					class="btn btn-quiet btn-sm scenario-btn"
					type="button"
					onclick={newScenario}
					disabled={scenarioBusy || ended || sending}
				>
					{scenarioBusy ? 'Changing…' : 'New scenario'}
				</button>
			</div>
		{/if}
		{#if scenarioError}
			<p class="error-box scenario-error" role="alert">{scenarioError}</p>
		{/if}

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
							<Translation translation={message.translation} mode={translationMode} />
							<div class="bubble-tools">
								<button
									type="button"
									class="audio-btn"
									class:audio-error={readAloudErrorId === message.id}
									onclick={() => toggleReadAloud(message)}
									aria-label="Read laoshi's reply aloud"
									title={readAloudErrorId === message.id ? readAloudError : undefined}
								>
									{#if readAloudLoadingId === message.id}
										<span class="audio-spinner spinner" aria-hidden="true"></span> Loading…
									{:else if readAloudErrorId === message.id}
										<Icon name="alert" size={16} /> Audio failed
									{:else if readAloudId === message.id && audioPlayer.playing}
										<Icon name="pause" size={16} /> Stop
									{:else}
										<Icon name="volume" size={16} /> Listen
									{/if}
								</button>
							</div>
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

		{#if ended}
			<footer class="ended-panel">
				<div class="ended-copy">
					<p class="page-kicker">Ended</p>
					<p class="ended-note">This chat is saved. Continue to keep talking.</p>
					{#if reopenError}<p class="error-box" role="alert">{reopenError}</p>{/if}
				</div>
				{#if endData}
					<details class="end-details">
						<summary>What you learned</summary>
						<div class="end-details-body">
							{#if endData.summary}<p class="summary">{endData.summary}</p>{/if}
							{#if endData.warning}<p class="notice">{endData.warning}</p>{/if}
							<div class="section-heading">
								<h3 class="section-title end-title">New words you met</h3>
								{#if endData.new_words.length}
									<button
										class="btn btn-primary btn-sm"
										type="button"
										onclick={addAll}
										disabled={addingAll || addedAll}
									>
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
							{#if addError}<p class="error-box" role="alert">{addError}</p>{/if}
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
							<h3 class="section-title end-title">Mistakes to keep in mind</h3>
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
						</div>
					</details>
				{/if}
				<button class="btn btn-primary" type="button" onclick={reopenChat} disabled={reopening}>
					{reopening ? 'Opening…' : 'Continue'}
				</button>
			</footer>
		{:else}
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
		{/if}
	</main>
{/if}

{#if confirmEnd}
	<ConfirmDialog
		title="End this chat?"
		message="laoshi will save what you learned."
		confirmLabel="Confirm"
		cancelLabel="Cancel"
		busy={ending}
		onconfirm={endChat}
		oncancel={() => (confirmEnd = false)}
	/>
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

	.who-line {
		display: flex;
		align-items: center;
		gap: 8px;
		min-width: 0;
	}

	.ended-label {
		flex: 0 0 auto;
		padding: 2px 8px;
		border: 1px solid var(--line-strong);
		border-radius: 999px;
		background: var(--sand-wash);
		color: var(--ink-soft);
		font-size: 0.68rem;
		font-weight: 700;
		letter-spacing: 0.02em;
	}

	.end-btn {
		color: var(--cinnabar-deep);
	}

	.scenario-banner {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 12px;
		padding: 8px max(var(--gutter), calc((100% - 920px) / 2));
		border-bottom: 1px solid var(--line);
		background: var(--jade-wash);
	}

	.scenario-copy {
		display: flex;
		align-items: center;
		gap: 10px;
		min-width: 0;
		font-size: var(--text-sm);
	}

	.scenario-label {
		flex: 0 0 auto;
		padding: 2px 8px;
		border-radius: 999px;
		background: var(--jade);
		color: var(--white);
		font-size: 0.66rem;
		font-weight: 700;
		letter-spacing: 0.04em;
		text-transform: uppercase;
	}

	.scenario-text {
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
		color: var(--ink-soft);
	}

	.scenario-btn {
		flex: 0 0 auto;
	}

	.scenario-error {
		margin: 0;
		padding: 6px var(--gutter);
		border-radius: 0;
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

	.audio-btn.audio-error {
		border-color: var(--cinnabar);
		color: var(--cinnabar-deep);
	}

	.audio-spinner {
		width: 14px;
		height: 14px;
		border-width: 2px;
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

	.ended-panel {
		display: grid;
		gap: 10px;
		padding: 12px max(var(--gutter), calc((100% - 920px) / 2)) calc(12px + var(--safe-bottom));
		border-top: 1px solid var(--line);
		background: color-mix(in srgb, var(--card) 92%, transparent);
		backdrop-filter: blur(10px);
	}

	.ended-panel > .btn {
		justify-self: start;
	}

	.ended-copy {
		display: grid;
		gap: 2px;
	}

	.ended-note {
		font-size: var(--text-sm);
		color: var(--muted);
	}

	.end-details {
		border: 1px solid var(--line);
		border-radius: var(--radius-sm);
		background: color-mix(in srgb, var(--card-bright) 60%, transparent);
	}

	.end-details summary {
		padding: 10px 12px;
		font-size: var(--text-sm);
		font-weight: 700;
		cursor: pointer;
	}

	.end-details-body {
		display: grid;
		gap: 12px;
		padding: 0 12px 12px;
		max-height: 40vh;
		overflow-y: auto;
	}

	.end-title {
		font-size: var(--text-base);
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

	.summary {
		max-width: 56ch;
		font-size: 1.06rem;
		color: var(--ink-soft);
		line-height: 1.65;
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

	@media (max-width: 720px) {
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
