import art from './winter-art.json';
import locations from './arrival-art.json';
import { story, key } from './story-art.json';
import { souvenir } from './seasonArt';
import { backdrop } from './storyStage';
import { volunteerArt } from './volunteers';
import type { World } from './world.svelte';
import { yueUrl } from './yue/url';

export type Save = Pick<World,'cards'|'story_choices'|'question'|'volunteer'|'musician'|'gate_choice'|'disclosure'|'keepsakes'|'layout'|'visits'>;

export const SEASONS = ['Prologue','Autumn','Winter'];
export const season = (id:string) => id.startsWith('w') ? 2 : id.startsWith('a') ? 1 : 0;

/** Shown before a chapter is played, so nothing here gives it away. */
export const BLURBS:Record<string,string> = {
	p01: 'An application, a video that was never meant to go up, and a first lesson.',
	a01: 'Landing in Hangzhou. The bag is missing, and there are two east gates.',
	a02: 'The first night in an empty room, on nine percent battery.',
	a03: 'Yue has a door, a cupboard and legs. The first lesson without a screen.',
	a04: 'Somebody needs a quiet room, and everybody needs lunch.',
	a05: 'A Thursday card game, and the voice from the video.',
	a06: 'One photograph, two buses and a lot of rain.',
	w01: 'Everything has to be up on the wall by nine. It is sixteen minutes past eight.',
	w02: 'Show night at the jazz bar, and one song that stops too early.',
	w03: 'The corner shop has moved its shelves, and one small packet is missing.',
	w04: 'Yue’s printer is stuck on page 97. She has been meaning to say something.',
	w05: 'Dinner at Grandma’s. Nobody agrees on how many people are coming.',
	w06: 'The washing-up, then the courtyard.'
};

const SHOTS:Record<string,[id:string,scene:string]> = {
	p01:['start','study'], a01:['gate','gate'], a02:['start','studio'], a03:['start','study'], a04:['start','teahouse'],
	a05:['start','stall'], a06:['start','rain'], w01:['start','bar'], w02:['start','bar'], w03:['start','shop'],
	w04:['start','study'], w05:['start','family'], w06:['start','courtyard']
};
/** The painting behind a chapter on the title screen. The fireworks wait until they have been seen. */
export function cover(chapter:string, save:Save) {
	const seen = save.cards.some(card => card.id===chapter && card.complete);
	const [id,scene] = SHOTS[chapter];
	return backdrop(chapter, {id, scene:chapter==='w06' && seen ? 'fireworks' : scene}, save);
}

const OUTCOMES:Record<string,Record<string,string>> = {
	a02: {bedside:'You ate by the bed, with a parcel for a table.', window:'You ate at the window and helped get two rackets out of a tree.'},
	a04: {carry:'You owe the musician an evening at the back of the room.', record:'You held your breath for a clean recording.',
		green:'You had spring onion. Yue didn’t.', plain:'You ordered both bowls without spring onion.'},
	a05: {tea:'You served the tea.', plants:'You looked after the plants.', meal:'You stayed for supper.', watch:'You sat in on Grandma’s hand.'},
	a06: {picture:'You went back for one more picture and missed the bus.', bus:'You caught the early bus and hung the print before dark.'},
	w01: {rack:'You hung six prints and put the rest in a rack.', tables:'You put the photographs in the menu holders.'},
	w02: {repeat:'You suggested letting the guitar finish the song.', headphones:'You suggested headphones, and a different song on stage.'},
	w03: {sent:'You sent the photo home.', draft:'You left the photo in your drafts.', solo:'You kept the evening to yourself.',
		sour:'You remembered it as sour.', spicy:'You remembered it as spicy.'},
	w04: {dates:'You asked about your Saturdays.', page:'You asked for the next paragraph.'},
	w05: {kitchen:'You sat by the kitchen, where the crispy rice is.', bench:'You sat by the window.'},
	w06: {side:'You took Grandma’s side.', cover:'You covered for Yue.'}
};
/** What the player did in a chapter they have finished. */
export function recap(chapter:string, save:Save):string[] {
	if (chapter==='p01') return [
		save.disclosure==='tell' ? 'You told Yue about the video.' : save.disclosure==='quiet' ? 'You kept quiet about the video.' : '',
		save.question==='lake' ? 'You asked about West Lake.' : save.question ? 'You asked about her favorite food.' : ''
	].filter(Boolean);
	if (chapter==='a01') return [
		save.gate_choice==='wait' ? `You waited, and ${save.volunteer} found you by the print shop.`
			: save.gate_choice==='find' ? `You found ${save.volunteer} at the end of the bicycle passage.` : ''
	].filter(Boolean);
	if (chapter==='a03') return [save.question==='lake' ? 'You went to West Lake.' : 'You went for noodles.'];
	return (save.story_choices?.[chapter] ?? []).map(name => OUTCOMES[chapter]?.[name]).filter(Boolean);
}

export type Memory = { id:string; title:string; thumb:string; full:string };
function caption(chapter:string, save:Save) {
	const chose = (name:string) => save.story_choices?.[chapter]?.includes(name);
	switch (chapter) {
		case 'a02': return chose('bedside') ? 'A parcel for a nightstand' : 'Two rackets in the courtyard tree';
		case 'a03': return save.question==='lake' ? 'A saxophone across West Lake' : 'Bowls at the serving hatch';
		case 'a04': return chose('green') ? 'Two lids' : 'The quiet end of the courtyard';
		case 'a05': return 'The cup that waits';
		case 'a06': return chose('picture') ? 'The lake in the rain' : 'A marked bus ticket';
		case 'w01': return 'The best seat in the room';
		case 'w02': return chose('repeat') ? 'A repeat sign in pencil' : 'A new title, pasted on';
		case 'w03': return 'Card night rice';
		case 'w04': return chose('dates') ? 'Saturdays, circled in ink' : 'A strip from page 97';
		case 'w05': return 'The second photo';
	}
	return 'Green, in all the windows';
}
/** Every picture that can be kept, in story order. The ones still to come are empty. */
export function gallery(save:Save):(Memory|undefined)[] {
	const done = new Set(save.cards.filter(card => card.complete).map(card => card.id));
	const view = story['p01.window_memory'].image;
	const slots:(Memory|undefined)[] = [
		done.has('p01') ? {id:'window', title:'The view from Yue’s window', thumb:view.mobile, full:view.desktop} : undefined
	];
	const arrived = done.has('a01');
	const photo = volunteerArt(save.volunteer)?.photo;
	slots.push(arrived && photo ? {id:'gate', title:`${save.volunteer}, on the first day`, ...photo} : undefined);
	const place = save.gate_choice && locations[save.gate_choice==='wait' ? 'printshop' : 'passage'];
	slots.push(arrived && place ? {id:'landmark', title:save.gate_choice==='wait' ? 'The print shop' : 'The bicycle passage',
		thumb:place.mobile, full:place.desktop} : undefined);
	slots.push(arrived ? {id:'key', title:'The studio key', thumb:key[512], full:key[512]} : undefined);
	for (const {id} of save.cards.slice(2)) {
		const picture = done.has(id) ? souvenir(id,save) : undefined;
		slots.push(picture && {id, title:caption(id,save), ...picture});
	}
	const set = art.inserts['a05-celadon'];
	slots.push(save.keepsakes?.includes('celadon') ? {id:'celadon', title:'Six cups and a pot, from Grandma', ...set} : undefined);
	return slots;
}

export type Person = { name:string; role:string; line:string; portrait:string };
/** Everyone in the order they turn up. People the player has not met yet are empty. */
export function people(save:Save):(Person|undefined)[] {
	const done = (id:string) => save.cards.some(card => card.id===id && card.complete);
	const {volunteer,musician} = save;
	const ning = volunteer==='Xu Ning', tong = musician==='Chen Yutong';
	return [
		done('p01') ? {name:'Lin Yue', role:'Teacher and friend', portrait:yueUrl('/yue/v1/listen.png'),
			line:done('w04') ? 'Writing a novel, and wondering about Lyon. Your Saturdays are safe this term.'
				: 'She says five minutes. Allow forty.'} : undefined,
		done('a01') && volunteer ? {name:volunteer, role:'Campus volunteer', portrait:volunteerArt(volunteer)!.neutral,
			line:ning ? (done('a06') ? 'Has a photo of every sign on her street, including the ones that are gone.' : 'Knows every bakery in Hangzhou. Can’t tell you which one she’s at.')
				: (done('a06') ? 'Sent the application. Kept the thumb in.' : 'His thumb is in most of his photos. He’s thinking about an exchange.')} : undefined,
		done('a03') ? {name:'Lin Xia', role:'Yue’s friend from school', portrait:art.cast['lin-xia'][0],
			line:'Puts on exhibitions. If you’re standing near one, you’re helping.'} : undefined,
		done('a04') && musician ? {name:musician, role:tong ? 'Architecture student, singer' : 'Musician', portrait:art.cast[tong ? 'chen-yutong' : 'chen-yu'][0],
			line:tong ? 'Draws rooms and writes songs in the margins of them.' : 'Can tell you how long a fridge hums for.'} : undefined,
		done('a05') ? {name:'Grandma', role:'Runs the tea stall', portrait:art.cast.grandma[0],
			line:'Cards on Thursdays. You owe her two points, probably.'} : undefined
	];
}

export type Place = { name:string; note:string; image:string; href?:string; visit?:boolean };
export function places(save:Save):Place[] {
	const list:Place[] = [];
	if (save.layout) list.push(
		{name:'Your studio', note:'Look around and decorate', image:story['a01.arrival.v'].image.mobile, href:'/apartment'},
		{name:'Yue’s study', note:'Drop in', image:story['yue.day.landscape'].image.mobile, href:'/apartment?visit=yue'});
	if (save.cards.some(card => card.id==='a05' && card.complete)) list.push(
		{name:'Grandma’s stall', image:art.backgrounds['a05-tea-stall'].mobile, visit:true,
			note:save.keepsakes?.includes('celadon') ? 'The tea is on' : `Helped with ${save.visits?.length ?? 0} of 3 things`});
	list.push({name:'Friendship', note:'You and Yue', image:story['p01.window_memory'].image.mobile, href:'/friendship'});
	return list;
}
