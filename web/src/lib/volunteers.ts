import { cast } from './story-art.json';

export function volunteerArt(name?: string) {
	return name === 'Lin Haoran' || name === 'Xu Ning' ? cast[name] : undefined;
}

export function expression(art: typeof cast['Xu Ning'], pose: string) {
	switch (pose) {
		case 'delighted': case 'amused': case 'surprised': case 'concerned': case 'annoyed':
			return art[pose];
		default: return art.neutral;
	}
}
