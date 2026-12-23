import art from './room-art.json';
import { backgrounds } from './winter-art.json';
import { story } from './story-art.json';
import type { Good } from './world.svelte';
import samples from './room-preview.json';

type Images = { desktop:string; mobile:string };
type Piece = { files:Images; crop?:number[]; hit?:number[][][] | null };
type Catalog = {category:string; sockets:string[]; thumbnail:Record<string,string>;
	layers:Record<string,Record<string,Piece>>};
type Weather = {window_plate:Piece; light_overlay:Piece; fallback:Images; night:boolean};
export const catalog:Record<string,Catalog> = samples.catalog;
const light:Record<string,Piece> = samples.lamp_light;
export const weather:Record<string,Record<string,Weather>> = samples.atmospheres;
export const words:Record<string,typeof art.dictionary.bed> = art.dictionary;
export const icons:Record<string,Record<string,string>> = art.items;
export const studyItems = Object.keys(art.yue.day.hotspots);
export type Design = Record<string,string>;
export type Settings = {
	layout:Design; styles:Design; visit:boolean; lamp:boolean; growth:number; droop:boolean;
	atmosphere:string;
};
export function compose({layout,styles,visit,lamp,growth,droop,atmosphere}:Settings) {
	const room = visit ? 'yue' : 'player';
	const sky = weather[room][atmosphere];
	const dark = !!sky?.night;
	const slot = layout.lamp;
	const lighting = !dark ? 'day' : lamp && slot ?
		(slot === 'desk_right' ? 'night_lamp_right' : 'night_lamp_left') : 'night_off';
	const layers:Piece[] = [];
	const targets:{id:string;hit:number[][][]}[] = [];
	const study = art.yue[dark?'night':'day'];
	const fallback = visit ? study.image : art.starter_fallback[dark?'night_lamp_left':'day'];
	const anchors:Record<string,number[]> = art.anchors[room];
	const steam = anchors[visit ? 'steam.mug' : 'steam.tea.'+layout.tea+'.spout'];
	if (visit) {
		layers.push({files:study.image});
		if (sky) layers.push(sky.window_plate);
		for (const [id,spot] of Object.entries(study.hotspots)) targets.push({id,hit:spot.hit});
	} else {
		const stage = droop ? 'droop' : growth >= 3 ? 'mature' : growth >= 2 ? 'growing' : 'young';
		const base = art.layers.filter(l=>l.lighting===lighting && (!l.stage || l.stage===stage))
			.sort((a,b)=>a.order-b.order);
		for (const id of ['shell','renovation_trim','curtain','scroll','rug','bed','desk','lamp','tea','decor','books','seat','plant']) {
			if (id!=='shell' && !layout[id]) continue;
			const piece = catalog[styles[id]??id]?.layers[layout[id]][lighting]
				?? base.find(l=>l.item===id && (!l.socket || l.socket===layout[id]));
			if (!piece) continue;
			layers.push(piece);
			// The view belongs behind the curtains, the lamp and everything else near the window.
			if (sky && id==='shell') layers.push(sky.window_plate);
			if (piece.hit) targets.push({id,hit:piece.hit});
		}
		if (lighting.startsWith('night_lamp') && styles.lamp)
			layers.push(light[styles.lamp+'.'+slot]);
	}
	// Night has renders of its own, so only the daytime moods need tinting.
	if (sky && !dark) layers.push(sky.light_overlay);
	const window = [0,1,2,3].map(i=>anchors['window.'+i].map(v=>v*100+'%').join(' ')).join(',');
	return {layers,targets,fallback,steam,window};
}

type Word = Pick<typeof art.dictionary.bed,'display'|'pinyin'|'gloss'|'example'|'example_en'>;
const word = (display:string,pinyin:string,gloss:string,example:string,example_en:string):Word =>
	({display,pinyin,gloss,example,example_en});
const chair = word('椅子','yǐzi','chair','这把椅子很舒服。','This chair is very comfortable.');
/** Styles that are a different thing from the plain furniture, so they have a word of their own. */
const styleWords:Record<string,Word> = {
	chair_wooden:chair, chair_upholstered:chair,
	pothos:word('绿萝','lǜluó','pothos','绿萝长得很快。','Pothos grows quickly.'),
	bonsai:word('盆景','pénjǐng','bonsai','这个盆景很小。','This bonsai is very small.'),
	bamboo:word('竹子','zhúzi','bamboo','我喜欢竹子。','I like bamboo.'),
	lantern:word('灯笼','dēnglong','lantern','灯笼很亮。','The lantern is bright.'),
	photo_frame:word('相框','xiàngkuàng','photo frame','相框里有一张照片。','There is a photo in the frame.'),
	calligraphy:word('书法','shūfǎ','calligraphy','她的书法很漂亮。','Her calligraphy is beautiful.'),
	vase:word('花瓶','huāpíng','vase','花瓶在书桌上。','The vase is on the desk.'),
	textbooks:word('课本','kèběn','textbook','这是我的中文课本。','This is my Chinese textbook.'),
	novels:word('小说','xiǎoshuō','novel','我喜欢看小说。','I like reading novels.'),
	dictionaries:word('词典','cídiǎn','dictionary','我的词典很重。','My dictionary is heavy.'),
	curtain:word('窗帘','chuānglián','curtain','请打开窗帘。','Please open the curtains.')
};
export const wordFor = (place:string,styles:Design) => styleWords[styles[place]??place] ?? words[place];

export const NAMES:Design = {
	desk:'Study desk', desk_minimal:'Minimal desk', desk_traditional:'Traditional desk',
	seat:'Stool', chair_wooden:'Wooden chair', chair_upholstered:'Upholstered chair',
	bed:'Green bedding', bed_cream:'Cream bedding', bed_navy:'Navy bedding', books:'Bookshelf',
	rug:'Plain rug', rug_woven:'Woven rug', rug_patterned:'Patterned rug',
	plant:'Potted plant', pothos:'Pothos', bamboo:'Bamboo', bonsai:'Bonsai',
	lamp:'Globe lamp', lamp_modern:'Modern lamp', lantern:'Lantern',
	tea:'Grandma’s tea set', photo_frame:'Framed photo', novels:'Novels', vase:'Vase', textbooks:'Textbooks', dictionaries:'Dictionaries',
	scroll:'Hanging painting', calligraphy:'Calligraphy', curtain:'Curtains', renovation_trim:'Wooden window frame'
};
export const thumbnail = (id:string) => (catalog[id]?.thumbnail ?? icons[id])[256];
export const SHELVES:[string,string[]][] = [
	['Furniture',['bed','desk','seat']], ['Desk',['lamp','tea','decor']],
	['Floor',['rug','plant']], ['Walls',['scroll','curtain','renovation_trim']]
];

/** Where things end up once `id` is placed. The server applies the same rules when it saves. */
export function arrange(layout:Design,styles:Design,id:string,{place,slots}:Good,wanted='') {
	const next = {layout:{...layout},styles:{...styles}};
	const taken = Object.keys(layout).filter(key => key!==place).map(key => layout[key]);
	const slot = wanted || layout[place] || slots.find(s => !taken.includes(s)) || slots.find(s => s!==layout.lamp)!;
	const other = Object.keys(layout).find(key => key!==place && layout[key]===slot);
	if (other && layout[place]) next.layout[other] = layout[place];
	else if (other) { delete next.layout[other]; delete next.styles[other]; }
	next.layout[place] = slot;
	if (id===place) delete next.styles[place];
	else next.styles[place] = id;
	return next;
}

/** The light for a moment of the learner's own day. About one day in five is wet. */
export function sky(now:Date) {
	const hour = now.getHours(), month = now.getMonth();
	const wet = (now.getDate()*7+month*3)%5===0;
	if (hour<6 || hour>=19) return wet ? 'rain_night' : 'clear_night';
	if (wet) return hour<11 ? 'overcast_morning' : 'rain_afternoon';
	if (hour>=17) return 'sunset';
	return ['winter','winter','spring','spring','spring','','','','autumn','autumn','autumn','winter'][month];
}
function inside([x,y]:number[],shape:number[][]) {
	return shape.reduce((within,[x1,y1],i) => {
		const [x2,y2] = shape.at(i-1)!;
		return (y1>y)!==(y2>y) && x<(x2-x1)*(y-y1)/(y2-y1)+x1 ? !within : within;
	},false);
}
/** A point on the thing itself, near the middle of its upper half. Its outline may be hollow or bent. */
export function onTop(shape:number[][]) {
	const xs = shape.map(([x]) => x), ys = shape.map(([,y]) => y);
	const left = Math.min(...xs), width = Math.max(...xs)-left, top = Math.min(...ys), height = Math.max(...ys)-top;
	const steps = [.5,.4,.6,.3,.7,.2,.8,.1,.9];
	for (const down of [.35,.25,.45,.15,.55,.65,.75]) for (const across of steps) {
		const point = [left+width*across,top+height*down];
		if (inside(point,shape)) return point;
	}
	return shape[0];
}

/** A small picture of a room in a given light. */
export const postcard = (room:string,atmosphere:string) => (weather[room][atmosphere]?.fallback
	?? (room==='yue' ? art.yue.day.image : art.starter_fallback.day)).mobile;
/** The view around the room. */
export function outside(atmosphere:string) {
	if (atmosphere==='clear_night') return story['p01.window_night'].image;
	if (atmosphere==='sunset') return story['p01.window_memory'].image;
	const wet = atmosphere.startsWith('rain') || atmosphere==='overcast_morning';
	return backgrounds[wet ? 'a06-lake-rain' : 'a03-west-lake'];
}
