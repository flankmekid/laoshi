import { existsSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { composite, type FaceAtlas } from './face';
import { Blinker, MouthDriver } from './motion';
import { poseFor } from './pose';
import { roomAt, type Manifest } from './assets';
import { EXPRESSIONS } from '../types';
import { OUTFITS } from '../cosmetics';

const ROOT = 'static/yue/v1/';
const read = <T>(path: string): T => JSON.parse(readFileSync(ROOT + path, 'utf8'));
const manifest = read<Manifest>('manifest.json');

function recorder() {
	const calls: unknown[][] = [];
	const context = {
		clearRect: (...args: unknown[]) => calls.push(['clear', ...args]),
		drawImage: (...args: unknown[]) => calls.push(['draw', ...args])
	};
	return { calls, context: context as unknown as CanvasRenderingContext2D };
}

describe('artwork', () => {
	it('changes only automatic rooms at local time boundaries', () => {
		expect([5, 6, 11, 17, 20].map(hour => roomAt('auto', hour))).toEqual([
			'rainNight', 'morning', 'overcast', 'sunset', 'rainNight'
		]);
		expect(roomAt('winter', 18)).toBe('winter');
	});
	// These looks keep the face they were drawn with when she is worried.
	const still = ['rain', 'festival'];
	it.each(Object.keys(OUTFITS))('%s has 12 poses and an animated face for each speaking pose', (name) => {
		const folder = name === 'calligraphy' ? '' : `${name}/`;
		const own = folder ? read<Manifest>(`${folder}manifest.json`) : manifest;
		const atlas = read<FaceAtlas>(`${folder}face.json`);
		expect(Object.keys(own.poses)).toHaveLength(12);
		for (const file of [...Object.values(own.poses), atlas.image]) {
			expect(existsSync(ROOT + folder + file), file).toBe(true);
		}
		expect(Object.keys(atlas.poses).sort()).toEqual(
			['book', 'concern', 'explain', 'listen', 'proud', 'read', 'tease', 'welcome'].filter(
				(pose) => pose !== 'concern' || !still.includes(name)
			)
		);
	});

	it('has ten backgrounds', () => {
		const scenes = [manifest.backgrounds, ...Object.values(manifest.backgroundVariants)];
		const files = scenes.flatMap((scene) => [scene.portrait, scene.landscape]);
		expect(new Set(files).size).toBe(10);
		for (const file of files) expect(existsSync(ROOT + file), file).toBe(true);
	});
});

describe('composite', () => {
	const base = {} as CanvasImageSource;
	const atlasImage = {} as CanvasImageSource;
	const face = read<FaceAtlas>('face.json').poses.read;

	it('starts clean and draws the rest mouth in silence', () => {
		const { calls, context } = recorder();
		composite(context, base, atlasImage, face, 'open', 'rest');
		expect(calls.map((call) => call[0])).toEqual(['clear', 'draw', 'draw']);
		expect(calls[2]).toEqual(['draw', atlasImage, 362, 590, 56, 36, 371, 316, 56, 36]);
	});

	it('uses each frame at its own size', () => {
		const { calls, context } = recorder();
		composite(context, base, atlasImage, face, 'closed', 'open');
		expect(calls[2]).toEqual(['draw', atlasImage, 182, 590, 176, 75, 328, 239, 176, 75]);
	});

	it('leaves still poses alone', () => {
		const { calls, context } = recorder();
		composite(context, base, atlasImage, null, 'closed', 'open');
		expect(calls).toHaveLength(2);
	});
});

describe('blinking', () => {
	it('runs half, closed, half and then waits again', () => {
		const blinker = new Blinker(0, () => 0);
		const seen = [1999, 2000, 2049, 2050, 2129, 2130, 2179, 2180, 4179, 4180].map((t) =>
			blinker.eyes(t)
		);
		expect(seen).toEqual([
			'open', 'half', 'half', 'closed', 'closed', 'half', 'half', 'open', 'open', 'half'
		]);
	});
});

describe('mouth', () => {
	it('ignores noise, opens with speech and closes when playback stops', () => {
		const mouth = new MouthDriver();
		expect(mouth.update(0.01, true, 0)).toBe('rest');
		expect(mouth.update(0.06, true, 100)).toBe('parted');
		expect(mouth.update(0.25, true, 200)).toBe('open');
		expect(mouth.update(0.25, false, 210)).toBe('rest');
	});

	it('changes at most ten times a second and does not flutter at a threshold', () => {
		const mouth = new MouthDriver();
		let changes = 0;
		let last = 'rest';
		for (let t = 0; t < 2000; t += 10) {
			const next = mouth.update(0.1 + 0.02 * Math.sin(t), true, t);
			if (next !== last) changes += 1;
			last = next;
		}
		expect(changes).toBeLessThanOrEqual(3);
	});
});

it('only speaks in a pose that has mouth frames', () => {
	const animated = Object.keys(read<FaceAtlas>('face.json').poses);
	for (const expression of EXPRESSIONS) {
		expect(animated).toContain(poseFor('speaking', expression, manifest.expressions));
		expect(Object.keys(manifest.poses)).toContain(
			poseFor('talking', expression, manifest.expressions)
		);
	}
});
