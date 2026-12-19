import type { Eyes, Mouth } from './face';

const HALF_MS = 50;
const CLOSED_MS = 80;

/** Blinks every 2 to 6 seconds: half, closed, half. */
export class Blinker {
	private start: number;

	constructor(
		now: number,
		private random: () => number = Math.random
	) {
		this.start = now + this.gap();
	}

	private gap(): number {
		return 2000 + this.random() * 4000;
	}

	eyes(now: number): Eyes {
		const at = now - this.start;
		if (at < 0) return 'open';
		if (at < HALF_MS) return 'half';
		if (at < HALF_MS + CLOSED_MS) return 'closed';
		if (at < HALF_MS * 2 + CLOSED_MS) return 'half';
		this.start = now + this.gap();
		return 'open';
	}
}

const UPDATE_MS = 100;
const NOISE_GATE = 0.012;
// A mouth opens at one level and closes at a lower one, so it does not flutter.
const PARTED = { up: 0.032, down: 0.018 };
const OPEN = { up: 0.105, down: 0.07 };

/** Turns the level of the audio that is really playing into a mouth shape. */
export class MouthDriver {
	private level = 0;
	private nextUpdate = 0;
	private shape: Mouth = 'rest';

	update(level: number, playing: boolean, now: number): Mouth {
		if (!playing) {
			this.level = 0;
			this.nextUpdate = 0;
			return (this.shape = 'rest');
		}
		if (now < this.nextUpdate) return this.shape;
		this.nextUpdate = now + UPDATE_MS;
		const heard = level < NOISE_GATE ? 0 : level;
		this.level += (heard - this.level) * (heard > this.level ? 0.75 : 0.5);

		const openAt = this.shape === 'open' ? OPEN.down : OPEN.up;
		const partedAt = this.shape === 'rest' ? PARTED.up : PARTED.down;
		this.shape = this.level >= openAt ? 'open' : this.level >= partedAt ? 'parted' : 'rest';
		return this.shape;
	}
}
