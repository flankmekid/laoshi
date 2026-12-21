import { describe, expect, it } from 'vitest';
import { readdirSync, readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { catalog, compose, weather, type Settings } from './room';
import art from './room-art.json';
import samples from './room-preview.json';
import story from './story-art.json';
import arrival from './arrival-art.json';
import winter from './winter-art.json';

const studio:Settings = {
	layout:{desk:'back_center',lamp:'desk_left',seat:'desk_front',books:'right',bed:'left'},
	visit:false,night:false,lamp:true,growth:0,droop:false,variants:{},atmosphere:''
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
				const result=compose({...studio,layout,night,lamp,growth,droop});
				expect(result.layers).toHaveLength(10);
				expect(result.targets.map(t=>t.id).sort()).toEqual(Object.keys(layout).sort());
				for(const layer of result.layers)expect(layer.files.mobile).toContain('/'+lighting+'/');
				expect(result.layers.at(-1)?.files.desktop).toContain(stage);
			}
		}
		expect(compose({...studio,night:true,layout:{desk:'back_center'}}).layers[0].files.mobile).toContain('night_off');
	});
	it('keeps both visit views and all the preview styles usable',()=>{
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
				const variants={[entry.category==='decor'?'tea':entry.category]:id};
				const result=compose({...studio,night,variants});
				expect(result.layers.some(l=>l.files.mobile.includes('/world/x/'))).toBe(true);
			}
		}
	});
});
