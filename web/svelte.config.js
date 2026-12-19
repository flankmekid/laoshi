import adapter from '@sveltejs/adapter-node';
import { vitePreprocess } from '@sveltejs/vite-plugin-svelte';

/** @type {import('@sveltejs/kit').Config} */
const config = {
	preprocess: vitePreprocess(),
	kit: {
		adapter: adapter({ out: 'build' }),
		// The offline shell is one page for every address, so its links cannot be relative.
		paths: { relative: false },
		// The layout registers it, and only in production builds.
		serviceWorker: { register: false }
	}
};

export default config;
