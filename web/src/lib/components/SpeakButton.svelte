<script lang="ts">
	import { audioPlayer } from '$lib/audio.svelte';
	import Icon from './Icon.svelte';

	let { text, name = 'Listen', big = false }: { text: string; name?: string; big?: boolean } =
		$props();

	let busy = $state(false);
	let error = $state<string | null>(null);

	async function play() {
		if (busy) return;
		busy = true;
		error = null;
		await audioPlayer.unlock();
		if (!(await audioPlayer.say(text))) error = audioPlayer.error ?? 'Audio could not be played.';
		busy = false;
	}
</script>

<span class="speak">
	<button type="button" class:big aria-label={name} disabled={busy} onclick={play}>
		{#if busy}<span class="spinner"></span>{:else}<Icon name="volume" size={big ? 34 : 19} />{/if}
	</button>
	{#if error}<span class="tiny" role="alert">{error}</span>{/if}
</span>

<style>
	.speak {
		display: inline-flex;
		align-items: center;
		gap: 8px;
	}

	button {
		display: grid;
		place-items: center;
		flex: none;
		width: 44px;
		height: 44px;
		padding: 0;
		border: 1px solid var(--line);
		border-radius: 50%;
		background: var(--card);
		color: var(--jade-deep);
	}

	.big {
		width: 92px;
		height: 92px;
	}

	button:hover:not(:disabled) {
		background: var(--jade-wash);
	}
</style>
