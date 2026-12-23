import { fetchAudioBlob, postJson } from './api';
import { appState } from './app.svelte';
import { sync } from './offline/sync.svelte';

// 0.1s of silence, used once per page to unlock HTMLAudioElement playback on iOS.
const SILENT_WAV =
	'data:audio/wav;base64,UklGRsQAAABXQVZFZm10IBAAAAABAAEAQB8AAIA+AAACABAAZGF0YaAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA';

/** Address of the recording for a text. Known addresses also work offline. */
export async function speechUrl(text: string, voice?: string): Promise<string> {
	const me = appState.me;
	const key = 'speech:v2:' + JSON.stringify([me?.settings.tts_provider, voice ?? me?.character.voice_id, text]);
	const known = await sync.recall<string>(key);
	if (known) return known;
	if (!voice && !sync.online) {
		const previous = await sync.recall<string>(`speech:${text}`);
		if (previous && await sync.savedAudio(previous)) return previous;
	}
	const { audio_url } = await postJson<{ audio_url: string }>('/api/voice/tts', { text, voice_id:voice });
	await sync.remember(key, audio_url);
	return audio_url;
}

class AudioPlayer {
	effects = $state(true);
	volume = $state(1);
	private speechBus: GainNode | null = null;
	private cueBus: GainNode | null = null;

	restoreEffects() {
		try {
			this.effects = localStorage.getItem('laoshi-effects') !== 'off';
			const volume = localStorage.getItem('laoshi-volume');
			if (volume !== null) this.applyVolume(Number(volume));
		} catch { /* Device storage may be disabled. */ }
	}

	private applyVolume(value: number) {
		this.volume = Number.isFinite(value) ? Math.min(1, Math.max(0, value)) : 1;
		if (this.cueBus) this.cueBus.gain.value = this.volume;
		if (this.speechBus) this.speechBus.gain.value = this.volume;
		else if (this.audio) this.audio.volume = this.volume;
	}

	setVolume(value: number) {
		this.applyVolume(value);
		try {
			localStorage.setItem('laoshi-volume', String(this.volume));
		} catch { /* Keep the preference for this session. */ }
	}

	setEffects(enabled: boolean) {
		this.effects = enabled;
		try {
			localStorage.setItem('laoshi-effects', enabled ? 'on' : 'off');
		} catch { /* Keep the preference for this session. */ }
		this.cue('tap');
	}

	cue(kind: 'tap' | 'correct' | 'retry' | 'finish' | 'coins' | 'recall' | 'reveal'
		| 'stamp' | 'perfect' | 'milestone' | 'letter') {
		this.cueBus?.disconnect();
		if (!this.effects || this.playing || this.loading) return;
		try {
			this.ensureContext();
			const ctx = this.context;
			if (!ctx) return;
			if (ctx.state === 'suspended') void ctx.resume().catch(() => {});
			// Route around the speech analyser so Yue never mouths UI sounds.
			const bus = ctx.createGain();
			bus.gain.value = this.volume;
			bus.connect(ctx.destination);
			this.cueBus = bus;
			const notes = {
				tap: [540], correct: [659, 880], retry: [392, 330],
				finish: [523, 659, 784, 1047], coins: [1047, 1319, 1568],
				recall: [587, 784], reveal: [440, 523],
				stamp: [196, 147], perfect: [659, 784, 988, 1319, 1568],
				milestone: [392, 523, 659, 784, 1047], letter: [880, 1175, 988]
			};
			const quick = kind === 'recall' || kind === 'reveal' || kind === 'stamp';
			const length = kind === 'tap' ? 0.055 : quick ? 0.11 : 0.18;
			notes[kind].forEach((frequency, index) => {
				const at = ctx.currentTime + (quick ? 0.045 : 0.095) * index;
				const tone = ctx.createOscillator();
				const envelope = ctx.createGain();
				tone.frequency.value = frequency;
				envelope.gain.setValueAtTime(0, at);
				envelope.gain.linearRampToValueAtTime(quick ? 0.033 : 0.055, at + 0.006);
				envelope.gain.exponentialRampToValueAtTime(0.0001, at + length);
				tone.connect(envelope).connect(bus);
				tone.start(at);
				tone.stop(at + length);
			});
		} catch { /* Feedback must never block an answer. */ }
	}
	/** Quiet filtered noise and a slowly varying motor for the moving scenes. */
	ambience(scene: string) {
		const cutoff:Record<string,number> = {airport:420,metro:280,window:780,passage:580,printshop:460,
			lake:640,rain:1850,courtyard:360,fireworks:360};
		if (!cutoff[scene] || !this.effects || !this.volume) return;
		try {
			this.ensureContext();
			const ctx = this.context;
			if (!ctx) return;
			const buffer = ctx.createBuffer(1, ctx.sampleRate*3, ctx.sampleRate);
			const data = buffer.getChannelData(0);
			for (let i=0;i<data.length;i++) data[i] = Math.random()*2-1;
			const wind = ctx.createBufferSource();
			wind.buffer = buffer;
			wind.loop = true;
			const filter = ctx.createBiquadFilter();
			filter.frequency.value = cutoff[scene];
			const gain = ctx.createGain();
			gain.gain.value = this.volume * (this.playing ? .012 : .042);
			wind.connect(filter).connect(gain).connect(ctx.destination);
			const motor = ctx.createOscillator();
			motor.frequency.value = scene==='metro' ? 77 : 56;
			const hum = ctx.createGain();
			hum.gain.value = scene==='metro' || scene==='airport' ? .22 : 0;
			motor.connect(hum).connect(gain);
			wind.start();
			motor.start();
			return () => { wind.stop(); motor.stop(); gain.disconnect(); };
		} catch { return; }
	}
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
			this.audio.volume = this.volume;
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
				// Apply gain after analysis so quiet playback keeps the same lip sync.
				this.speechBus = this.context.createGain();
				this.speechBus.gain.value = this.volume;
				this.analyser.connect(this.speechBus).connect(this.context.destination);
				audio.volume = 1;
				this.data = new Uint8Array(new ArrayBuffer(this.analyser.fftSize));
			} catch {
				// The element is already connected to a context; keep using it.
			}
		}
	}

	/** The shared context, for sounds that must not pass through the speech analyser. */
	output(): AudioContext | null {
		this.ensureContext();
		return this.context;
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
		this.cueBus?.disconnect();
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
	async say(text: string, voice?: string): Promise<boolean> {
		const id = ++this.playId;
		this.loading = true;
		try {
			const url = await speechUrl(text, voice);
			if (id !== this.playId) return false;
			return await this.play(url);
		} catch (error) {
			if (id !== this.playId) return false;
			this.loading = false;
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
