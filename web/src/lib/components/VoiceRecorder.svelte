<script lang="ts">
	import { onDestroy } from 'svelte';
	import { api, ApiError } from '$lib/api';
	import { audioPlayer } from '$lib/audio.svelte';
	import type { ToneReport } from '$lib/types';
	import Icon from './Icon.svelte';

	let {
		disabled = false,
		ontext
	}: {
		disabled?: boolean;
		ontext: (text: string, tones?: ToneReport | null) => Promise<void> | void;
	} = $props();

	let recording = $state(false);
	let starting = $state(false);
	let transcribing = $state(false);
	let error = $state<string | null>(null);
	let status = $state('');
	let pressed = false;
	let recorder: MediaRecorder | null = null;
	let chunks: Blob[] = [];
	let stream: MediaStream | null = null;
	let releaseHandler: (() => void) | null = null;

	function supported(): boolean {
		return (
			typeof window !== 'undefined' &&
			typeof MediaRecorder !== 'undefined' &&
			Boolean(navigator.mediaDevices?.getUserMedia)
		);
	}

	function pickMime(): string {
		const candidates = ['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4', 'audio/ogg;codecs=opus'];
		return candidates.find((type) => MediaRecorder.isTypeSupported(type)) ?? '';
	}

	function stopTracks() {
		stream?.getTracks().forEach((track) => track.stop());
		stream = null;
	}

	function removeRelease() {
		if (releaseHandler) {
			window.removeEventListener('pointerup', releaseHandler);
			window.removeEventListener('pointercancel', releaseHandler);
			releaseHandler = null;
		}
	}

	async function start() {
		if (disabled || recording || starting || transcribing) return;
		error = null;
		pressed = true;
		starting = true;
		if (!supported()) {
			error = 'Voice recording is not supported in this browser.';
			starting = false;
			pressed = false;
			return;
		}
		await audioPlayer.unlock();
		releaseHandler = () => {
			removeRelease();
			stop();
		};
		window.addEventListener('pointerup', releaseHandler);
		window.addEventListener('pointercancel', releaseHandler);
		try {
			stream = await navigator.mediaDevices.getUserMedia({ audio: true });
			if (!pressed) {
				stopTracks();
				return;
			}
			chunks = [];
			const mime = pickMime();
			recorder = mime ? new MediaRecorder(stream, { mimeType: mime }) : new MediaRecorder(stream);
			recorder.ondataavailable = (event) => {
				if (event.data.size) chunks.push(event.data);
			};
			recorder.onstop = () => {
				void finish();
			};
			recorder.start();
			recording = true;
			status = 'Listening… release to send.';
		} catch {
			error = 'Microphone permission was not granted.';
			status = '';
			pressed = false;
			removeRelease();
			stopTracks();
		} finally {
			starting = false;
		}
	}

	function stop() {
		pressed = false;
		removeRelease();
		if (recorder && recording) {
			try {
				recorder.stop();
			} catch {
				recording = false;
			}
		}
	}

	async function finish() {
		recording = false;
		transcribing = true;
		status = 'Turning your voice into text…';
		stopTracks();
		try {
			if (!chunks.length) throw new Error('No audio was recorded.');
			const blob = new Blob(chunks, { type: recorder?.mimeType || 'audio/webm' });
			const form = new FormData();
			form.append('audio', blob, 'speech.webm');
			form.append('tone', 'true');
			const result = await api<{ text: string; tones?: ToneReport | null }>('/api/voice/stt', {
				method: 'POST',
				body: form
			});
			const text = (result.text ?? '').trim();
			if (!text) {
				error = "I didn't catch that. Try again.";
				status = '';
			} else {
				status = `Heard: ${text}`;
				await ontext(text, result.tones ?? null);
			}
		} catch (cause) {
			error =
				cause instanceof ApiError
					? cause.message
					: cause instanceof Error
						? cause.message
						: 'Could not transcribe that.';
			status = '';
		} finally {
			transcribing = false;
			recorder = null;
			chunks = [];
		}
	}

	function keyDown(event: KeyboardEvent) {
		if (event.code !== 'Space' && event.code !== 'Enter') return;
		event.preventDefault();
		void start();
	}

	function keyUp(event: KeyboardEvent) {
		if (event.code !== 'Space' && event.code !== 'Enter') return;
		event.preventDefault();
		stop();
	}

	onDestroy(() => {
		pressed = false;
		removeRelease();
		try {
			if (recorder && recording) recorder.stop();
		} catch {
			// ignore
		}
		stopTracks();
	});
</script>

<div class="recorder">
	<button
		class="ptt"
		class:live={recording}
		type="button"
		onpointerdown={(event) => {
			event.preventDefault();
			void start();
		}}
		onkeydown={keyDown}
		onkeyup={keyUp}
		disabled={disabled || transcribing}
		aria-label="Hold to speak"
	>
		<Icon name="mic" size={19} />
		<span>{recording ? 'Release to send' : transcribing ? 'Transcribing…' : 'Hold to speak'}</span>
	</button>
	{#if status}
		<p class="status" aria-live="polite">{status}</p>
	{/if}
	{#if error}
		<p class="error" role="alert">{error}</p>
	{/if}
</div>

<style>
	.recorder {
		display: grid;
		gap: 4px;
		justify-items: center;
	}

	.ptt {
		display: inline-flex;
		align-items: center;
		justify-content: center;
		gap: 8px;
		min-height: 46px;
		padding: 0 16px;
		border-radius: 999px;
		border: 1px solid var(--line-strong);
		background: var(--card-bright);
		color: var(--ink);
		font-size: var(--text-sm);
		font-weight: 700;
		touch-action: none;
		user-select: none;
	}

	.ptt:hover:not(:disabled) {
		border-color: var(--jade);
	}

	.ptt.live {
		background: var(--cinnabar-fill);
		border-color: var(--cinnabar-fill);
		color: var(--white);
	}

	.status,
	.error {
		font-size: 0.72rem;
		text-align: center;
	}

	.status {
		color: var(--jade-deep);
		max-width: 34ch;
	}

	.error {
		color: var(--cinnabar-deep);
		font-weight: 600;
	}
</style>
