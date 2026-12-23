import { describe, expect, it } from 'vitest';
import { readdirSync, readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { arrange, catalog, compose, NAMES, onTop, sky, thumbnail, weather, wordFor, type Settings } from './room';
import art from './room-art.json';
import samples from './room-preview.json';
import story from './story-art.json';
import arrival from './arrival-art.json';
import winter from './winter-art.json';

const studio:Settings = {
	layout:{desk:'back_center',lamp:'desk_left',seat:'desk_front',books:'right',bed:'left'},
	visit:false,lamp:true,growth:0,droop:false,styles:{},atmosphere:''
};

describe('Blender artwork',()=>{
	it('ships every referenced WebP, with matching hash and filename case',()=>{
		expect(Object.keys(arrival).sort()).toEqual(['airport','metro','passage','printshop']);
		const files = new Set(JSON.stringify([art,samples,story,arrival,winter]).match(/\/world\/[^"]+\.webp/g));
		expect(files.size).toBeGreaterThan(500);
		const published = readdirSync('static/world', { recursive:true, encoding:'utf8' })
			.filter(path => /\.(webp|png|jpe?g)$/i.test(path))
			.map(path => '/world/' + path.replaceAll('\\', '/'));
		expect(new Set(published)).toEqual(files);
		for(const path of files){
			const data=readFileSync('static'+path);
			expect(data.toString('ascii',8,12)).toBe('WEBP');
			expect(path).toContain(createHash('sha256').update(data).digest('hex').slice(0,10));
		}
	});
	it('matches every layer and shadow to the lamp position and growth stage',()=>{
		for(const [night,lamp,socket,lighting] of [
			[false,true,'desk_left','day'], [true,false,'desk_right','night_off'],
			[true,true,'desk_left','night_lamp_left'],[true,true,'desk_right','night_lamp_right']
		] as const){
			for(const [growth,droop,stage] of [[0,false,'young'],[2,false,'growing'],[3,false,'mature'],[3,true,'droop']] as const){
				const layout={...studio.layout,lamp:socket,plant:'floor_left',scroll:'wall_left',rug:'center',renovation_trim:'trim'};
				const result=compose({...studio,layout,atmosphere:night?'clear_night':'',lamp,growth,droop});
				expect(result.layers).toHaveLength(night?11:10);
				expect(result.targets.map(t=>t.id).sort()).toEqual(Object.keys(layout).sort());
				for(const layer of result.layers)expect(layer.files.mobile).toMatch(new RegExp('/'+lighting+'/|/atmospheres/'));
				expect(result.layers.at(-1)?.files.desktop).toContain(stage);
			}
		}
		expect(compose({...studio,atmosphere:'clear_night',layout:{desk:'back_center'}}).layers[0].files.mobile).toContain('night_off');
	});
	it('keeps both rooms and all the styles usable',()=>{
		for(const visit of [true,false]){
			for(const atmosphere of ['',...Object.keys(weather[visit?'yue':'player'])]){
				const result=compose({...studio,visit,atmosphere});
				expect(result.targets).toHaveLength(5);
				expect(result.fallback.mobile).toBeTruthy();
				for(const layer of result.layers)expect(layer.files.desktop).toBeTruthy();
			}
		}
		for(const [id,entry] of Object.entries(catalog)){
			for(const night of [true,false]){
				const {category,sockets}=entry;
				const result=compose({...studio,atmosphere:night?'clear_night':'',
					...arrange(studio.layout,{},id,{place:category,slots:sockets,price:0})});
				expect(result.layers.some(l=>/world.x.(?!atmospheres)/.test(l.files.mobile))).toBe(true);
				expect(result.targets.map(t=>t.id)).toContain(category);
			}
			expect(NAMES[id]&&thumbnail(id)&&wordFor(entry.category,id===entry.category?{}:{[entry.category]:id}).example).toBeTruthy();
		}
	});
	it('makes room on the desk the way the server does',()=>{
		const slots=['desk_right','desk_left'];
		const vase=arrange(studio.layout,{},'vase',{place:'decor',slots,price:0});
		expect(vase.layout.decor).toBe('desk_right');
		const moved=arrange(vase.layout,vase.styles,'lantern',{place:'lamp',slots,price:0},'desk_right');
		expect(moved.layout).toMatchObject({lamp:'desk_right',decor:'desk_left'});
		const tea=arrange(moved.layout,moved.styles,'tea',{place:'tea',slots,price:0});
		expect(tea.layout).toMatchObject({lamp:'desk_right',tea:'desk_left'});
		expect(tea.layout.decor??tea.styles.decor).toBeUndefined();
	});
	it('marks a point on every object, even hollow ones',()=>{
		const [x,y]=onTop([[0,0],[1,0],[1,1],[.85,1],[.85,.2],[.15,.2],[.15,1],[0,1]]);
		expect(y<.2||x<.15||x>.85).toBe(true);
	});
	it('has a rendered sky for every hour of the year',()=>{
		for(let hour=0;hour<366*24;hour++){
			const name=sky(new Date(2028,0,1,hour));
			expect(!name||name in weather.player).toBe(true);
		}
		expect(weather.player[sky(new Date(2028,6,6,22))].night).toBe(true);
	});
});
