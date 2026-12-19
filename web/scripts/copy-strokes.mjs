// Puts the stroke data that Ink needs into static/ink/strokes, with its licence.
// Runs before dev and build. The output is generated, so it is not in git.
// Characters are packed 64 code points to a file: thousands of small files are more than
// the build may hold open at once. `loadCharacter` uses the same file names.
import { copyFileSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('..', import.meta.url));
const source = `${root}node_modules/hanzi-writer-data/`;
const target = `${root}static/ink/strokes/`;

const list = readFileSync(`${root}scripts/ink-characters.txt`, 'utf8');
const characters = [...list].filter((character) => character !== '\n');
const stamp = `packed ${characters.length} ${JSON.parse(readFileSync(`${source}package.json`, 'utf8')).version}`;
const stampFile = `${target}.version`;

if (!existsSync(stampFile) || readFileSync(stampFile, 'utf8') !== stamp) {
	rmSync(target, { recursive: true, force: true });
	mkdirSync(target, { recursive: true });
	copyFileSync(`${source}ARPHICPL.TXT`, `${target}ARPHICPL.TXT`);
	const packs = {};
	for (const character of characters) {
		const name = (character.codePointAt(0) >> 6).toString(16);
		const { strokes, medians } = JSON.parse(readFileSync(`${source}${character}.json`, 'utf8'));
		(packs[name] ??= {})[character] = { strokes, medians };
	}
	for (const [name, pack] of Object.entries(packs)) {
		writeFileSync(`${target}${name}.json`, JSON.stringify(pack));
	}
	writeFileSync(
		`${target}NOTICE.txt`,
		'Stroke data from hanzi-writer-data, under the Arphic Public License (ARPHICPL.TXT).\n' +
			'Changed for laoshi: a selection of characters, packed several to a file, without the\n' +
			'radical stroke indexes. The outlines and centre lines are unchanged.\n'
	);
	writeFileSync(stampFile, stamp);
	console.log(`Packed stroke data for ${characters.length} characters.`);
}
