import { fetchAudioBlob, postJson } from './api';
import { sync } from './offline/sync.svelte';

// 0.1s of silence, used once per page to unlock HTMLAudioElement playback on iOS.
const SILENT_WAV =
	'data:audio/wav;base64,UklGRsQAAABXQVZFZm10IBAAAAABAAEAQB8AAIA+AAACABAAZGF0YaAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA';

/** Address of the recording for a text. Known addresses also work offline. */
export async function speechUrl(text: string): Promise<string> {
	const key = `speech:${text}`;
	const known = await sync.recall<string>(key);
	if (known) return known;
	const { audio_url } = await postJson<{ audio_url: string }>('/api/voice/tts', { text });
	await sync.remember(key, audio_url);
	return audio_url;
}

class AudioPlayer {
	playing = $state(false);
	loading = $state(false);
	error = $state<string | null>(null);
	currentUrl = $state<string | null>(null);

	private audio: HTMLAudioElement | null = null;
	private context: AudioContext | null = null;
	private analyser: AnalyserNode | null = null;
	private data: Uint8Array<ArrayBuffer> | null = null;
	private objectUrl: string | null = null;
	private playId = 0;

	private ensureAudio(): HTMLAudioElement | null {
		if (typeof window === 'undefined') return null;
		if (!this.audio) {
			this.audio = new Audio();
			this.audio.preload = 'auto';
			this.audio.addEventListener('ended', () => {
				this.playing = false;
				this.currentUrl = null;
			});
			this.audio.addEventListener('error', () => {
				this.playing = false;
				this.error = 'Audio could not be played.';
			});
		}
		return this.audio;
	}

	private ensureContext(): void {
		if (typeof window === 'undefined') return;
		if (!this.context) {
			const Ctor =
				window.AudioContext ??
				(window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
			if (!Ctor) return;
			this.context = new Ctor();
		}
		const audio = this.ensureAudio();
		if (audio && this.context && !this.analyser) {
			try {
				const source = this.context.createMediaElementSource(audio);
				this.analyser = this.context.createAnalyser();
				this.analyser.fftSize = 1024;
				this.analyser.smoothingTimeConstant = 0.65;
				source.connect(this.analyser);
				this.analyser.connect(this.context.destination);
				this.data = new Uint8Array(new ArrayBuffer(this.analyser.fftSize));
			} catch {
				// The element is already connected to a context; keep using it.
			}
		}
	}

	/** Call from a pointerdown/click handler so later async playback is allowed. */
	async unlock(): Promise<void> {
		if (typeof window === 'undefined') return;
		const audio = this.ensureAudio();
		if (!audio) return;
		this.ensureContext();
		try {
			if (this.context?.state === 'suspended') await this.context.resume();
		} catch {
			// Ignore: the browser will surface a play error if it still blocks us.
		}
		if (!this.playing && audio.dataset.unlocked !== '1') {
			try {
				audio.dataset.unlocked = '1';
				audio.src = SILENT_WAV;
				await audio.play();
				audio.pause();
				audio.removeAttribute('src');
			} catch {
				// Not fatal; the visible play button still works after a direct gesture.
			}
		}
	}

	async play(url: string): Promise<boolean> {
		this.error = null;
		this.loading = true;
		const id = ++this.playId;
		// A new clip replaces the one that is playing now.
		this.audio?.pause();
		this.playing = false;
		this.currentUrl = null;
		try {
			const blob = (await sync.savedAudio(url)) ?? (await fetchAudioBlob(url));
			const objectUrl = URL.createObjectURL(blob);
			if (id !== this.playId) {
				URL.revokeObjectURL(objectUrl);
				return false;
			}
			const audio = this.ensureAudio();
			if (!audio) return false;
			this.ensureContext();
			try {
				await this.context?.resume();
			} catch {
				// Keep going; play() will report a real error.
			}
			if (this.objectUrl) URL.revokeObjectURL(this.objectUrl);
			this.objectUrl = objectUrl;
			this.currentUrl = url;
			audio.src = objectUrl;
			audio.currentTime = 0;
			await audio.play();
			this.playing = true;
			return true;
		} catch (error) {
			this.error = error instanceof Error ? error.message : 'Audio could not be played.';
			this.playing = false;
			return false;
		} finally {
			if (id === this.playId) this.loading = false;
		}
	}

	/** Say a word or sentence. Returns false with `error` set when it cannot be heard. */
	async say(text: string): Promise<boolean> {
		try {
			return await this.play(await speechUrl(text));
		} catch (error) {
			this.error = error instanceof Error ? error.message : 'Voice is not available right now.';
			return false;
		}
	}

	stop(): void {
		this.playId += 1;
		this.loading = false;
		this.audio?.pause();
		this.playing = false;
		this.currentUrl = null;
	}

	/** Current RMS amplitude of the playing audio (0..~0.5), for lip sync. */
	amplitude(): number {
		if (!this.analyser || !this.data || !this.playing) return 0;
		this.analyser.getByteTimeDomainData(this.data);
		let sum = 0;
		for (let i = 0; i < this.data.length; i += 1) {
			const value = (this.data[i] - 128) / 128;
			sum += value * value;
		}
		return Math.sqrt(sum / this.data.length);
	}
}

export const audioPlayer = new AudioPlayer();
