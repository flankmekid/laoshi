<script lang="ts">
	import type { ToneReport, ToneSyllable } from '$lib/types';

	let { report, compact = false }: { report: ToneReport; compact?: boolean } = $props();

	const W = 116;
	const H = 48;
	const PAD_X = 4;
	const PAD_Y = 6;

	const statusLabel: Record<string, string> = {
		correct: 'Matches',
		close: 'Close',
		wrong: 'Different',
		unclear: 'Unclear'
	};

	let correct = $derived(report.syllables.filter((item) => item.status === 'correct').length);
	let close = $derived(report.syllables.filter((item) => item.status === 'close').length);
	let total = $derived(report.syllables.length);

	function clamp(value: number, min: number, max: number): number {
		return Math.min(max, Math.max(min, value));
	}

	function x(t: number): number {
		return PAD_X + clamp(t, 0, 1) * (W - PAD_X * 2);
	}

	function y(semitones: number): number {
		const min = report.pitch_scale?.min ?? -12;
		const max = report.pitch_scale?.max ?? 12;
		const top = PAD_Y;
		const bottom = H - PAD_Y;
		return bottom - ((clamp(semitones, min, max) - min) / (max - min)) * (bottom - top);
	}

	// Illustrative target shapes in semitones around the speaker's median pitch.
	function targetShape(tone: number, t: number): number {
		switch (tone) {
			case 1:
				return 4;
			case 2:
				return 0.2 + 4 * t;
			case 3:
				return 1 - 4.5 * Math.sin(Math.PI * t) + 0.5 * t;
			case 4:
				return 4.5 - 6 * t;
			default:
				return 0.4;
		}
	}

	function referencePoints(tone: number): string {
		const points: string[] = [];
		for (let i = 0; i <= 24; i += 1) {
			const t = i / 24;
			points.push(`${x(t).toFixed(1)},${y(targetShape(tone, t)).toFixed(1)}`);
		}
		return points.join(' ');
	}

	function userPoints(syllable: ToneSyllable): string {
		return syllable.points
			.map((point) => `${x(point.t).toFixed(1)},${y(point.st).toFixed(1)}`)
			.join(' ');
	}
</script>

<section class="tone-feedback" class:compact aria-label="Tone feedback" aria-live="polite">
	<header class="tone-head">
		<div class="tone-title">
			<span class="tone-kicker">Tone check</span>
			<span class="tone-exp">experimental</span>
		</div>
		<span class="tone-summary">
			{correct} of {total} match{close ? ` · ${close} close` : ''}
		</span>
	</header>

	<div class="tone-strip">
		{#each report.syllables as syllable, index (index)}
			<div
				class="tone-cell {syllable.status}"
				title={`${syllable.char} (${syllable.pinyin}): expected tone ${syllable.expected_tone}${
					syllable.predicted_tone ? `, heard tone ${syllable.predicted_tone}` : ''
				}`}
			>
				<div class="tone-word">
					<span class="tone-char cjk-display">{syllable.char}</span>
					<span class="tone-pinyin">{syllable.pinyin}</span>
				</div>
				<svg class="tone-curve" viewBox={`0 0 ${W} ${H}`} aria-hidden="true">
					<line class="tone-zero" x1={PAD_X} x2={W - PAD_X} y1={y(0)} y2={y(0)} />
					<polyline class="tone-reference" points={referencePoints(syllable.expected_tone)} />
					{#if syllable.points.length > 1}
						<polyline class="tone-user" points={userPoints(syllable)} />
					{/if}
				</svg>
				<div class="tone-status">
					<span class="tone-dot" aria-hidden="true"></span>
					<span>{statusLabel[syllable.status] ?? 'Unclear'}</span>
					{#if syllable.predicted_tone && syllable.status !== 'correct'}
						<span class="tone-heard">heard {syllable.predicted_tone}</span>
					{/if}
				</div>
			</div>
		{/each}
	</div>

	{#if !compact}
		<p class="tone-note">
			Dashed line: the target tone shape. Solid line: your pitch. A local estimate, not a
			grade.
		</p>
	{/if}
</section>

<style>
	.tone-feedback {
		width: 100%;
		max-width: 640px;
		padding: 14px 16px 12px;
		border: 1px solid var(--line);
		border-radius: 16px;
		background: var(--card-bright);
		box-shadow: var(--shadow-flat);
	}

	.tone-feedback.compact {
		padding: 10px 12px 8px;
		border-radius: 14px;
	}

	.tone-head {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 10px;
		flex-wrap: wrap;
	}

	.tone-title {
		display: flex;
		align-items: center;
		gap: 8px;
	}

	.tone-kicker {
		font-family: var(--font-display);
		font-style: italic;
		font-size: 0.95rem;
		color: var(--cinnabar-deep);
	}

	.tone-exp {
		padding: 2px 7px;
		border-radius: 999px;
		background: var(--cinnabar-wash);
		color: var(--cinnabar-deep);
		font-size: 0.62rem;
		font-weight: 700;
		letter-spacing: 0.08em;
		text-transform: uppercase;
	}

	.tone-summary {
		font-size: 0.78rem;
		color: var(--muted);
	}

	.tone-strip {
		display: flex;
		gap: 8px;
		overflow-x: auto;
		padding: 9px 1px 2px;
		scrollbar-width: thin;
	}

	.tone-cell {
		flex: 0 0 122px;
		padding: 8px 9px 7px;
		border: 1px solid var(--line);
		border-radius: 12px;
		background: var(--card);
	}

	.tone-feedback.compact .tone-cell {
		flex-basis: 108px;
		padding: 7px 8px 6px;
	}

	.tone-cell.correct {
		background: var(--jade-wash);
		border-color: color-mix(in srgb, var(--jade) 28%, transparent);
	}

	.tone-cell.close {
		background: var(--sand-wash);
		border-color: color-mix(in srgb, var(--amber) 32%, transparent);
	}

	.tone-cell.wrong {
		background: var(--cinnabar-wash);
		border-color: color-mix(in srgb, var(--cinnabar) 26%, transparent);
	}

	.tone-cell.unclear {
		background: color-mix(in srgb, var(--ink) 3.5%, transparent);
	}

	.tone-word {
		display: flex;
		align-items: baseline;
		justify-content: space-between;
		gap: 6px;
	}

	.tone-char {
		font-size: 1.25rem;
		line-height: 1.15;
	}

	.tone-pinyin {
		font-size: 0.78rem;
		color: var(--ink-soft);
		white-space: nowrap;
	}

	.tone-curve {
		display: block;
		width: 100%;
		height: auto;
		margin: 2px 0;
		overflow: visible;
	}

	.tone-zero {
		stroke: color-mix(in srgb, var(--ink) 12%, transparent);
		stroke-width: 1;
	}

	.tone-reference {
		fill: none;
		stroke: color-mix(in srgb, var(--ink) 38%, transparent);
		stroke-width: 1.2;
		stroke-dasharray: 3 3;
	}

	.tone-user {
		fill: none;
		stroke-linecap: round;
		stroke-linejoin: round;
		stroke-width: 2.1;
	}

	.tone-cell.correct .tone-user {
		stroke: var(--jade);
	}

	.tone-cell.close .tone-user {
		stroke: var(--amber);
	}

	.tone-cell.wrong .tone-user {
		stroke: var(--cinnabar);
	}

	.tone-cell.unclear .tone-user {
		stroke: var(--muted);
	}

	.tone-status {
		display: flex;
		align-items: center;
		gap: 5px;
		min-height: 17px;
		font-size: 0.66rem;
		font-weight: 700;
		letter-spacing: 0.04em;
		text-transform: uppercase;
		color: var(--ink-soft);
	}

	.tone-dot {
		width: 6px;
		height: 6px;
		border-radius: 50%;
		background: var(--muted);
		flex: 0 0 auto;
	}

	.tone-cell.correct .tone-dot {
		background: var(--jade);
	}

	.tone-cell.close .tone-dot {
		background: var(--amber);
	}

	.tone-cell.wrong .tone-dot {
		background: var(--cinnabar-fill);
	}

	.tone-heard {
		margin-left: auto;
		font-weight: 600;
		text-transform: none;
		letter-spacing: 0;
		color: var(--muted);
	}

	.tone-note {
		margin-top: 7px;
		font-size: 0.76rem;
		line-height: 1.45;
		color: var(--muted);
	}

	@media (max-width: 520px) {
		.tone-feedback {
			padding: 12px 12px 10px;
		}

		.tone-feedback.compact {
			padding: 9px 10px 7px;
		}
	}
</style>
