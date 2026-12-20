<script lang="ts">
	import { goto } from '$app/navigation';
	import { yueUrl } from '$lib/yue/url';
	import { auth } from '$lib/auth.svelte';
	import { supabaseConfigured } from '$lib/supabase';
	import Icon from '$lib/components/Icon.svelte';

	let email = $state('');
	let password = $state('');
	let busy = $state(false);

	async function submit(event: SubmitEvent) {
		event.preventDefault();
		if (busy) return;
		busy = true;
		const ok = await auth.signIn(email.trim(), password);
		busy = false;
		if (ok) await goto('/', { replaceState: true });
	}
</script>

<svelte:head>
	<title>Sign in · laoshi</title>
	<meta name="description" content="Sign in to your personal Mandarin study room." />
</svelte:head>

<main class="login">
	<section class="room" aria-label="About laoshi">
		<div class="room-inner">
			<p class="kicker">A private Mandarin study room</p>
			<h1>Start in English.<br /><span class="cinnabar">Earn your way</span> into Chinese.</h1>
			<p class="lede">
				Talk with 林月 about anything. She uses a little more Chinese as you learn it.
			</p>
			<div class="portrait">
				<img src={yueUrl('/yue/v1/welcome.png')} alt="林月, your Mandarin teacher" />
				<div class="aside-note">
					<span class="note-label">Today's first words</span>
					<span class="cjk-display note-hanzi">你好</span>
					<span class="note-pinyin">nǐ hǎo</span>
				</div>
			</div>
			<p class="footline">
				<span class="seal" aria-hidden="true">老师</span>
				<span>One learner. One account. Yours every day.</span>
			</p>
		</div>
	</section>

	<section class="entry" aria-label="Sign in">
		<form class="signin" onsubmit={submit}>
			<div class="signin-mark">
				<span class="mark-laoshi">laoshi</span>
				<span class="mark-hanzi cjk-display">老师</span>
			</div>
			<h2>Enter your study room</h2>
			<p class="sub">Use the owner account created for this app. There is no sign-up page.</p>

			{#if !supabaseConfigured}
				<p class="error-box" role="alert">
					This app is not connected yet. Set <code>PUBLIC_SUPABASE_URL</code> and
					<code>PUBLIC_SUPABASE_ANON_KEY</code>, then rebuild or restart.
				</p>
			{/if}

			<div class="field">
				<label for="email">Email</label>
				<div class="with-icon">
					<Icon name="user" size={18} />
					<input
						id="email"
						class="input"
						type="email"
						autocomplete="email"
						placeholder="you@example.com"
						bind:value={email}
						required
						disabled={busy || !supabaseConfigured}
					/>
				</div>
			</div>

			<div class="field">
				<label for="password">Password</label>
				<div class="with-icon">
					<Icon name="lock" size={18} />
					<input
						id="password"
						class="input"
						type="password"
						autocomplete="current-password"
						placeholder="Your password"
						bind:value={password}
						required
						disabled={busy || !supabaseConfigured}
					/>
				</div>
			</div>

			{#if auth.error}
				<p class="error-box" role="alert">{auth.error}</p>
			{/if}

			<button class="btn btn-primary btn-block" type="submit" disabled={busy || !supabaseConfigured}>
				{busy ? 'Signing in…' : 'Sign in'}
				{#if !busy}<Icon name="arrow-left" size={18} />{/if}
			</button>
			<p class="fineprint">
				Your study data stays in your Supabase project. Keys for DeepSeek and Supabase are held
				by the API, never by this page.
			</p>
		</form>
	</section>
</main>

<style>
	.login {
		min-height: 100dvh;
		display: grid;
		grid-template-columns: minmax(0, 1.08fr) minmax(0, 0.92fr);
	}

	.room {
		position: relative;
		overflow: hidden;
		display: flex;
		align-items: center;
		padding: clamp(28px, min(6vw, 6dvh), 84px) clamp(28px, 6vw, 84px);
		border-right: 1px solid var(--line);
		background:
			radial-gradient(
				circle at 78% 22%,
				color-mix(in srgb, var(--sand) 24%, transparent),
				transparent 42%
			),
			linear-gradient(
				160deg,
				color-mix(in srgb, var(--card-bright) 35%, transparent),
				color-mix(in srgb, var(--paper-deep) 50%, transparent)
			);
	}

	.room::before {
		content: '学';
		position: absolute;
		right: -3vw;
		bottom: -8vw;
		font-family: var(--font-cjk-display);
		font-size: clamp(240px, 34vw, 520px);
		line-height: 1;
		color: color-mix(in srgb, var(--cinnabar) 7%, transparent);
		pointer-events: none;
		user-select: none;
	}

	.room-inner {
		position: relative;
		z-index: 1;
		width: min(560px, 100%);
		display: grid;
		gap: 22px;
	}

	.kicker {
		font-family: var(--font-display);
		font-style: italic;
		font-size: 1.05rem;
		color: var(--cinnabar-deep);
	}

	h1 {
		font-size: clamp(2.6rem, 5.6vw, 4.6rem);
		line-height: 1.02;
		letter-spacing: -0.03em;
	}

	.cinnabar {
		color: var(--cinnabar);
		font-style: italic;
	}

	.lede {
		max-width: 46ch;
		font-size: 1.06rem;
		color: var(--ink-soft);
	}

	.portrait {
		position: relative;
		/* Gives up height first, so that a desktop window never has to scroll. */
		width: min(250px, 48vw, (100dvh - 580px) * 0.75);
		margin-top: 6px;
	}

	.portrait img {
		display: block;
		width: 100%;
		height: auto;
		border-radius: var(--radius-lg);
		border: 1px solid var(--line);
		box-shadow: var(--shadow);
	}

	.aside-note {
		position: absolute;
		left: calc(100% + 12px);
		bottom: 18%;
		width: 160px;
		display: grid;
		gap: 2px;
		padding: 12px 14px;
		background: var(--card-bright);
		border: 1px solid var(--line);
		border-radius: var(--radius-sm);
		box-shadow: var(--shadow);
		transform: rotate(2.5deg);
	}

	.note-label {
		font-size: 0.68rem;
		font-weight: 700;
		text-transform: uppercase;
		letter-spacing: 0.08em;
		color: var(--muted);
	}

	.note-hanzi {
		font-size: 2rem;
		line-height: 1.1;
	}

	.note-pinyin {
		font-family: var(--font-display);
		font-style: italic;
		color: var(--cinnabar-deep);
	}

	.footline {
		display: flex;
		align-items: center;
		gap: 12px;
		margin-top: 2px;
		padding-top: 16px;
		border-top: 1px solid var(--line);
		font-size: var(--text-sm);
		color: var(--muted);
	}

	.seal {
		display: grid;
		place-items: center;
		width: 42px;
		height: 42px;
		border: 2px solid var(--cinnabar);
		border-radius: 5px;
		color: var(--cinnabar);
		font-family: var(--font-cjk-display);
		font-size: 0.82rem;
		line-height: 1.05;
		text-align: center;
		transform: rotate(-3deg);
		flex: 0 0 auto;
	}

	.entry {
		display: flex;
		align-items: center;
		justify-content: center;
		padding: clamp(24px, min(6vw, 6dvh), 64px) clamp(24px, 6vw, 64px);
		background: color-mix(in srgb, var(--card) 34%, transparent);
	}

	.signin {
		width: min(420px, 100%);
		display: grid;
		gap: 18px;
		padding: clamp(24px, 4vw, 38px);
		background: var(--card);
		border: 1px solid var(--line);
		border-radius: var(--radius-lg);
		box-shadow: var(--shadow);
	}

	.signin-mark {
		display: flex;
		align-items: baseline;
		gap: 12px;
	}

	.mark-laoshi {
		font-family: var(--font-display);
		font-size: 1.7rem;
		font-style: italic;
		font-weight: 600;
	}

	.mark-hanzi {
		font-size: 1.25rem;
		color: var(--cinnabar);
	}

	h2 {
		font-size: var(--text-xl);
	}

	.sub {
		color: var(--muted);
		font-size: var(--text-sm);
		margin-top: -8px;
	}

	.with-icon {
		position: relative;
	}

	.with-icon :global(svg) {
		position: absolute;
		left: 14px;
		top: 50%;
		transform: translateY(-50%);
		color: var(--muted);
		pointer-events: none;
	}

	.with-icon .input {
		padding-left: 42px;
	}

	.signin .btn {
		margin-top: 4px;
	}

	.signin .btn :global(svg) {
		transform: rotate(180deg);
	}

	.error-box {
		margin: 0;
	}

	.error-box code {
		font-size: 0.85em;
	}

	.fineprint {
		font-size: var(--text-xs);
		line-height: 1.5;
		color: var(--muted);
	}

	@media (max-height: 700px) {
		.portrait {
			display: none;
		}
	}

	@media (max-width: 900px) {
		.login {
			grid-template-columns: 1fr;
		}

		.room {
			border-right: 0;
			border-bottom: 1px solid var(--line);
			padding: 26px 20px 22px;
			align-items: flex-start;
		}

		.room-inner {
			gap: 12px;
		}

		.portrait,
		.aside-note,
		.footline {
			display: none;
		}

		h1 {
			font-size: clamp(2.1rem, 9vw, 3.2rem);
		}

		.lede {
			font-size: var(--text-sm);
		}

		.entry {
			align-items: flex-start;
			padding: 22px 16px 40px;
		}

		.signin {
			padding: 22px 18px;
		}
	}
</style>
