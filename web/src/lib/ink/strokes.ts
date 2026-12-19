/** Reference strokes from hanzi-writer-data (Arphic Public License, shipped alongside). */

export type Point = [x: number, y: number];
/** x and y run from 0 to 1 across the square. Pressure runs from 0 to 1. */
export type InkPoint = [x: number, y: number, pressure: number];
export type InkStroke = InkPoint[];

export interface Character {
	character: string;
	/** Outlines for drawing, in the data's own 1024 grid with y pointing up. */
	outlines: string[];
	/** Centre lines in the 0 to 1 square, in stroke order. */
	lines: Point[][];
}

interface StrokeFile {
	strokes: string[];
	medians: [number, number][][];
}

const GRID = 1024;
const BASELINE = 900;

export function parseCharacter(character: string, file: StrokeFile): Character {
	return {
		character,
		outlines: file.strokes,
		lines: file.medians.map((line) =>
			line.map(([x, y]): Point => [x / GRID, (BASELINE - y) / GRID])
		)
	};
}

type Pack = Record<string, StrokeFile>;
const packs = new Map<string, Promise<Pack>>();

async function fetchPack(name: string): Promise<Pack> {
	const response = await fetch(`/ink/strokes/${name}.json`);
	if (response.status === 404) return {};
	if (!response.ok) throw new Error(`stroke data: HTTP ${response.status}`);
	return response.json();
}

/** Null when there is no stroke data for this character. Network errors are thrown. */
export async function loadCharacter(character: string): Promise<Character | null> {
	// Neighbouring characters share a file, see scripts/copy-strokes.mjs.
	const name = (character.codePointAt(0)! >> 6).toString(16);
	let pack = packs.get(name);
	if (!pack) {
		pack = fetchPack(name);
		pack.catch(() => packs.delete(name));
		packs.set(name, pack);
	}
	const file = (await pack)[character];
	return file ? parseCharacter(character, file) : null;
}

const HANZI = /\p{Script=Han}/u;
export const hanziIn = (text: string): string[] => [...text].filter((c) => HANZI.test(c));
