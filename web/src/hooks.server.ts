import { redirect, type Handle } from '@sveltejs/kit';

export const handle: Handle = async ({ event, resolve }) => {
	if (event.url.pathname === '/chat/review' || event.url.pathname.startsWith('/chat/review/')) {
		redirect(308, '/revise');
	}
	return resolve(event);
};
