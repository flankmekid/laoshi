<script lang="ts">
	import { onMount } from 'svelte';
	import { page } from '$app/state';
	import { postJson } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import { audioPlayer } from '$lib/audio.svelte';
	import { avatarState } from '$lib/avatar.svelte';
	import { Conversation } from '$lib/chat/conversation.svelte';
	import { sync } from '$lib/offline/sync.svelte';
	import type { Message, ToneReport } from '$lib/types';
	import type { Activity } from '$lib/yue/pose';
	import Icon from '$lib/components/Icon.svelte';
	import Scene from '$lib/components/Scene.svelte';
	import SpeechBubble from '$lib/components/SpeechBubble.svelte';
	import ToneFeedback from '$lib/components/ToneFeedback.svelte';
	import VoiceRecorder from '$lib/components/VoiceRecorder.svelte';

	const chat = new Conversation(page.url.searchParams.get('chat') ?? crypto.randomUUID());

	let heard = $state<{ text: string; tones: ToneReport | null } | null>(null);
	let showTones = $state(false);
	let spoken = $state.raw<Message | null>(null);
	let error = $state<string | null>(null);
	let listening = $state(false);
	/** A newer value ends the speech that is playing. */
	let speech = 0;

	let name = $derived(appState.me?.character.name ?? 'laoshi');
	let enabled = $derived(Boolean(appState.me?.settings.voice_enabled));
	let shown = $derived(
		spoken ?? chat.messages.findLast((message) => message.role === 'assistant') ?? null
	);
	let activity = $derived<Activity>(
		listening ? 'listening' : chat.busy && !chat.replied.length ? 'thinking' : 'talking'
	);

	function interrupt() {
		speech += 1;
		audioPlayer.stop();
	}

	// Starting to talk silences her, so you can interrupt.
	$effect(() => {
		if (listening) interrupt();
	});

	async function speak(messages: Message[]) {
		interrupt();
		const mine = speech;
		for (const message of messages) {
			spoken = message;
			avatarState.set(message.expression ?? 'neutral', 20_000);
			try {
				const { audio_url } = await postJson<{ audio_url: string }>(
					`/api/messages/${message.id}/audio`
				);
				if (mine !== speech) return;
				if (!(await audioPlayer.play(audio_url))) error = audioPlayer.error;
			} catch (cause) {
				error = cause instanceof Error ? cause.message : 'The reply could not be spoken.';
				return;
			}
			while (audioPlayer.playing && mine === speech) {
				await new Promise((resolve) => setTimeout(resolve, 80));
			}
			if (mine !== speech) return;
		}
	}

	async function answer(text: string, tones?: ToneReport | null) {
		error = null;
		heard = { text, tones: tones ?? null };
		chat.replied = [];
		spoken = null;
		await chat.send(text);
		if (chat.replied.length) await speak(chat.replied);
	}

	onMount(() => {
		if (page.url.searchParams.has('chat')) {
			chat.load().catch((cause) => {
				error = cause instanceof Error ? cause.message : 'This chat could not be opened.';
			});
		}
		return () => {
			interrupt();
			chat.close();
			avatarState.set('neutral');
		};
	});
</script>

<svelte:head>
	<title>Speak · laoshi</title>
</svelte:head>

<a class="leave btn btn-ghost btn-icon" href={chat.session ? `/chat/session/${chat.id}` : '/chat'}
	aria-label={chat.session ? 'Read this chat' : 'Leave'}>
	<Icon name={chat.session ? 'chat' : 'x'} size={21} />
</a>

<Scene {activity}>
	{#snippet talk()}
		{#if shown}
			<SpeechBubble tokens={shown.tokens} translation={shown.translation} sessionId={chat.id}>
				<button
					class="btn btn-quiet btn-sm"
					type="button"
					onclick={() => (audioPlayer.playing ? interrupt() : speak([shown]))}
				>
					{audioPlayer.playing ? 'Stop' : 'Say it again'}
				</button>
			</SpeechBubble>
		{/if}
	{/snippet}
	{#snippet below()}
		<div class="controls">
			{#if heard}
				<p>
					<span class="small muted">You said</span>
					{heard.text}
					{#if heard.tones}
						<button class="btn btn-quiet btn-sm" type="button" onclick={() => (showTones = !showTones)}>
							{showTones ? 'Hide tones' : 'Tones'}
						</button>
					{/if}
				</p>
				{#if showTones && heard.tones}
					<div class="tones"><ToneFeedback report={heard.tones} compact /></div>
				{/if}
			{/if}
			{#if error || chat.failure}
				<div class="error-box" role="alert">
					{error ?? chat.failure?.detail}
					{#if chat.failure?.retry}
						<button class="btn btn-quiet btn-sm" type="button" onclick={() => chat.again()}>
							Try again
						</button>
					{/if}
				</div>
			{/if}
			{#if !enabled}
				<p>Voice is off. <a href="/customize">Turn it on in Customize</a> to talk with {name}.</p>
			{:else if !sync.online}
				<p>Talking needs a connection. <a href="/revise">Review</a> works without one.</p>
			{:else}
				<VoiceRecorder disabled={chat.busy} bind:recording={listening} ontext={answer} />
			{/if}
		</div>
	{/snippet}
</Scene>

<style>
	.leave {
		position: fixed;
		z-index: 5;
		top: calc(12px + var(--safe-top));
		left: 12px;
		border-radius: 50%;
		background: var(--card-bright);
	}

	.controls {
		display: grid;
		justify-items: center;
		gap: 8px;
		margin-bottom: var(--safe-bottom);
		padding: 14px 16px;
		border-radius: var(--radius-lg);
		border: 1px solid var(--line);
		background: var(--card-bright);
		text-align: center;
	}

	.tones {
		max-width: 100%;
		max-height: 26dvh;
		overflow: auto;
	}

	@media (orientation: portrait) {
		:global(.talk) {
			margin-top: calc(52px + var(--safe-top));
		}
	}
</style>
