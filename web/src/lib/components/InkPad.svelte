<script lang="ts">
	import { appendPoint, drawPaper, drawStrokes, pressureOf, DEFAULT_INK, type InkSettings } from '$lib/ink/brush';
	import type { Character, InkPoint, InkStroke } from '$lib/ink/strokes';

	let {
		strokes = $bindable([]),
		settings = DEFAULT_INK,
		guide = null,
		disabled = false,
		label = 'Writing area'
	}: {
		strokes?: InkStroke[];
		settings?: InkSettings;
		/** Printed faintly under the ink for tracing. */
		guide?: Character | null;
		disabled?: boolean;
		label?: string;
	} = $props();

	let canvas = $state<HTMLCanvasElement>();
	let size = $state(0);
	/** Paper, guide and finished strokes, so a long piece is not redrawn for every movement. */
	let finished: HTMLCanvasElement | null = null;
	let live: InkStroke = [];
	let pointer: number | null = null;
	let last = { x: 0, y: 0, at: 0 };
	let penSeen = false;
	let frame = 0;

	function paint() {
		frame = 0;
		const context = canvas?.getContext('2d');
		if (!context || !finished) return;
		context.drawImage(finished, 0, 0);
		if (live.length) drawStrokes(context, [live], settings, size);
	}

	$effect(() => {
		if (!size || !canvas) return;
		canvas.width = canvas.height = size;
		finished ??= document.createElement('canvas');
		finished.width = finished.height = size;
		const context = finished.getContext('2d')!;
		drawPaper(context, settings, size);
		if (guide) {
			const scale = size / 1024;
			context.save();
			context.setTransform(scale, 0, 0, -scale, 0, 900 * scale);
			context.globalAlpha = 0.22;
			context.fillStyle = settings.paper === 'night' ? '#f3eadc' : '#22261f';
			for (const outline of guide.outlines) context.fill(new Path2D(outline));
			context.restore();
		}
		drawStrokes(context, strokes, settings, size);
		paint();
	});

	$effect(() => {
		if (!canvas) return;
		const observer = new ResizeObserver(([entry]) => {
			size = Math.round(entry.contentRect.width * Math.min(devicePixelRatio, 2));
		});
		observer.observe(canvas);
		return () => {
			observer.disconnect();
			cancelAnimationFrame(frame);
		};
	});

	function extend(event: PointerEvent, box: DOMRect) {
		const x = (event.clientX - box.left) / box.width;
		const y = (event.clientY - box.top) / box.height;
		const moved = Math.hypot(event.clientX - last.x, event.clientY - last.y);
		const speed = live.length ? moved / Math.max(1, event.timeStamp - last.at) : 0;
		const pressure = pressureOf(event, speed);
		const before = live.at(-1)?.[2];
		// A little smoothing hides sensor noise in the stroke width.
		const point: InkPoint = [x, y, before === undefined ? pressure : before * 0.6 + pressure * 0.4];
		appendPoint(live, point);
		last = { x: event.clientX, y: event.clientY, at: event.timeStamp };
	}

	function begin(event: PointerEvent) {
		if (disabled || pointer !== null || event.button > 0) return;
		if (event.pointerType === 'pen') penSeen = true;
		// Once a pen is in use, touches are the palm resting on the glass.
		else if (event.pointerType === 'touch' && penSeen) return;
		event.preventDefault();
		pointer = event.pointerId;
		canvas!.setPointerCapture(pointer);
		live = [];
		move(event);
	}

	function move(event: PointerEvent) {
		if (event.pointerId !== pointer) return;
		const box = canvas!.getBoundingClientRect();
		const parts = event.getCoalescedEvents?.() ?? [];
		for (const part of parts.length ? parts : [event]) extend(part, box);
		frame ||= requestAnimationFrame(paint);
	}

	function finish(event: PointerEvent) {
		if (event.pointerId !== pointer) return;
		if (event.type === 'pointerup' && (event.clientX !== last.x || event.clientY !== last.y)) {
			extend(event, canvas!.getBoundingClientRect());
		}
		pointer = null;
		const stroke = live;
		live = [];
		// The system cancels a touch when it becomes a gesture, so that is not ink.
		if (event.type === 'pointerup' && stroke.length) strokes = [...strokes, stroke];
		else paint();
	}
</script>

<canvas
	bind:this={canvas}
	aria-label={label}
	class:disabled
	onpointerdown={begin}
	onpointermove={move}
	onpointerup={finish}
	onpointercancel={finish}
	oncontextmenu={(event) => event.preventDefault()}
></canvas>

<style>
	canvas {
		display: block;
		width: 100%;
		aspect-ratio: 1;
		border: 1px solid var(--line-strong);
		border-radius: var(--radius-sm);
		touch-action: none;
		user-select: none;
		-webkit-user-select: none;
		cursor: crosshair;
	}

	.disabled {
		cursor: default;
		touch-action: auto;
	}
</style>
