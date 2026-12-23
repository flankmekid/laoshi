import { expect, test } from 'vitest';
import { stage, souvenir } from './seasonArt';
import art from './winter-art.json';

const shot = (id:string, scene='bar') => ({id,scene});

test('every supporting character has six distinct expressions', () => {
	expect(Object.keys(art.cast)).toHaveLength(4);
	for (const poses of Object.values(art.cast)) expect(new Set(poses).size).toBe(6);
});

test('the bus ticket and memory match the volunteer', () => {
	for (const [volunteer,key] of [['Xu Ning','a06-ticket-ning'],['Lin Haoran','a06-ticket-haoran']] as const) {
		const save = {volunteer,story_choices:{a06:['bus']}};
		expect(stage('a06',shot('ticket_4','lake'),volunteer,save).insert).toBe(art.inserts[key]);
		expect(souvenir('a06',save)).toBe(art.inserts[key]);
	}
});

test('the sketchbook appears only for the musician who draws', () => {
	expect(stage('w02',shot('fold'),'',{musician:'Chen Yutong'}).insert).toBe(art.inserts['w02-sketchbook']);
	expect(stage('w02',shot('fold'),'',{musician:'Chen Yu'}).insert).toBeUndefined();
});

test('winter recalls the chosen arrangement and program', () => {
	const save = {story_choices:{w01:['tables'],w02:['repeat']}};
	expect(stage('w02',shot('doors_1'),'',save).bg).toBe(art.backgrounds['w02-show-tables']);
	expect(stage('w02',shot('doors_1'),'',{}).bg).toBe(art.backgrounds['w02-show-rack']);
	expect(stage('w06',shot('ask'),'',save).insert).toBe(art.inserts['w02-repeat']);
	expect(souvenir('w02',save)).toBe(art.inserts['w02-repeat']);
	expect(stage('w06',shot('ask'),'',{}).insert).toBe(art.inserts['w02-headphones']);
});
