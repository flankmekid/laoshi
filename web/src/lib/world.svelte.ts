import { postJson, ApiError } from './api';
import { sync } from './offline/sync.svelte';
import { auth } from './auth.svelte';

export type Profile = {
	preferred:string; chinese:string; pronouns:string; country:string; motivation:string;
	background:string; pair:string; friendship:boolean; detail:string
};
export const initial: Profile = { preferred:'', chinese:'', pronouns:'', country:'', motivation:'',
	background:'', pair:'random', friendship:true, detail:'normal' };
export type Line = { speaker:string; zh:string; py:string; en:string; choices:[string,string][];
	inline?:{before:string; meaning:string; after:string}; listening?:boolean;
	pose:string; scene:string; id?:string; card?:string; cue?:'stamp'|'letter'|'tap'|'reveal' };
export type World = {
	revision:number; coins:number; profile?:Profile; volunteer?:string; home?:string; saver?:boolean;
	cards:{id:string; lesson:string; title:string; ready:boolean; unlocked:boolean; complete:boolean;
		learned:boolean; hits:number; missing:string[]}[];
	runs:Record<string,{line:Line; replay:boolean; history:{line:Line;answer:string}[]}>;
	quiz?:{key:string; index:number; text:string; options:string[]};
	score?:{key:string; hits:number; core:boolean}; layout?:Record<string,string>;
	shop:Record<string,{price:number;slots:string[]}>; owned?:string[]; seen?:string[];
	droop?:boolean; growth?:number; today:string; watered?:string; question?:string;
	gate_choice?:'wait'|'find'; disclosure?:'tell'|'quiet'; study_goal?:string; keepsakes?:string[];
	visits?:string[]; story_choices?:Record<string,string[]>;
};
const url = '/api/world';

export class Exchange {
	data = $state.raw<World>();
	error = $state('');
	busy = $state(false);
	offline = $state(false);

	async load() {
		const owner = auth.session?.user.id;
		this.error = '';
		try {
			const result = await sync.read<World>(url);
			if (auth.session?.user.id !== owner) return;
			this.data = result.data;
			this.offline = result.saved;
		} catch (e) {
			this.error = e instanceof Error ? e.message : 'Unable to load your exchange.';
		}
	}

	async act(op:string, key='', extra:Record<string,unknown>={}) {
		if (!this.data || this.busy) return false;
		const owner = auth.session?.user.id;
		this.busy = true;
		this.error = '';
		try {
			const data = await postJson<World>(url, {revision:this.data.revision, op, key, ...extra});
			if (auth.session?.user.id !== owner) return false;
			this.data = data;
			this.offline = false;
			// A failed local cache write must not turn a committed purchase into a retry.
			await sync.remember(url, data).catch(() => {
				this.error = 'Saved online. The offline copy could not be updated.';
			});
			return true;
		} catch (e) {
			if (e instanceof ApiError && e.status === 409) await this.load();
			this.error = e instanceof Error ? e.message : 'Could not save your change.';
			return false;
		} finally { this.busy = false; }
	}
}
