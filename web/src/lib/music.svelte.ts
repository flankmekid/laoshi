import { audioPlayer } from './audio.svelte';
import type { Track } from './story';

// Shown wherever the music can be heard. CC BY 4.0 asks for the credit and for changes to be noted.
export const CREDIT = {
	titles: '“Evening”, “Lobby Time”, “Morning”, “Pleasant Porridge”, “Shenyang”, “Water Lily”',
	artist: 'Kevin MacLeod', site: 'https://incompetech.com',
	licence: 'https://creativecommons.org/licenses/by/4.0/',
	changes: 'trimmed, levelled and re-encoded'
};
const LEVEL = 0.42;
const UNDER_SPEECH = 0.12;

type Channel = { element:HTMLAudioElement; gain:GainNode; stop?:ReturnType<typeof setTimeout> };

class Music {
	enabled = $state(true);
	private channels = new Map<Track,Channel>();
	private current?:Track;
	private quiet = false;

	restore() {
		try { this.enabled = localStorage.getItem('laoshi-music') !== 'off'; }
		catch { /* Device storage may be disabled. */ }
	}

	setEnabled(enabled:boolean) {
		this.enabled = enabled;
		try { localStorage.setItem('laoshi-music', enabled ? 'on' : 'off'); }
		catch { /* Keep the preference for this session. */ }
	}

	private channel(track:Track) {
		const known = this.channels.get(track);
		if (known) return known;
		const context = audioPlayer.output();
		if (!context) return;
		const element = new Audio(`/music/${track}.m4a`);
		element.loop = true;
		const gain = context.createGain();
		gain.gain.value = 0;
		context.createMediaElementSource(element).connect(gain).connect(context.destination);
		const channel:Channel = {element,gain};
		this.channels.set(track,channel);
		return channel;
	}

	private fade({gain}:Channel, level:number, seconds:number) {
		const {context} = gain;
		gain.gain.cancelScheduledValues(context.currentTime);
		gain.gain.setTargetAtTime(level*audioPlayer.volume, context.currentTime, seconds/3);
	}

	/** Cross-fade to a track, or to silence. The track that is already playing carries on. */
	play(track?:Track) {
		if (track === this.current) return;
		const old = this.current && this.channels.get(this.current);
		this.current = track;
		if (old) {
			this.fade(old,0,1.6);
			old.stop = setTimeout(() => old.element.pause(), 2400);
		}
		const next = track && this.channel(track);
		if (!next) return;
		clearTimeout(next.stop);
		this.fade(next, this.quiet?UNDER_SPEECH:LEVEL, 2.4);
		// Blocked autoplay or a missing file only means a silent scene.
		void next.element.play().catch(() => {});
	}

	/** Browsers hold sound back until the first tap. Call this from one. */
	resume() {
		const waiting = this.current && this.channels.get(this.current)?.element;
		if (waiting?.paused) void audioPlayer.unlock().then(() => waiting.play()).catch(() => {});
	}

	/** Make room for a voice, and follow the volume setting. */
	duck(quiet:boolean) {
		this.quiet = quiet;
		const playing = this.current && this.channels.get(this.current);
		if (playing) this.fade(playing, quiet?UNDER_SPEECH:LEVEL, quiet?.3:1.2);
	}
}

export const music = new Music();
