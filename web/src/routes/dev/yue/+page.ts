import { error } from '@sveltejs/kit';
import { dev } from '$app/environment';

/** Only for checking the artwork during development. */
export function load() {
	if (!dev) error(404, 'Not found');
}
