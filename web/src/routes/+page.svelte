<script lang="ts">
	import { onMount } from 'svelte';
	import { api, postJson, ApiError } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import { audioPlayer } from '$lib/audio.svelte';
	import { avatarState } from '$lib/avatar.svelte';
	import { hskBar } from '$lib/hskProgress';
	import type { IdleLine } from '$lib/types';
	import Avatar from '$lib/components/Avatar.svelte';
	import Icon from '$lib/components/Icon.svelte';
	import TokenText from '$lib/components/TokenText.svelte';
	import Translation from '$lib/components/Translation.svelte';
	import UserMenu from '$lib/components/UserMenu.svelte';

	let idle = $state<IdleLine | null>(null);
	let idleLoading = $state(true);
	let idleError = $state<string | null>(null);
	let stopped = false;
	let timer: ReturnType<typeof setTimeout> | null = null;
	let idleAudioId = $state<number | null>(null);
	let idleAudioLoading = $state(false);
	let idleAudioError = $state<string | null>(null);
	let idleAudioUrls = $state<Record<number, string>>({});

	let me = $derived(appState.me);
	let label = $derived(me?.estimate.label ?? 'HSK —');
	let pct = $derived(me ? Math.round(me.estimate.progress * 100) : 0);
	let nextBand = $derived(me ? me.estimate.level + 1 : null);
	let bar = $derived(hskBar(me?.estimate));
	let translationMode = $derived(me?.translation_mode ?? 'off');

	async function refreshIdle() {
		if (!idle) idleLoading = true;
		try {
			const data = await api<{ line: IdleLine }>('/api/idle-lines/next');
			if (stopped) return;
			if (idle && idle.id !== data.line.id) {
				audioPlayer.stop();
				idleAudioId = null;
				idleAudioLoading = false;
				idleAudioError = null;
			}
			idle = data.line;
			idleError = null;
			avatarState.set(data.line.expression, 6000);
		} catch (error) {
			if (!stopped) {
				idleError = error instanceof Error ? error.message : 'Idle line unavailable.';
			}
		} finally {
			idleLoading = false;
		}
	}

	function schedule() {
		if (stopped) return;
		const delay = 20000 + Math.random() * 20000;
		timer = setTimeout(async () => {
			await refreshIdle();
			schedule();
		}, delay);
	}

	async function toggleIdleAudio() {
		if (!idle) return;
		const same = idleAudioId === idle.id;
		if (same && (audioPlayer.playing || idleAudioLoading)) {
			audioPlayer.stop();
			idleAudioId = null;
			idleAudioLoading = false;
			return;
		}
		audioPlayer.stop();
		idleAudioId = idle.id;
		idleAudioError = null;
		idleAudioLoading = true;
		try {
			let url = idleAudioUrls[idle.id] || idle.audio_url || '';
			if (!url) {
				const result = await postJson<{ audio_url: string }>('/api/voice/tts', {
					text: idle.text
				});
				url = result.audio_url;
				idleAudioUrls = { ...idleAudioUrls, [idle.id]: url };
			}
			if (idleAudioId !== idle.id) return;
			await audioPlayer.unlock();
			const ok = await audioPlayer.play(url);
			if (!ok) {
				idleAudioError = audioPlayer.error ?? 'Audio could not be played.';
			}
		} catch (error) {
			if (idleAudioId !== idle.id) return;
			idleAudioError =
				error instanceof ApiError ? error.message : 'Audio could not be played.';
		} finally {
			if (idleAudioId === idle.id) idleAudioLoading = false;
		}
	}

	onMount(() => {
		void appState.load();
		void refreshIdle();
		schedule();
		return () => {
			stopped = true;
			if (timer) clearTimeout(timer);
			avatarState.set('neutral');
			audioPlayer.stop();
		};
	});
</script>

<svelte:head>
	<title>laoshi · 老师</title>
</svelte:head>

<main class="home">
	<div class="watermark" aria-hidden="true">学</div>

	<header class="home-top">
		<UserMenu />
		<a
			class="hsk"
			href="/study"
			aria-label={`${label}, ${bar?.label ?? 'no progress yet'} in the next band`}
			title={bar?.label ?? 'No progress yet'}
		>
			<span class="hsk-label">{label}</span>
			<span class="hsk-meter">
				<span class="hsk-track" aria-hidden="true">
					<span class="hsk-fill hsk-known" style={`width: ${bar?.knownWidth ?? 0}%`}></span>
					<span class="hsk-fill hsk-learning" style={`width: ${bar?.learningWidth ?? 0}%`}></span>
				</span>
				<span class="hsk-pct">{pct}%</span>
			</span>
			<span class="hsk-counts">{bar?.label ?? 'No progress yet'}</span>
			<span class="hsk-note">{nextBand && nextBand <= 7 ? 'to the next band' : 'top band'}</span>
		</a>
	</header>

	<section class="stage" aria-label="Your tutor">
		<div class="speech-row">
			<div class="bubble" aria-live="polite">
				{#if idle}
					<TokenText tokens={idle.tokens} source="chat" />
					{#key idle.id}
						<Translation translation={idle.translation} mode={translationMode} />
					{/key}
					<button
						class="bubble-audio"
						class:audio-error={Boolean(idleAudioError)}
						type="button"
						onclick={toggleIdleAudio}
						aria-label="Hear laoshi say this"
						title={idleAudioError ?? undefined}
					>
						{#if idleAudioLoading}
							<span class="idle-spinner spinner" aria-hidden="true"></span> Loading…
						{:else if idleAudioError}
							<Icon name="alert" size={15} /> Audio failed
						{:else if audioPlayer.playing && idleAudioId === idle.id}
							<Icon name="pause" size={15} /> Stop
						{:else}
							<Icon name="volume" size={15} /> Listen
						{/if}
					</button>
				{:else if idleLoading}
					<span class="skeleton bubble-skeleton" aria-hidden="true"></span>
				{:else}
					<p>Hi. I'm laoshi. Shall we study a few words?</p>
				{/if}
			</div>
			<span class="bubble-tail" aria-hidden="true"></span>
		</div>

		<a class="avatar-link" href="/chat" aria-label="Open the chat entry screen">
			<Avatar />
		</a>

		<p class="tap-hint">Tap laoshi to choose what to study</p>
		{#if idleError && !idle}
			<p class="idle-note" role="status" title={idleError}>Idle lines are unavailable right now.</p>
		{/if}
	</section>
</main>

<style>
	.home {
		position: relative;
		flex: 1;
		overflow: hidden;
		display: flex;
		flex-direction: column;
		width: 100%;
		padding: 0 var(--gutter);
	}

	.watermark {
		position: absolute;
		z-index: 0;
		top: 8%;
		left: 4%;
		font-family: var(--font-cjk-display);
		font-size: clamp(230px, 37vw, 520px);
		line-height: 1;
		color: color-mix(in srgb, var(--cinnabar) 7%, transparent);
		pointer-events: none;
		user-select: none;
	}

	.home-top {
		position: relative;
		z-index: 3;
		display: flex;
		align-items: flex-start;
		justify-content: space-between;
		gap: 16px;
		width: 100%;
		padding-top: calc(14px + var(--safe-top));
	}

	.hsk {
		display: grid;
		justify-items: end;
		gap: 4px;
		min-width: 146px;
		color: var(--ink);
		text-decoration: none;
	}
	.hsk:hover .hsk-label {
		color: var(--cinnabar);
	}

	.hsk-label {
		font-family: var(--font-display);
		font-size: clamp(1.06rem, 1.6vw, 1.35rem);
		font-weight: 600;
		letter-spacing: -0.01em;
		transition: color 140ms ease;
	}

	.hsk-meter {
		display: flex;
		align-items: center;
		gap: 8px;
	}

	.hsk-track {
		display: flex;
		width: 96px;
		height: 5px;
		border-radius: 999px;
		background: color-mix(in srgb, var(--ink) 14%, transparent);
		overflow: hidden;
	}

	.hsk-fill {
		display: block;
		flex: 0 0 auto;
		height: 100%;
		background: var(--jade);
		transition: width 500ms ease;
	}

	.hsk-learning {
		background: var(--jade);
		opacity: 0.38;
	}

	.hsk-pct {
		font-size: var(--text-sm);
		font-weight: 700;
		color: var(--jade-deep);
		font-variant-numeric: tabular-nums;
	}

	.hsk-counts {
		font-size: 0.68rem;
		font-weight: 600;
		color: var(--muted);
		font-variant-numeric: tabular-nums;
	}

	.hsk-note {
		font-size: 0.7rem;
		color: var(--muted);
	}

	.stage {
		position: relative;
		z-index: 2;
		flex: 1;
		display: grid;
		justify-items: center;
		align-content: end;
		gap: 6px;
		width: min(640px, 100%);
		margin: 0 auto;
		padding-top: 8px;
	}

	.speech-row {
		position: relative;
		z-index: 2;
		display: flex;
		justify-content: flex-start;
		width: 100%;
		padding-left: clamp(0px, 6vw, 54px);
		margin-bottom: 2px;
	}

	.bubble {
		position: relative;
		width: min(360px, 74vw);
		max-width: 100%;
		padding: 15px 18px 16px;
		background: var(--card-bright);
		border: 1px solid var(--line);
		border-radius: var(--radius-lg);
		box-shadow: var(--shadow);
		font-size: 1.02rem;
		animation: rise-in 360ms ease both;
	}

	.bubble p {
		line-height: 1.55;
	}

	.bubble-skeleton {
		display: block;
		width: 86%;
		height: 44px;
	}

	.bubble-tail {
		position: absolute;
		z-index: 1;
		left: clamp(68px, 16vw, 150px);
		bottom: -7px;
		width: 18px;
		height: 18px;
		background: var(--card-bright);
		border-right: 1px solid var(--line);
		border-bottom: 1px solid var(--line);
		transform: rotate(45deg);
		border-bottom-right-radius: 4px;
	}

	.bubble-audio {
		display: inline-flex;
		align-items: center;
		gap: 6px;
		margin-top: 8px;
		min-height: 44px;
		padding: 0 10px;
		border: 1px solid var(--line);
		border-radius: 999px;
		background: transparent;
		color: var(--jade-deep);
		font-size: var(--text-xs);
		font-weight: 700;
	}

	.bubble-audio:hover {
		background: var(--jade-wash);
	}

	.bubble-audio.audio-error {
		border-color: var(--cinnabar);
		color: var(--cinnabar-deep);
	}

	.idle-spinner {
		width: 14px;
		height: 14px;
		border-width: 2px;
	}

	.avatar-link {
		display: block;
		width: clamp(230px, min(72vw, 43vh), 420px);
		border-radius: var(--radius-lg);
		text-decoration: none;
		-webkit-tap-highlight-color: transparent;
	}

	.avatar-link:focus-visible {
		outline-offset: 6px;
	}

	.tap-hint {
		margin: 0 0 8px;
		font-size: var(--text-xs);
		letter-spacing: 0.01em;
		color: var(--muted);
		text-align: center;
	}

	.idle-note {
		margin: -4px 0 8px;
		font-size: 0.72rem;
		color: var(--muted);
	}

	@media (max-width: 640px) {
		.speech-row {
			padding-left: 0;
			justify-content: center;
		}

		.bubble-tail {
			left: 50%;
			margin-left: -9px;
		}

		.hsk-note {
			display: none;
		}

		.hsk {
			min-width: 112px;
		}

		.hsk-track {
			width: 70px;
		}
	}

	@media (max-height: 700px) {
		.avatar-link {
			width: clamp(190px, min(64vw, 39vh), 380px);
		}

		.tap-hint {
			display: none;
		}
	}
</style>
