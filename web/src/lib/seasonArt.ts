import art from './winter-art.json';
import type { Block, World } from './world.svelte';

type Plate = keyof typeof art.backgrounds;
type Detail = keyof typeof art.inserts;
type Cast = keyof typeof art.cast;
type Shot = Pick<Block,'id'|'scene'>;
type Save = Pick<World,'story_choices'|'question'|'volunteer'|'musician'>;
const firstNight = (save:Save) => save.story_choices?.a02?.includes('bedside')?'a02-bedside':'a02-window';
const ticket = (save:Save) => save.volunteer==='Xu Ning'?'a06-ticket-ning':'a06-ticket-haoran';
const program = (save:Save) => save.story_choices?.w02?.includes('repeat')?'w02-repeat':'w02-headphones';

// Scene boundaries are independent of the ambient sound. Keep the original arrival
// pictures for the two routes back to the gate and for the unpacked daytime studio.
function location(chapter:string, {scene,id}:Shot, save:Save):Plate|undefined {
	switch(chapter) {
		case 'a02':
			if(scene==='office') return 'a02-residence-office';
			return /^(morning|end|case_)/.test(id) ? undefined : 'a02-first-night';
		case 'a03':
			if(scene==='lake') return 'a03-west-lake';
			if(scene==='shop') return 'a03-noodle-shop';
			return /^(start|frame|yes|another|door_\d+|pitch|print_\d+|framepick|streetprint|handprint|same|flyer|reply|thread_\d+)$/.test(id)
				?'a03-doorway':'a03-shared-desk';
		case 'a04':
			if(/^(bowls_ok|carry|hand_|crossed|pocket|record|arch_|measure_[56])/.test(id)) return 'a04-arch';
			if(/^(lunch$|here|counter_|number|people|two|garnish|green|plain|bowls)/.test(id)) return 'a03-noodle-shop';
			return 'a04-teahouse';
		case 'visit': case 'a05': return 'a05-tea-stall';
		case 'a06':
			if(scene==='bar') return 'a06-bar-scout';
			if(scene==='copyshop') return 'a06-copy-shop';
			if(scene==='studio') return 'a02-first-night';
			return id==='bus'||id.startsWith('ticket_')?'a06-rain-bus':'a06-lake-rain';
		case 'w01': return scene==='bar'?'w01-setup':undefined;
		case 'w02':
			if(id==='end'||/^apology_[5-7]$/.test(id)) return 'w02-window-seat';
			return save.story_choices?.w01?.includes('tables')?'w02-show-tables':'w02-show-rack';
		case 'w03': return scene==='shop'?'w03-last-shop':scene==='stall'?'a05-tea-stall':'a02-first-night';
		case 'w04': return 'w04-page-97';
		case 'w05': return 'w05-grandma-dinner';
		case 'w06':
			if(scene==='courtyard') return 'w06-courtyard';
			if(scene==='fireworks') return 'w06-fireworks';
			if(id==='end') return 'w06-last-hand';
			if(/^(towels_[456]|go|rack_|sink|dishes_|comic|rescue|spoon|shout|long|cover|lid)/.test(id)) return 'w06-kitchen';
			return 'w05-grandma-dinner';
	}
}

function detail(chapter:string,id:string,save:Save):Detail|undefined {
	if(id==='parcel'||id==='note') return 'a05-celadon';
	switch(chapter+'.'+id){
		case 'a02.bedside': return 'a02-bedside';
		case 'a02.window': return 'a02-window';
		case 'a03.framepick': case 'a03.same': return 'a03-prints';
		case 'a04.bowls': case 'a04.bowls_hint': return 'a04-lids';
		case 'a05.empty': case 'a05.pour': return 'a05-cards';
		case 'a05.waitcup_2': case 'a05.waitcup_3':
		case 'a05.done': case 'visit.done': return 'a05-chipped-cup';
		case 'a06.ticket_4': return ticket(save);
		case 'w01.frame_ok': case 'w01.floor_8': case 'w01.grease': return 'w01-seating-plan';
		case 'w02.fold': return save.musician==='Chen Yutong'?'w02-sketchbook':undefined;
		case 'w02.repeat': case 'w02.repeatmark_1': return 'w02-repeat';
		case 'w02.headphones': case 'w02.phones_1': return 'w02-headphones';
		case 'w03.kind_ok': case 'w03.angle': case 'w03.label_reply': return firstNight(save);
		case 'w03.card_3': case 'w03.recipe': case 'w03.recipe_ok': return 'w03-recipe';
		case 'w04.term': case 'w04.term_ok': case 'w04.saturday': case 'w04.saturday_ok': return 'w04-calendar';
		case 'w04.strip': case 'w04.grammar_8': case 'w04.keep': return 'w04-manuscript';
		case 'w05.landing_4': return save.story_choices?.w04?.includes('dates')?'w04-calendar':'w04-manuscript';
		case 'w05.tin': case 'w05.shutter_5': return 'w05-photo-timer';
		case 'w06.rescue': return 'w06-red-boat';
		case 'w06.spoon': return 'w06-spoon';
		case 'w06.ask': return program(save);
		case 'w06.cards_5': case 'w06.chipped': return 'a05-chipped-cup';
	}
}

const people: Record<string,Cast> = {
	'Chen Yu':'chen-yu','Chen Yutong':'chen-yutong',Grandma:'grandma',Xia:'lin-xia'
};
// Each sheet pair has six cells in the order specified by its art brief.
const expressions:Record<string,Record<string,number>> = {
	a03: {frame:1,another:2,door_1:3,door_4:2,print_3:1,handprint:2,streetprint:2,flyer:1,thread_1:4,thread_5:2},
	a04: {noise:3,measure_2:2,margin:1,margin_answer:2,measure_4:3,hand_2:1,hand_4:3,hand_6:2,record:1,arch_2:1,arch_5:5},
	a05: {chalk_4:2,cup:1,bag:4,hear:3,voice_1:1,shoots:4,voice_3:2,waitcup_7:2,pour:1,game_2:3,game_8:1},
	visit: {},
	a06: {glass:1,glass_ok:4,audition_2:3,audition_5:3,audition_7:1},
	w01: {layout_4:1,layout_6:3,layout_8:4,coat_ok:3,plan:1,frame:1,grease:2},
	w02: {doors_1:3,doors_3:1,doors_7:1,favor:1,visible:2,quiet_2:3,stop:4,fold:4,
		fault_2:4,fault_4:4,fault_5:4,fault_6:4,fault_7:4,program:5,decide_1:5,decide_4:3,
		decide_6:2,repeat:5,repeatmark_2:2,repeatmark_4:1,headphones:5,phones_3:1,
		phones_5:2,permission:4,sorry:5,answer:5,apology_1:5,apology_2:5},
	w03: {bowl_1:1,bowl_5:4,bowl_7:3,taste:3,vinegar_1:1,oil_1:1,worse:3,card_1:1,card_3:2,card_5:4,recipe:1},
	w05: {landing_5:1,few:3,eat:2,names_1:1,names_5:3,names_6:1,one:2,two:2,lift:2,guest:1,
		count:3,crisp_2:2,coat_2:1,coat_4:5,recognize_5:2,taste:3,more:1,less:2,credit_end:5,group_2:1},
	w06: {towels_2:1,go:2,rack_2:3,rack_5:4,sink:1,shout:4,long:3,forty:4,wait_3:1,wait_5:2,
		wait_7:1,yes:5,bag_1:3,bag_end:4,bag_3:4,colour_1:5,colour_3:1,stool:1,stand:2,cards_4:2}
};
const jobs:Record<string,number>={job:2,tea:1,steep_1:3,plants:1,leaves_2:2,meal:1,chalkphoto_2:1,chalkphoto_4:4};

export function stage(chapter:string,line:Shot,who:string,save:Save){
	const {id}=line;
	const bg=location(chapter,line,save);
	const insert=detail(chapter,id,save);
	const person=people[who];
	// Voice notes, incoming messages and off-screen calls don't put an actor in the room.
	const remote=chapter==='a02'||(chapter==='a03'&&/^(reply|thread_[1-5]|late_6|end)$/.test(id))
		||(chapter==='a06'&&((person==='lin-xia'&&line.scene!=='bar')||line.scene==='studio'))
		||(chapter==='w01'&&person==='lin-xia')
		||(chapter==='w03'&&line.scene!=='stall')||id==='spring';
	const face=expressions[chapter]?.[id]??jobs[id]??0;
	return {bg:bg&&art.backgrounds[bg], insert:insert&&art.inserts[insert], remote,
		actor:person&&!remote?art.cast[person][face]:undefined};
}

/** The picture that stands for a finished chapter among the memories. */
export function souvenir(id:string,save:Save):{thumb:string;full:string}|undefined {
	const picks=save.story_choices??{};
	const scene=(name:Plate) => ({thumb:art.backgrounds[name].mobile,full:art.backgrounds[name].desktop});
	switch(id){
		case 'a02': return art.inserts[firstNight(save)];
		case 'a03': return scene(save.question==='lake'?'a03-west-lake':'a03-noodle-shop');
		case 'a04': return picks.a04?.includes('green')?art.inserts['a04-lids']:scene('a04-arch');
		case 'a05': return art.inserts['a05-cards'];
		case 'a06': return picks.a06?.includes('bus')?art.inserts[ticket(save)]:scene('a06-lake-rain');
		case 'w01': return art.inserts['w01-seating-plan'];
		case 'w02': return art.inserts[program(save)];
		case 'w03': return art.inserts['w03-recipe'];
		case 'w04': return art.inserts[picks.w04?.includes('dates')?'w04-calendar':'w04-manuscript'];
		case 'w05': return art.inserts['w05-photo-timer'];
		case 'w06': return scene('w06-fireworks');
	}
}
