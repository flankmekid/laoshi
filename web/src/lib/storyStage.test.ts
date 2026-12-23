import { expect, test } from 'vitest';
import { performer } from './storyStage';
import type { Click } from './story';
import type { Block } from './world.svelte';

function click(who:string, scene:string, extra:Partial<Block>={}):Click {
	return {first:true, last:true, answer:'', beat:{who,pose:'',text:['x']},
		block:{id:'x',scene,beats:[],pose:'listen',choices:[],...extra}};
}

test('a speaker stays on stage through narration and replies', () => {
	const clicks = [click('Yue','study'),click('','study'),click('Me','study')];
	expect(performer('w04',clicks,2,{})?.src).toContain('/yue/v1/winter/listen.webp?v=');
	expect(performer('w04',[...clicks,click('','study',{alone:true})],3,{})).toBeUndefined();
});

test('nobody follows into the next place, and callers are not in the room', () => {
	const save = {volunteer:'Xu Ning'};
	expect(performer('w01',[click('Yue','studio'),click('','bar')],1,save)).toBeUndefined();
	expect(performer('a02',[click('Yue','studio')],0,save)).toBeUndefined();
});
