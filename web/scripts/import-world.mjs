// Run from web after Claude exports both packs. Only public, referenced WebPs are copied.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname } from 'node:path';
import { createHash } from 'node:crypto';

const base = '../art/production/';
const sources = { 'v2.4': 'v2.4', x: 'experimental' };
const root = id => base + sources[id] + '/runtime';
const read = id => JSON.parse(readFileSync(root(id) + '/world/' + id + '/manifest.json','utf8'));
const m = read('v2.4'), x = read('x');
const assets = new Map();
function compact(_, value) {
	if (!value?.url) return value;
	const { url, sha256, bytes } = value;
	const match = /^\/world\/(v2\.4|x)\/[a-z0-9_/-]+\.([a-f0-9]{10})\.webp$/i.exec(url);
	if (!match || !sha256.startsWith(match[2])) throw Error(url);
	const data = readFileSync(root(match[1]) + url);
	if (data.length !== bytes || createHash('sha256').update(data).digest('hex') !== sha256)
		throw Error('Invalid asset: ' + url);
	assets.set(url, data);
	return url;
}
const { masks, ...story } = m.story;
const painted = JSON.parse(readFileSync(root('v2.4')+'/world/v2.4/painted.json','utf8'));
function asset(id) {
	if (!painted[id]?.url) throw Error('Missing painted art: '+id);
	return painted[id];
}
for (const shot of ['wide','close']) for (const view of ['v','p']) {
	const id = shot+'-'+view;
	story['gate.'+shot+'.'+view] = {image:{desktop:asset(id+'-desktop'),mobile:asset(id+'-mobile')}};
}
const cast = Object.fromEntries(['Lin Haoran','Xu Ning'].map(name => {
	const id = name.toLowerCase().replace(' ','_');
	const keys = ['neutral','delighted','amused','surprised','concerned','annoyed','contact','photo'];
	return [name,Object.fromEntries(keys.map(key=>[key,asset(id+'-'+key)]))];
}));
const map = {images:{1024:asset('map-1024'),2048:asset('map-2048')},
	anchors:{yue_study:[.26,.62],studio:[.59,.62],campus:[.77,.47]}};
const { layers, starter_fallback } = m.rooms.player;
const yue = Object.fromEntries(Object.entries(m.rooms.yue.lightings).map(([key,{image,hotspots}])=>[key,{image,hotspots}]));
const packs = {
	'story-art': { story, map, cast, key:m.items.studio_key },
	'room-art': { layers, starter_fallback, yue, dictionary:m.dictionary, items:m.items,
		anchors:{player:x.animation.player.anchors,yue:x.animation.yue.anchors} },
	'room-preview': { catalog:x.catalog, atmospheres:x.atmospheres, lamp_light:x.lamp_light }
};
const output = Object.entries(packs).map(([name,data])=>[name,JSON.stringify(data,compact)]);
for (const [url, data] of assets) {
	mkdirSync(dirname('static'+url), {recursive:true});
	writeFileSync('static'+url,data);
}
for (const [name,data] of output) writeFileSync('src/lib/'+name+'.json', data+'\n');
console.log(assets.size, 'verified images');
