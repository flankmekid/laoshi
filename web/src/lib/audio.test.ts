import { afterEach, expect, it, vi } from 'vitest';

vi.mock('./api', () => ({}));
vi.mock('./app.svelte', () => ({}));
vi.mock('./offline/sync.svelte', () => ({}));

import { audioPlayer } from './audio.svelte';

afterEach(() => {
	vi.unstubAllGlobals();
	audioPlayer.setVolume(1);
});

it('restores a muted device and saves volume changes independently of sound effects', () => {
	const storage = {
		getItem: (key: string) => key === 'laoshi-volume' ? '0' : null,
		setItem: vi.fn()
	};
	vi.stubGlobal('localStorage', storage);
	audioPlayer.restoreEffects();
	expect(audioPlayer.volume).toBe(0);
	expect(audioPlayer.effects).toBe(true);
	audioPlayer.setVolume(0.45);
	expect(storage.setItem).toHaveBeenCalledWith('laoshi-volume', '0.45');
});

it('clamps volume and works without device storage', () => {
	vi.stubGlobal('localStorage', undefined);
	audioPlayer.setVolume(-1);
	expect(audioPlayer.volume).toBe(0);
	audioPlayer.setVolume(2);
	expect(audioPlayer.volume).toBe(1);
	audioPlayer.setVolume(0.3);
	expect(audioPlayer.volume).toBe(0.3);
});

it('plays the reward and card cues only when effects are enabled and speech is quiet', () => {
	const start = vi.fn();
	const connect = vi.fn().mockReturnThis();
	vi.stubGlobal('Audio', class { addEventListener() {} });
	vi.stubGlobal('window', {
		AudioContext: class {
			currentTime = 0;
			createGain() {
				return {
					connect, disconnect: vi.fn(),
					gain: { setValueAtTime: vi.fn(), linearRampToValueAtTime: vi.fn(), exponentialRampToValueAtTime: vi.fn() }
				};
			}
			createOscillator() { return { connect, start, stop: vi.fn(), frequency: {} }; }
		}
	});
	audioPlayer.cue('coins');
	expect(start).toHaveBeenCalledTimes(3);
	audioPlayer.cue('recall');
	audioPlayer.cue('reveal');
	expect(start).toHaveBeenCalledTimes(7);
	start.mockClear();
	for (const kind of ['stamp', 'perfect', 'milestone', 'letter'] as const) audioPlayer.cue(kind);
	expect(start).toHaveBeenCalledTimes(15);
	audioPlayer.playing = true;
	audioPlayer.cue('coins');
	audioPlayer.playing = false;
	audioPlayer.effects = false;
	audioPlayer.cue('recall');
	audioPlayer.effects = true;
	expect(start).toHaveBeenCalledTimes(15);
});
