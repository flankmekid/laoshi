<script lang="ts">
	import { checked, request } from '$lib/api';

	let { url, width, height }: { url: string; width: number; height: number } = $props();

	let source = $state<string | null>(null);
	let failed = $state(false);

	// Pictures need the session token, so an ordinary image address would be refused.
	$effect(() => {
		let local: string | null = null;
		let stale = false;
		failed = false;
		request(url)
			.then(checked)
			.then((response) => response.blob())
			.then((blob) => {
				if (stale) return;
				source = local = URL.createObjectURL(blob);
			})
			.catch(() => (failed = true));
		return () => {
			stale = true;
			if (local) URL.revokeObjectURL(local);
		};
	});
</script>

{#if source}
	<a href={source} target="_blank" rel="noreferrer">
		<img src={source} {width} {height} alt="Attached to this message" />
	</a>
{:else if failed}
	<p class="small muted">The picture did not load.</p>
{:else}
	<div class="skeleton" style={`aspect-ratio: ${width} / ${height}`}></div>
{/if}

<style>
	a {
		display: block;
	}

	img {
		display: block;
		width: auto;
		max-width: 100%;
		height: auto;
		max-height: 320px;
		border-radius: 14px;
	}

	.skeleton {
		width: 220px;
		max-height: 320px;
	}
</style>
