<script lang="ts">
	let {
		prompt = '',
		options,
		answer,
		why = '',
		onanswer
	}: {
		prompt?: string;
		options: string[];
		answer: string;
		why?: string;
		onanswer: (right: boolean) => void;
	} = $props();

	const HANZI = /\p{Script=Han}/u;

	let chosen = $state<string | null>(null);

	const lang = (text: string) => (HANZI.test(text) ? 'zh' : 'en');

	function choose(option: string) {
		chosen = option;
		onanswer(option === answer);
	}

	function onkeydown(event: KeyboardEvent) {
		if (chosen !== null || (event.target as HTMLElement).closest('input, textarea, dialog')) return;
		const option = options[Number(event.key) - 1];
		if (option) choose(option);
	}
</script>

<svelte:window {onkeydown} />

<div class="choose">
	{#if prompt}<p class="prompt" lang={lang(prompt)}>{prompt}</p>{/if}
	<div class="options">
		{#each options as option (option)}
			<button
				type="button"
				lang={lang(option)}
				class:correct={chosen !== null && option === answer}
				class:wrong={option === chosen && option !== answer}
				disabled={chosen !== null}
				onclick={() => choose(option)}>{option}</button
			>
		{/each}
	</div>
	{#if chosen !== null}
		<p role="status">
			<strong>{chosen === answer ? 'Correct.' : 'Not this time.'}</strong>
			{why}
		</p>
	{/if}
</div>

<style>
	.choose {
		display: grid;
		gap: 14px;
	}

	.prompt {
		font-size: 1.4rem;
	}

	.options {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(min(200px, 100%), 1fr));
		gap: 8px;
	}

	button {
		min-height: 54px;
		padding: 8px 16px;
		border: 1px solid var(--line-strong);
		border-radius: var(--radius-sm);
		background: var(--card);
		text-align: left;
	}

	button:lang(zh) {
		font-family: var(--font-cjk);
		font-size: 1.25rem;
	}

	button:hover:not(:disabled) {
		background: var(--card-bright);
	}

	button:disabled {
		opacity: 1;
	}

	.correct {
		border-color: var(--jade);
		background: var(--jade-wash);
	}

	.wrong {
		border-color: var(--cinnabar);
		background: var(--cinnabar-wash);
	}
</style>
