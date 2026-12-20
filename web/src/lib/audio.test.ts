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
