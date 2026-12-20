import { createHash } from 'node:crypto';
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';

// Static files keep their names in adapter-node. Give the entire character
// set one revision so a pose and its blink/speech coordinates change together.
const artwork = 'static/yue/v1';
const revision = createHash('sha256');
const files = readdirSync(artwork, { recursive: true, encoding: 'utf8' })
	.map((file) => file.replaceAll('\\', '/'))
	.sort();
for (const file of files) {
	if (/\.(json|png|webp)$/.test(file)) {
		revision.update(file).update(readFileSync(join(artwork, file)));
	}
}

export default defineConfig({
	define: { __YUE_REVISION__: JSON.stringify(revision.digest('hex').slice(0, 16)) },
	plugins: [sveltekit()]
});
