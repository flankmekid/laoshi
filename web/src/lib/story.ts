import type { Beat, Block, Phrase, Run } from './world.svelte';

/** One line of the script in reading order, with the answer that was given after it. */
export type Click = { block:Block; beat:Beat; first:boolean; last:boolean; answer:string };

export const proceeds = (block:Block) => block.choices.length === 1 && block.choices[0][0] === 'Continue';

function lines(block:Block, answer=''):Click[] {
	return block.beats.map((beat,i) => {
		const last = i === block.beats.length-1;
		return {block, beat, first:i===0, last, answer:last?answer:''};
	});
}

/** Everything read so far followed by what can be read before the next decision. */
export function transcript(run:Run) {
	const past = run.history.flatMap(entry => lines(entry.block,entry.answer));
	return {start:past.length, clicks:[...past,...run.blocks.flatMap(block => lines(block))]};
}

/** Whether a line opens a new page even when there is room left on this one. */
export function opensPage({block:before}:Click, after:Click, cut:boolean) {
	if (!after.first) return false;
	return cut || before.scene !== after.block.scene || after.block.scene === 'application' || after.block.id === 'view';
}

/** Syllables above their characters. Older text may have joined syllables, which stay in one piece. */
export function readings([zh,py]:Phrase) {
	const syllables = py.match(/[\p{L}\p{M}]+/gu) ?? [];
	let index = 0;
	const chars = (zh.match(/(?:这|哪)儿|./gu) ?? []).map(char => ({
		char, sound: /\p{Script=Han}/u.test(char) ? syllables[index++] : undefined
	}));
	return index === syllables.length ? chars : [{char:zh, sound:py}];
}

export type Piece = { kind:'text'; text:string; from:number }
	| { kind:'phrase'; phrase:Phrase; chars:ReturnType<typeof readings>; from:number };

/** Speech gains its quotation marks here. `from` is where each piece starts in the typing order. */
export function pieces({who,text}:Beat) {
	const marked = who ? ['“',...text,'”'] : text;
	let length = 0;
	const list = marked.map((part):Piece => {
		const from = length;
		if (typeof part === 'string') {
			length += part.length;
			return {kind:'text', text:part, from};
		}
		const chars = readings(part);
		length += chars.length;
		return {kind:'phrase', phrase:part, chars, from};
	});
	return {list, length};
}

export const phrases = (beat:Beat) => beat.text.filter((part):part is Phrase => typeof part !== 'string');
export const mandarin = (beat:Beat) => phrases(beat).map(([zh]) => zh).join('');
/** For screen readers and reading time. */
export const plain = (beat:Beat) => beat.text.map(part => typeof part === 'string' ? part : `${part[0]} (${part[2]})`).join('');
/** How long automatic reading rests on a line. */
export const rest = (beat:Beat) => Math.max(1500, 900 + plain(beat).length*48);

export type Track = 'evening'|'lobby-time'|'morning'|'pleasant-porridge'|'shenyang'|'water-lily';

/** Performances, the window memory and the fireworks have no score. */
export function tune(chapter:string, {id,scene}:Block):Track|undefined {
	switch (chapter) {
		case 'p01':
			return ({profile:'pleasant-porridge',study:'morning',evening:'evening',application:'morning'} as const)[scene];
		case 'a01':
			if (scene==='walk') return 'morning';
			if (scene==='room'||scene==='studio') return 'evening';
			return /^(gate|printshop|passage)$/.test(scene) ? 'pleasant-porridge' : undefined;
		case 'a02': return scene==='office' ? 'pleasant-porridge' : /^(morning|end|case_)/.test(id) ? 'morning' : 'evening';
		case 'a03': return scene==='lake' ? 'water-lily' : scene==='shop' ? 'shenyang' : /^door_/.test(id) ? 'pleasant-porridge' : 'morning';
		case 'a04':
			if (/^(record|arch_)/.test(id)) return undefined;
			return /^(lunch|here|counter_|number|people|two|garnish|green|plain|bowls)/.test(id) ? 'pleasant-porridge' : 'shenyang';
		case 'a05': case 'visit': case 'w05': return 'shenyang';
		case 'a06': return ({bar:'lobby-time',copyshop:'pleasant-porridge',studio:'evening'} as const)[scene] ?? 'water-lily';
		case 'w01': return scene==='bar' ? 'lobby-time' : 'morning';
		case 'w02': return id==='end'||/^apology_/.test(id) ? 'evening' : 'lobby-time';
		case 'w03': return scene==='stall' ? 'shenyang' : scene==='shop' ? 'evening' : 'water-lily';
		case 'w04': return 'water-lily';
		case 'w06':
			if (scene==='fireworks') return undefined;
			if (scene==='courtyard') return 'evening';
			return /^(rack_|sink|dishes_|comic|rescue|spoon|shout|long|cover|lid)/.test(id) ? 'pleasant-porridge' : 'shenyang';
	}
}
