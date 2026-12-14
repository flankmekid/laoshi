<script lang="ts">
	import { onMount } from 'svelte';
	import { appState } from '$lib/app.svelte';
	import { avatarState } from '$lib/avatar.svelte';
	import Avatar from '$lib/components/Avatar.svelte';
	import Icon from '$lib/components/Icon.svelte';

	let me = $derived(appState.me);
	let name = $derived(me?.character.name || 'laoshi');

	onMount(() => {
		avatarState.set('happy', 9000);
		return () => avatarState.set('neutral');
	});
</script>

<svelte:head>
	<title>Chat with laoshi · laoshi</title>
</svelte:head>

<main class="page">
	<div class="entry-grid">
		<section class="host" aria-label="laoshi">
			<p class="page-kicker">Study with {name}</p>
			<h1 class="page-title">Shall we review,<br />or talk about something?</h1>
			<div class="host-avatar">
				<div class="bubble">Pick what fits today. Both choices keep the lesson moving.</div>
				<Avatar />
			</div>
		</section>

		<section class="choices" aria-label="Chat options">
			<a class="choice review" href="/revise">
				<span class="choice-icon"><Icon name="revise" size={26} /></span>
				<span class="choice-copy">
					<span class="choice-kicker">Recap first</span>
					<span class="choice-title">Review with laoshi</span>
					<span class="choice-text">
						Today's due cards, then three to five short prompts using the words you just saw.
						{name} reacts to every answer.
					</span>
					<span class="choice-meta">FSRS cards · reactions · practice</span>
				</span>
				<span class="choice-arrow"><Icon name="chevron-right" size={22} /></span>
			</a>

			<a class="choice talk" href="/chat/topic">
				<span class="choice-icon"><Icon name="chat" size={26} /></span>
				<span class="choice-copy">
					<span class="choice-kicker">Talk it through</span>
					<span class="choice-title">Chat with laoshi</span>
					<span class="choice-text">
						Choose food, travel, technology, school, daily words, or a topic of your own. The
						conversation stays on study goals.
					</span>
					<span class="choice-meta">Topic talk · corrections inline or at the end</span>
				</span>
				<span class="choice-arrow"><Icon name="chevron-right" size={22} /></span>
			</a>
		</section>
	</div>
</main>

<style>
	.entry-grid {
		display: grid;
		grid-template-columns: minmax(0, 0.86fr) minmax(0, 1.14fr);
		gap: clamp(24px, 5vw, 64px);
		align-items: center;
		min-height: calc(100dvh - 210px);
	}

	.host {
		align-self: start;
		padding-top: clamp(0px, 5vw, 46px);
	}

	.host-avatar {
		position: relative;
		width: min(300px, 64vw);
		margin: 30px auto 0;
	}

	.host-avatar :global(.avatar-root) {
		width: 100%;
	}

	.bubble {
		position: absolute;
		z-index: 2;
		top: -22px;
		left: -30px;
		width: min(230px, 58vw);
		padding: 12px 14px;
		background: var(--card-bright);
		border: 1px solid var(--line);
		border-radius: var(--radius-lg);
		box-shadow: var(--shadow);
		font-size: var(--text-sm);
		line-height: 1.5;
		transform: rotate(-2deg);
	}

	.choices {
		display: grid;
		gap: 16px;
	}

	.choice {
		display: grid;
		grid-template-columns: auto minmax(0, 1fr) auto;
		align-items: center;
		gap: 16px;
		min-height: 186px;
		padding: 24px;
		border: 1px solid var(--line);
		border-radius: var(--radius-lg);
		color: var(--ink);
		text-decoration: none;
		box-shadow: var(--shadow);
		transition:
			transform 160ms ease,
			border-color 160ms ease,
			background-color 160ms ease;
	}

	.choice:hover {
		transform: translateY(-2px);
		border-color: var(--line-strong);
	}

	.choice:active {
		transform: translateY(0);
	}

	.choice.review {
		background:
			linear-gradient(90deg, color-mix(in srgb, var(--cinnabar) 10%, transparent), transparent 36%),
			var(--card-bright);
		border-left: 4px solid var(--cinnabar);
	}

	.choice.talk {
		background: color-mix(in srgb, var(--card) 72%, transparent);
	}

	.choice-icon {
		display: grid;
		place-items: center;
		width: 58px;
		height: 58px;
		border-radius: 50%;
		background: var(--card);
		border: 1px solid var(--line);
		color: var(--cinnabar-deep);
	}

	.talk .choice-icon {
		color: var(--jade-deep);
	}

	.choice-copy {
		display: grid;
		gap: 5px;
	}

	.choice-kicker {
		font-family: var(--font-display);
		font-style: italic;
		font-size: var(--text-sm);
		color: var(--cinnabar-deep);
	}

	.talk .choice-kicker {
		color: var(--jade-deep);
	}

	.choice-title {
		font-family: var(--font-display);
		font-size: clamp(1.55rem, 2.4vw, 2.05rem);
		font-weight: 600;
		line-height: 1.08;
		letter-spacing: -0.02em;
	}

	.choice-text {
		font-size: var(--text-sm);
		color: var(--ink-soft);
		max-width: 40ch;
	}

	.choice-meta {
		margin-top: 4px;
		font-size: 0.7rem;
		font-weight: 700;
		letter-spacing: 0.04em;
		text-transform: uppercase;
		color: var(--muted);
	}

	.choice-arrow {
		color: var(--muted);
	}

	@media (max-width: 860px) {
		.entry-grid {
			grid-template-columns: 1fr;
			min-height: 0;
			gap: 26px;
		}

		.host {
			padding-top: 0;
		}

		.host-avatar {
			width: min(232px, 58vw);
			margin-top: 26px;
		}

		.bubble {
			left: 50%;
			transform: translateX(-50%) rotate(-1deg);
			top: -28px;
			width: min(260px, 74vw);
		}

		.choice {
			min-height: 0;
			padding: 18px;
			gap: 12px;
		}

		.choice-icon {
			width: 46px;
			height: 46px;
		}

		.choice-text {
			font-size: var(--text-xs);
		}
	}
</style>
