import { beforeEach, expect, it, vi } from 'vitest';

const player = vi.hoisted(() => ({ volume:0.5, output:vi.fn() }));
vi.mock('./audio.svelte', () => ({ audioPlayer:player }));

import { music } from './music.svelte';

const sources:FakeAudio[] = [];
const levels:number[] = [];
class FakeAudio {
	loop = false;
	play = vi.fn(async () => {});
	pause = vi.fn();
	constructor(public src:string) { sources.push(this); }
}

beforeEach(() => {
	vi.useFakeTimers();
	vi.stubGlobal('Audio', FakeAudio);
	const node = { connect:vi.fn((next:unknown) => next) };
	player.output.mockReturnValue({
		destination:{},
		createMediaElementSource:() => node,
		createGain:() => ({...node, context:{currentTime:0},
			gain:{value:0, cancelScheduledValues:vi.fn(), setTargetAtTime:(level:number) => levels.push(level)}})
	});
});

it('cross-fades between looping tracks, ducks for speech and falls silent', () => {
	music.play('morning');
	music.play('morning');
	expect(sources).toHaveLength(1);
	expect(sources[0].loop).toBe(true);
	expect(sources[0].play).toHaveBeenCalledTimes(1);
	music.duck(true);
	expect(levels[1]).toBeLessThan(levels[0]);
	music.play('evening');
	expect(sources[0].pause).not.toHaveBeenCalled();
	// Coming straight back must not let the old timer silence it.
	music.play('morning');
	vi.advanceTimersByTime(5000);
	expect(sources[0].pause).not.toHaveBeenCalled();
	expect(sources[1].pause).toHaveBeenCalled();
	music.play(undefined);
	vi.advanceTimersByTime(5000);
	expect(sources[0].pause).toHaveBeenCalled();
});
