import { describe, expect, it } from 'vitest';
import { formatCountdown, formatInterval } from './format';

describe('review interval labels', () => {
	it('formats FSRS intervals like Anki', () => {
		expect(formatInterval(45)).toBe('45s');
		expect(formatInterval(60)).toBe('1m');
		expect(formatInterval(330)).toBe('6m');
		expect(formatInterval(600)).toBe('10m');
		expect(formatInterval(259_200)).toBe('3d');
		expect(formatInterval(undefined)).toBe('');
	});

	it('formats a live countdown for learning cards due later', () => {
		expect(formatCountdown(45)).toBe('45 sec');
		expect(formatCountdown(330)).toBe('5 min 30 sec');
		expect(formatCountdown(360)).toBe('6 min');
	});
});
