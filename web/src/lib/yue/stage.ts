import type { Outfit } from '../cosmetics';
import { loadOutfit, loadPose, type OutfitAssets } from './assets';
import { CANVAS, composite, type Eyes, type Mouth } from './face';
import { Blinker, MouthDriver } from './motion';

interface Shown {
	assets: OutfitAssets;
	pose: string;
	base: ImageBitmap;
}

interface Options {
	/** Level of the audio that is playing now, and whether any is. */
	level: () => number;
	speaking: () => boolean;
	still: () => boolean;
}

/** Owns one canvas: loads a pose, swaps it in whole, then blinks and speaks. */
export class YueStage {
	private frame = document.createElement('canvas');
	private shown: Shown | null = null;
	private request: AbortController | null = null;
	private blinker = new Blinker(performance.now());
	private mouth = new MouthDriver();
	private drawn = '';
	private timer = 0;
	private settle?: Animation;

	constructor(
		private canvas: HTMLCanvasElement,
		private options: Options
	) {
		this.frame.width = CANVAS.width;
		this.frame.height = CANVAS.height;
		document.addEventListener('visibilitychange', this.onVisibility);
		this.tick();
	}

	/** The old pose stays until the new one is decoded. A newer call wins over this one. */
	async show(outfit: Outfit, pose: string): Promise<void> {
		this.request?.abort();
		const request = (this.request = new AbortController());
		const assets = await loadOutfit(outfit);
		if (request.signal.aborted) return;
		if (this.shown?.assets === assets && this.shown.pose === pose) return;
		let base: ImageBitmap;
		try {
			base = await loadPose(assets, pose, request.signal);
		} catch (error) {
			if (request.signal.aborted) return;
			throw error;
		}
		if (request.signal.aborted) {
			base.close();
			return;
		}
		const previous = this.shown;
		this.shown = { assets, pose, base };
		this.drawn = '';
		this.draw();
		previous?.base.close();
		this.settle?.cancel();
		if (previous && !this.options.still() && !document.hidden) {
			// Keep the entire face registered to its pose, without ghosting.
			this.settle = this.canvas.animate(
				[{ translate: '0 2px', opacity: 0.96 }, { translate: '0 0', opacity: 1 }],
				{ duration: 135, easing: 'ease-out' }
			);
		}
	}

	resize(cssWidth: number, cssHeight: number): void {
		const ratio = Math.min(2, window.devicePixelRatio || 1);
		this.canvas.width = Math.max(1, Math.round(cssWidth * ratio));
		this.canvas.height = Math.max(1, Math.round(cssHeight * ratio));
		this.drawn = '';
		this.draw();
	}

	destroy(): void {
		this.settle?.cancel();
		cancelAnimationFrame(this.timer);
		document.removeEventListener('visibilitychange', this.onVisibility);
		this.request?.abort();
		this.shown?.base.close();
		this.shown = null;
		this.frame.width = this.frame.height = 0;
	}

	private onVisibility = (): void => {
		cancelAnimationFrame(this.timer);
		if (!document.hidden) {
			this.blinker = new Blinker(performance.now());
			this.tick();
		}
	};

	private tick = (): void => {
		this.draw();
		this.timer = requestAnimationFrame(this.tick);
	};

	private draw(): void {
		if (!this.shown) return;
		const { assets, pose, base } = this.shown;
		const face = assets.atlas.poses[pose] ?? null;
		const now = performance.now();
		const still = this.options.still();
		const eyes: Eyes = still ? 'open' : this.blinker.eyes(now);
		const mouth: Mouth = still
			? 'rest'
			: this.mouth.update(this.options.level(), this.options.speaking(), now);

		const state = face ? `${eyes} ${mouth}` : 'static';
		if (state === this.drawn) return;
		this.drawn = state;

		const frame = this.frame.getContext('2d');
		const context = this.canvas.getContext('2d');
		if (!frame || !context) return;
		composite(frame, base, assets.atlasImage, face, eyes, mouth);
		// The finished frame is scaled once and stands on the bottom center.
		const { width, height } = this.canvas;
		const scale = Math.min(width / CANVAS.width, height / CANVAS.height);
		const drawWidth = CANVAS.width * scale;
		const drawHeight = CANVAS.height * scale;
		context.clearRect(0, 0, width, height);
		context.imageSmoothingQuality = 'high';
		context.drawImage(
			this.frame,
			(width - drawWidth) / 2,
			height - drawHeight,
			drawWidth,
			drawHeight
		);
	}
}
