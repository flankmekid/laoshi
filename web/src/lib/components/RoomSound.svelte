<script lang="ts">
	import { onDestroy } from 'svelte';
	import { appState } from '$lib/app.svelte';
	import { audioPlayer } from '$lib/audio.svelte';
	import { roomAt } from '$lib/yue/assets';
	import Icon from './Icon.svelte';

	// Opt in per Home visit. Synthesize a quiet wind or rain bed locally.
	let context = $state.raw<AudioContext>();
	let gain: GainNode;
	let filter: BiquadFilterNode;
	let hidden = $state(false);
	let hour = $state(new Date().getHours());
	let error = $state(false);

	function stop() {
		void context?.close();
		context = undefined;
	}

	async function toggle() {
		if (context) return stop();
		try {
			const ctx = new AudioContext();
			context = ctx;
			const sound = ctx.createBuffer(1, ctx.sampleRate * 5, ctx.sampleRate);
			const samples = sound.getChannelData(0);
			for (let i = 0; i < samples.length; i++) samples[i] = Math.random() * 2 - 1;
			const source = ctx.createBufferSource();
			source.buffer = sound;
			source.loop = true;
			filter = ctx.createBiquadFilter();
			gain = ctx.createGain();
			gain.gain.value = 0;
			source.connect(filter).connect(gain).connect(ctx.destination);
			source.start();
			await ctx.resume();
		} catch {
			stop();
			error = true;
		}
	}

	$effect(() => {
		if (!context) return;
		hour = new Date().getHours();
		const timer = setInterval(() => (hour = new Date().getHours()), 60000);
		return () => clearInterval(timer);
	});

	$effect(() => {
		if (!context) return;
		const room = roomAt(appState.me?.settings.room ?? 'overcast', hour);
		const time = context.currentTime;
		filter.frequency.setTargetAtTime(room === 'rainNight' ? 2300 : room === 'winter' ? 410 : 650, time, 0.4);
		gain.gain.setTargetAtTime(hidden || audioPlayer.playing ? 0 : 0.035 * audioPlayer.volume, time, 0.09);
	});

	onDestroy(stop);
</script>

<svelte:document onvisibilitychange={() => (hidden = document.hidden)} />
<button type="button" aria-label="Room ambience" aria-pressed={!!context} onclick={toggle}
	disabled={error} title={error ? 'Room sound unavailable' : context ? 'Mute room' : 'Play room sound'}>
	<Icon name="volume" size={19} />
</button>

<style>
	button {
		position: relative;
		display: grid;
		place-items: center;
		width: 46px;
		height: 46px;
		border-radius: 50%;
		border: 1px solid var(--line);
		background: var(--card);
		color: var(--ink);
	}
	button[aria-pressed='false']::after {
		content: '';
		position: absolute;
		width: 22px;
		height: 2px;
		transform: rotate(-48deg);
		background: currentColor;
		box-shadow: 0 1px var(--card);
	}
	button[aria-pressed='true'] { color: var(--jade-deep); background: var(--jade-wash); }
</style>
