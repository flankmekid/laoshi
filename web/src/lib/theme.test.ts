import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

const css = readFileSync(new URL('../app.css', import.meta.url), 'utf8');

function block(start: string, end?: string): string {
	const from = css.indexOf(start);
	if (from < 0) return '';
	const to = end ? css.indexOf(end, from) : css.indexOf('}', from) + 1;
	return css.slice(from, to < 0 ? undefined : to);
}

function variables(source: string): Record<string, string> {
	const result: Record<string, string> = {};
	for (const match of source.matchAll(/--([a-z0-9-]+):\s*(#[0-9a-fA-F]{6})\s*;/g)) {
		result[match[1]] = match[2];
	}
	return result;
}

function luminance(hex: string): number {
	const value = hex.slice(1);
	const channels = [0, 2, 4].map((start) => parseInt(value.slice(start, start + 2), 16) / 255);
	const linear = channels.map((channel) =>
		channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4
	);
	return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2];
}

function contrast(a: string, b: string): number {
	const [high, low] = [luminance(a), luminance(b)].sort((x, y) => y - x);
	return (high + 0.05) / (low + 0.05);
}

const pairs: [string, string][] = [
	['ink', 'paper'],
	['ink', 'card'],
	['ink-soft', 'paper'],
	['muted', 'paper'],
	['muted', 'card'],
	['cinnabar', 'paper'],
	['cinnabar-deep', 'paper'],
	['cinnabar-deep', 'cinnabar-wash'],
	['jade-deep', 'paper'],
	['jade-deep', 'jade-wash'],
	['white', 'cinnabar-fill'],
	['white', 'jade-fill'],
	['on-solid', 'solid'],
	['chip-new-ink', 'sand-wash'],
	['placeholder', 'card-bright']
];

// Accent strokes and dots are non-text UI parts; WCAG AA asks for 3:1.
const uiPairs: [string, string][] = [
	['amber', 'sand-wash'],
	['cinnabar', 'card'],
	['jade', 'card']
];

const themes = {
	light: variables(block(':root {', ":root[data-theme='dark']")),
	dark: variables(block(":root[data-theme='dark']"))
};

describe('theme text contrast (WCAG AA)', () => {
	for (const [name, vars] of Object.entries(themes)) {
		for (const [foreground, background] of pairs) {
			it(`${name}: ${foreground} on ${background}`, () => {
				expect(vars[foreground], `${foreground} is defined`).toBeTruthy();
				expect(vars[background], `${background} is defined`).toBeTruthy();
				expect(contrast(vars[foreground], vars[background])).toBeGreaterThanOrEqual(4.5);
			});
		}
	}
	for (const [name, vars] of Object.entries(themes)) {
		for (const [foreground, background] of uiPairs) {
			it(`${name}: ${foreground} UI on ${background}`, () => {
				expect(contrast(vars[foreground], vars[background])).toBeGreaterThanOrEqual(3);
			});
		}
	}
});
