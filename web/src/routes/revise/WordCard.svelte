<script lang="ts">
	import { appState } from '$lib/app.svelte';
	import { audioPlayer } from '$lib/audio.svelte';
	import { bandName } from '$lib/format';
	import { label } from '$lib/labels';
	import { written } from '$lib/script';
	import type { QueueItem } from '$lib/types';
	import Ratings from '$lib/components/Ratings.svelte';
	import SpeakButton from '$lib/components/SpeakButton.svelte';

	let { card, onrate }: { card: QueueItem; onrate: (rating: number) => void } = $props();

	let revealed = $state(false);

	let settings = $derived(appState.me?.settings);
	let word = $derived(card.word);

	function reveal() {
		revealed = true;
		if (settings?.autoplay_word_on_reveal === false) audioPlayer.cue('reveal');
		if (settings?.autoplay_word_on_reveal !== false) {
			void audioPlayer.unlock().then(() => audioPlayer.say(word.hanzi));
		}
	}

	function onkeydown(event: KeyboardEvent) {
		if (revealed || event.key !== ' ' || (event.target as HTMLElement).closest('button, dialog'))
			return;
		event.preventDefault();
		reveal();
	}
</script>

<svelte:window {onkeydown} />

<div class="word">
	<div class="chips">
		<span class="chip">{bandName(word.hsk_band)}</span>
		{#if card.reps === 0}<span class="chip chip-new">New</span>{/if}
	</div>

	<!-- The whole face is one big touch target. Keyboards have the button and the space bar. -->
	<!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
	<div class="face" class:closed={!revealed} onclick={() => !revealed && reveal()}>
		<span class="hanzi cjk-display" lang="zh">{written(word, settings?.script)}</span>
	</div>

	{#if revealed}
		<div class="answer rise-in">
			<div class="reading">{word.pinyin} <SpeakButton text={word.hanzi} name="Hear the word" /></div>
			<p class="meaning">{word.meanings.slice(0, 4).join('; ')}</p>
			{#if word.example_zh}
				<div class="example">
					<div>
						<p lang="zh" class="cjk">{word.example_zh}</p>
						{#if word.example_en}<p class="muted small">{word.example_en}</p>{/if}
					</div>
					<SpeakButton text={word.example_zh} name="Hear the example" />
				</div>
			{/if}
		</div>
		<Ratings intervals={card.intervals} {onrate} />
	{:else}
		<button class="btn btn-primary btn-block" type="button" onclick={reveal}>
			{label('showAnswer', settings?.ui_immersion).main}
		</button>
	{/if}
</div>

<style>
	.word {
		display: grid;
		gap: 18px;
	}

	.chips {
		display: flex;
		gap: 8px;
	}

	.face {
		display: grid;
		place-items: center;
		min-height: clamp(150px, 26vh, 240px);
	}

	.closed {
		cursor: pointer;
	}

	.hanzi {
		font-size: clamp(4.2rem, 16vw, 7rem);
		line-height: 1.1;
	}

	.answer {
		display: grid;
		gap: 8px;
		justify-items: center;
		text-align: center;
	}

	.reading {
		display: flex;
		align-items: center;
		gap: 10px;
		font-size: 1.35rem;
		color: var(--cinnabar-deep);
	}

	.meaning {
		font-size: 1.1rem;
	}

	.example {
		display: flex;
		align-items: center;
		gap: 12px;
		margin-top: 6px;
		padding-top: 12px;
		border-top: 1px solid var(--line);
		text-align: left;
	}

	.example .cjk {
		font-size: 1.15rem;
	}
</style>
