import art from './room-art.json';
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
	layout:Design; night:boolean; visit:boolean; lamp:boolean; growth:number; droop:boolean;
	variants:Design; atmosphere:string;
};
export function compose({layout,night,visit,lamp,growth,droop,variants,atmosphere}:Settings) {
	const room = visit ? 'yue' : 'player';
	const sky = weather[room][atmosphere];
	const dark = night && !sky;
	const slot = layout.lamp;
	const lighting = !dark ? 'day' : lamp && slot ?
		(slot === 'desk_right' ? 'night_lamp_right' : 'night_lamp_left') : 'night_off';
	const layers:Piece[] = [];
	const targets:{id:string;hit:number[][][]}[] = [];
	const study = art.yue[dark?'night':'day'];
	const fallback = sky?.fallback ?? (visit ? study.image : art.starter_fallback[dark?'night_lamp_left':'day']);
	const anchors:Record<string,number[]> = art.anchors[room];
	const steam = anchors[visit ? 'steam.mug' : 'steam.tea.'+layout.tea+'.spout'];
	if (visit) {
		layers.push({files:study.image});
		for (const [id,spot] of Object.entries(study.hotspots)) targets.push({id,hit:spot.hit});
	} else {
		const stage = droop ? 'droop' : growth >= 3 ? 'mature' : growth >= 2 ? 'growing' : 'young';
		const base = art.layers.filter(l=>l.lighting===lighting && (!l.stage || l.stage===stage))
			.sort((a,b)=>a.order-b.order);
		for (const id of ['shell','renovation_trim','curtain','scroll','rug','bed','desk','lamp','tea','books','seat','plant']) {
			const variant = catalog[variants[id]];
			let piece:Piece | undefined;
			if (variant) {
				const socket = id==='tea' ? (slot==='desk_right'?'desk_left':'desk_right') :
					layout[id] || variant.sockets[0];
				piece = variant.layers[socket][lighting];
			} else if (id==='shell' || layout[id]) {
				piece = base.find(l=>l.item===id && (!l.socket || l.socket===layout[id]));
			}
			if (!piece) continue;
			layers.push(piece);
			if (piece.hit) targets.push({id,hit:piece.hit});
		}
		if (lighting.startsWith('night_lamp') && variants.lamp)
			layers.push(light[variants.lamp+'.'+slot]);
	}
	if (sky) layers.push(sky.window_plate,sky.light_overlay);
	const window = [0,1,2,3].map(i=>anchors['window.'+i].map(v=>v*100+'%').join(' ')).join(',');
	return {layers,targets,fallback,steam,window};
}
