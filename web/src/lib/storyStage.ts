import art from './story-art.json';
import locations from './arrival-art.json';
import { stage } from './seasonArt';
import { expression, volunteerArt } from './volunteers';
import type { Click } from './story';
import type { Block, World } from './world.svelte';
import { yueUrl } from './yue/url';

type Picture = { mobile:string; desktop:string };
export type Backdrop = { wide:Picture; tall:Picture };
export type Performer = { src:string; kind:'yue'|'volunteer'|'cast' };
type Save = Pick<World,'story_choices'|'question'|'volunteer'|'musician'>;

const pictures:Record<string,{image:Picture}> = art.story;
const seasonal = (chapter:string) => chapter !== 'p01' && chapter !== 'a01';

export const illustration = (chapter:string, block:Block, save:Save) =>
	seasonal(chapter) ? stage(chapter,block,'',save).insert : undefined;

export function backdrop(chapter:string, block:Pick<Block,'id'|'scene'|'legacy'>, save:Save, evening=false):Backdrop {
	const {scene,legacy} = block;
	const place = (seasonal(chapter) && stage(chapter,block,'',save).bg)
		|| (Object.hasOwn(locations,scene) && locations[scene as keyof typeof locations]);
	if (place) return {wide:place, tall:{mobile:place.portrait,desktop:place.portrait}};
	const pair = (name:string, wide='.v', tall='.p') => ({wide:pictures[name+wide].image, tall:pictures[name+tall].image});
	switch (scene) {
		case 'window': return pair('p01.window_memory','','');
		case 'studio': return pair('a01.arrival');
		case 'room': return pair(legacy ? 'a01.arrival' : 'gate.close');
		case 'walk': return pair('gate.close');
		case 'gate': return pair('gate.wide');
	}
	return pair(scene==='evening' || (legacy && evening) ? 'yue.night' : 'yue.day', '.landscape', '.portrait');
}

function outfit(chapter:string) {
	if (chapter==='w05' || chapter==='w06') return 'festival';
	return chapter.startsWith('w') ? 'winter' : chapter==='a06' ? 'rain' : 'weekend';
}

/** The sprite a line brings on, if whoever says it is in the room. */
function entrance(chapter:string, {block,beat:{who,pose}}:Click, save:Save):Performer|undefined {
	if (!who) return;
	const face = pose || block.pose;
	if (seasonal(chapter)) {
		const {actor,remote} = stage(chapter,block,who,save);
		if (remote) return;
		if (actor) return {src:actor, kind:'cast'};
		if (who==='Yue') return {src:yueUrl(`/yue/v1/${outfit(chapter)}/${face}.webp`), kind:'yue'};
	} else if (chapter==='p01') {
		return who==='Yue' ? {src:yueUrl(`/yue/v1/${face}.png`), kind:'yue'} : undefined;
	} else if (!block.legacy && !/^(meet|photo|memory|walk|reason|office|key)$/.test(block.id)) return;
	const volunteer = volunteerArt(who);
	return volunteer && {src:expression(volunteer,face), kind:'volunteer'};
}

/** Whoever was last seen stays through narration and replies, until the place changes or they leave. */
export function performer(chapter:string, clicks:Click[], at:number, save:Save):Performer|undefined {
	const {scene} = clicks[at].block;
	if (clicks[at].block.id==='view') return;
	const place = backdrop(chapter,clicks[at].block,save).wide.desktop;
	for (let i=at; i>=0; i--) {
		const {block} = clicks[i];
		if (block.scene!==scene || backdrop(chapter,block,save).wide.desktop!==place) break;
		const found = entrance(chapter,clicks[i],save);
		if (found) return found;
		if (block.alone) return;
	}
	// Yue is on camera for the whole of a lesson.
	if (chapter==='p01' && (scene==='profile' || scene==='study')) return {src:yueUrl('/yue/v1/listen.png'), kind:'yue'};
}
