const KEY = 'laoshi-reader';
const SPEEDS = {Slow:32, Normal:62, Fast:130, Instant:Infinity};
export type Speed = keyof typeof SPEEDS;
export const speeds = Object.keys(SPEEDS) as Speed[];

/** How this device likes to read. */
class Preferences {
	pinyin = $state(true);
	english = $state(false);
	voice = $state(false);
	speed = $state<Speed>('Normal');

	/** Characters per second. */
	get rate() { return SPEEDS[this.speed]; }

	restore() {
		try {
			const saved = JSON.parse(localStorage.getItem(KEY) ?? '{}');
			this.pinyin = saved.pinyin ?? true;
			this.english = saved.english ?? false;
			this.voice = saved.voice ?? false;
			if (Object.hasOwn(SPEEDS,saved.speed)) this.speed = saved.speed;
		} catch { /* Device storage may be disabled. */ }
	}

	save() {
		const {pinyin,english,voice,speed} = this;
		try { localStorage.setItem(KEY, JSON.stringify({pinyin,english,voice,speed})); }
		catch { /* Keep the choice for this session. */ }
	}
}

export const prefs = new Preferences();
