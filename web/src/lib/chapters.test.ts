import { expect, it } from 'vitest';
import { BLURBS, cover, gallery, people, places, recap, type Save } from './chapters';

const IDS = Object.keys(BLURBS);
const after = (count:number, extra:Partial<Save>={}):Save => ({
	cards:IDS.map((id,i) => ({id, lesson:'', title:id, ready:i<=count, unlocked:i<=count, complete:i<count, learned:false, hits:0, missing:[]})),
	volunteer:'Xu Ning', question:'lake', gate_choice:'wait', disclosure:'tell', ...extra
});

it('has a painting for every chapter and keeps the fireworks for later', () => {
	for (const id of IDS) for (const {mobile,desktop} of Object.values(cover(id,after(0)))) expect(mobile && desktop).toBeTruthy();
	expect(cover('w06',after(12))).not.toEqual(cover('w06',after(13)));
});

it('fills memories and people only as they are met', () => {
	const met = (save:Save) => [gallery(save).filter(Boolean).length, people(save).filter(Boolean).length];
	expect(met(after(0))).toEqual([0,0]);
	expect(met(after(2))).toEqual([4,2]);
	expect(met(after(13,{musician:'Chen Yu',keepsakes:['celadon']}))).toEqual([gallery(after(0)).length,5]);
});

it('recalls the answers that were given', () => {
	const save = after(4,{story_choices:{a04:['carry','plain']}});
	expect(recap('p01',save)).toHaveLength(2);
	expect(recap('a01',save)[0]).toContain('Xu Ning');
	expect(recap('a04',save)).toHaveLength(2);
	expect(recap('a05',save)).toEqual([]);
});

it('opens places as the story reaches them', () => {
	const names = (save:Save) => places(save).map(place => place.name);
	expect(names(after(0))).toEqual(['Friendship']);
	expect(names(after(7,{layout:{}}))).toHaveLength(4);
});
