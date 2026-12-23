import { expect, test } from 'vitest';
import { opensPage, pieces, readings, rest, transcript, tune } from './story';
import type { Beat, Block, Run } from './world.svelte';

const say = (text:Beat['text'], who=''):Beat => ({who,pose:'',text});
const block = (id:string, beats:Beat[], extra:Partial<Block>={}):Block =>
	({id,scene:'study',beats,pose:'listen',choices:[['Continue','x']],...extra});

test('a run reads as one list of clicks, resuming at the first unread block', () => {
	const run:Run = {replay:false,
		history:[{block:block('ask',[say(['One.']),say(['Two?'])]),answer:'Yes'}],
		blocks:[block('now',[say(['Three.'])]),block('later',[say(['Four.']),say(['Five.'])])]};
	const {start,clicks} = transcript(run);
	expect(clicks.map(c => c.beat.text[0])).toEqual(['One.','Two?','Three.','Four.','Five.']);
	expect(clicks.map(c => c.answer)).toEqual(['','Yes','','','']);
	expect(start).toBe(2);
	expect(clicks.map(c => c.first)).toEqual([true,false,true,true,false]);
});

test('the page turns for a new place or picture and never inside a block', () => {
	const {clicks} = transcript({replay:false,history:[],blocks:[
		block('a',[say(['1']),say(['2'])]), block('b',[say(['3'])]), block('c',[say(['4'])],{scene:'lake'})]});
	expect(opensPage(clicks[0],clicks[1],true)).toBe(false);
	expect(opensPage(clicks[1],clicks[2],false)).toBe(false);
	expect(opensPage(clicks[1],clicks[2],true)).toBe(true);
	expect(opensPage(clicks[2],clicks[3],false)).toBe(true);
});

test('pinyin sits above its own character, with erhua and punctuation left whole', () => {
	expect(readings(['在这儿！','Zài zhèr!',''])).toEqual([
		{char:'在',sound:'Zài'},{char:'这儿',sound:'zhèr'},{char:'！',sound:undefined}]);
	expect(readings(['东门','dōngmén',''])).toEqual([{char:'东门',sound:'dōngmén'}]);
});

test('speech is quoted and typed one character at a time across languages', () => {
	const {list,length} = pieces(say(['Oh, ',['你好','Nǐ hǎo','hello'],'.'],'Yue'));
	expect(list.map(p => p.from)).toEqual([0,1,5,7,8]);
	expect(length).toBe(9);
	expect(pieces(say(['Quiet.'])).length).toBe(6);
	expect(rest(say(['x'.repeat(200)]))).toBeGreaterThan(rest(say(['Oh.'])));
});

test('music drops out for performances and the window memory', () => {
	const at = (chapter:string,id:string,scene:string) => tune(chapter,block(id,[],{scene}));
	expect(at('p01','view','window')).toBeUndefined();
	expect(at('a04','record','courtyard')).toBeUndefined();
	expect(at('w06','sky_1','fireworks')).toBeUndefined();
	expect(at('a05','start','stall')).toBe('shenyang');
	expect(at('a06','ticket_1','rain')).toBe('water-lily');
});
