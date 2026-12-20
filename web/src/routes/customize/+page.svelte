<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { api, patchJson, postJson, ApiError } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import { audioPlayer } from '$lib/audio.svelte';
	import { selectedVoices, voiceIdFor } from '$lib/voices';
	import { avatarState } from '$lib/avatar.svelte';
	import { setThemePreference } from '$lib/theme';
	import type { ThemePreference, TranslationPreference, Voice } from '$lib/types';
	import { PROFILE_ICONS, profileIconId, profileIconValue } from '$lib/profileIcons';
	import type { ProfileIconId } from '$lib/profileIcons';
	import { PERSONALITY_PRESETS as personalityPresets } from '$lib/personality';
	import Avatar from '$lib/components/Avatar.svelte';
	import Icon from '$lib/components/Icon.svelte';
	import ProfileFace from '$lib/components/ProfileFace.svelte';
	import ProfileIcon from '$lib/components/ProfileIcon.svelte';
	import SignOut from '$lib/components/SignOut.svelte';
	import Preferences from './Preferences.svelte';
	import Wardrobe from './Wardrobe.svelte';

	const themeOptions: ThemePreference[] = ['light', 'dark', 'system'];
	const translationOptions: TranslationPreference[] = ['auto', 'always', 'tap', 'off'];

	let hydrated = $state(false);
	let charName = $state('');
	let personality = $state('');
	let strictness = $state<'inline' | 'summary'>('inline');
	let pace = $state(0.5);
	let switchSpeed = $state(0.5);
	let voiceId = $state('');
	let accessory = $state('none');

	let newWords = $state(10);
	let knownDays = $state(21);
	let voiceEnabled = $state(false);
	let sttProvider = $state('local');
	let ttsProvider = $state('local');
	let autoplayWord = $state(true);
	let learningSteps = $state('1m 10m');
	let themePreference = $state<ThemePreference>('system');
	let translationPreference = $state<TranslationPreference>('auto');
	let displayName = $state('');
	let profileIcon = $state<ProfileIconId>('seal');

	let voices = $state<Voice[]>([]);
	let providers = $state<string[]>(['local']);
	let voicesError = $state<string | null>(null);

	let savingCharacter = $state(false);
	let characterMessage = $state<string | null>(null);
	let characterError = $state<string | null>(null);
	let savingApp = $state(false);
	let appMessage = $state<string | null>(null);
	let appError = $state<string | null>(null);
	let testingVoice = $state(false);
	let voiceError = $state<string | null>(null);
	let savingProfile = $state(false);
	let profileMessage = $state<string | null>(null);
	let profileError = $state<string | null>(null);

	let layered = $derived(appState.me?.character.avatar_parts.renderer === 'rig');
	// Provider changes belong to the separate Study settings form.
	let activeProvider = $derived(appState.me?.settings.tts_provider ?? 'local');
	let filteredVoices = $derived(voices.filter((voice) => !voice.provider || voice.provider === activeProvider));
	let selected = $derived(selectedVoices(voiceId, filteredVoices));
	const languages = ['zh', 'en'] as const;
	let sttProviders = $state<string[]>(['local']);

	$effect(() => {
		if (hydrated || !appState.me) return;
		const me = appState.me;
		charName = me.character.name;
		personality = me.character.personality;
		strictness = me.character.teaching_style.correction_strictness;
		pace = me.character.teaching_style.pace;
		switchSpeed = me.character.teaching_style.switch_speed;
		voiceId = me.character.voice_id ?? '';
		accessory =
			typeof me.character.avatar_parts?.accessory === 'string'
				? (me.character.avatar_parts.accessory as string)
				: 'none';
		newWords = me.settings.new_words_per_day;
		knownDays = me.settings.known_stability_days;
		voiceEnabled = me.settings.voice_enabled;
		sttProvider = me.settings.stt_provider;
		ttsProvider = me.settings.tts_provider;
		autoplayWord = me.settings.autoplay_word_on_reveal !== false;
		learningSteps = me.settings.learning_steps ?? '1m 10m';
		themePreference = me.settings.theme ?? 'system';
		translationPreference = me.settings.translations ?? 'auto';
		displayName = me.user.display_name ?? '';
		profileIcon = profileIconId(me.user.avatar_url);
		hydrated = true;
	});

	onMount(() => {
		avatarState.set('happy', 10000);
		void loadVoices();
		void loadProviders();
		return () => {
			avatarState.set('neutral');
			audioPlayer.stop();
		};
	});

	async function loadVoices() {
		voicesError = null;
		try {
			const data = await api<{ voices: Voice[]; providers?: string[] }>('/api/voice/voices');
			voices = data.voices ?? [];
			if (data.providers?.length) providers = data.providers;
		} catch (cause) {
			voicesError =
				cause instanceof ApiError
					? cause.message
					: 'Could not list voices. The TTS service may not be running.';
		}
	}

	async function loadProviders() {
		try {
			const status = await api<{
				enabled: boolean;
				stt?: { providers?: string[] };
				tts?: { providers?: string[] };
			}>('/api/voice/status');
			if (status.stt?.providers?.length) sttProviders = status.stt.providers;
			if (status.tts?.providers?.length) providers = status.tts.providers;
		} catch {
			// Voice is optional; the defaults above still let the page work.
		}
	}

	function usePreset(text: string) {
		personality = text;
	}

	function chooseVoice(language: 'zh' | 'en', id: string) {
		voiceId = voiceIdFor({ ...selected, [language]: id });
		characterMessage = null;
		voiceError = null;
		audioPlayer.stop();
	}

	async function saveCharacter(event?: SubmitEvent) {
		event?.preventDefault();
		if (savingCharacter || !appState.me) return;
		if (!charName.trim()) {
			characterError = 'Give your tutor a name first.';
			return;
		}
		savingCharacter = true;
		characterMessage = null;
		characterError = null;
		try {
			await patchJson(`/api/characters/${appState.me.character.id}`, {
				name: charName.trim(),
				personality,
				teaching_style: {
					correction_strictness: strictness,
					pace,
					switch_speed: switchSpeed
				},
				voice_id: voiceId || null,
				avatar_parts: { ...appState.me.character.avatar_parts, accessory }
			});
			await appState.load();
			characterMessage = 'Character saved.';
		} catch (cause) {
			characterError =
				cause instanceof ApiError ? cause.message : 'Could not save the character.';
		} finally {
			savingCharacter = false;
		}
	}

	async function saveProfile(event?: SubmitEvent) {
		event?.preventDefault();
		if (savingProfile || !appState.me) return;
		const name = displayName.trim();
		if (name.length > 32) {
			profileError = 'Display name must be 32 characters or fewer.';
			return;
		}
		savingProfile = true;
		profileMessage = null;
		profileError = null;
		try {
			await patchJson('/api/me', {
				display_name: name || null,
				avatar_url: profileIconValue(profileIcon)
			});
			await appState.load();
			profileMessage = 'Profile saved.';
		} catch (cause) {
			profileError =
				cause instanceof ApiError ? cause.message : 'Could not save your profile.';
		} finally {
			savingProfile = false;
		}
	}

	async function saveApp(event?: SubmitEvent) {
		event?.preventDefault();
		if (savingApp || !appState.me) return;
		savingApp = true;
		appMessage = null;
		appError = null;
		const nextNew = Math.max(0, Math.min(100, Math.round(Number(newWords) || 0)));
		const nextKnown = Math.max(1, Math.min(3650, Math.round(Number(knownDays) || 21)));
		const nextLearningSteps = learningSteps.trim();
		newWords = nextNew;
		knownDays = nextKnown;
		learningSteps = nextLearningSteps;
		try {
			await patchJson('/api/me', {
				settings: {
					new_words_per_day: nextNew,
					known_stability_days: nextKnown,
					voice_enabled: voiceEnabled,
					stt_provider: sttProvider,
					tts_provider: ttsProvider,
					autoplay_word_on_reveal: autoplayWord,
					theme: themePreference,
					translations: translationPreference,
					learning_steps: nextLearningSteps
				}
			});
			await appState.load();
			appMessage = 'Settings saved.';
		} catch (cause) {
			appError = cause instanceof ApiError ? cause.message : 'Could not save your settings.';
		} finally {
			savingApp = false;
		}
	}

	async function testVoice(sample: string) {
		if (testingVoice) return;
		testingVoice = true;
		voiceError = null;
		try {
			await audioPlayer.unlock();
			const result = await postJson<{ audio_url: string }>('/api/voice/tts', {
				text: sample,
				voice_id: voiceId,
				provider: activeProvider
			});
			const ok = await audioPlayer.play(result.audio_url);
			if (!ok && audioPlayer.error) voiceError = audioPlayer.error;
		} catch (cause) {
			voiceError =
				cause instanceof ApiError ? cause.message : 'Voice is not available right now.';
		} finally {
			testingVoice = false;
		}
	}

	function chooseTheme(next: ThemePreference) {
		themePreference = next;
		setThemePreference(next);
	}

	async function runSetupAgain() {
		if (savingApp || savingCharacter || savingProfile) return;
		try {
			await patchJson('/api/me', {
				settings: { onboarding_completed: false, onboarding_step: 'theme' }
			});
			await appState.load();
			await goto('/onboarding');
		} catch (cause) {
			appError = cause instanceof ApiError ? cause.message : 'Could not restart setup.';
		}
	}

	async function reloadFromServer() {
		hydrated = false;
		await appState.load();
	}
</script>

<svelte:head>
	<title>Customize · laoshi</title>
</svelte:head>

<main class="page customize">
	<header class="page-head">
		<div>
			<h1 class="page-title">Customize</h1>
		</div>
	</header>

	{#if !appState.me}
		<div class="empty-state">
			{#if appState.error}
				<strong>Could not load your profile</strong>
				<p>{appState.error}</p>
				<button class="btn btn-primary" type="button" onclick={() => appState.load()}>Try again</button>
			{:else}
				<span class="spinner"></span>
				<strong>Loading your study room…</strong>
			{/if}
		</div>
	{:else}
		<div class="settings-grid">
			<div class="wide"><Wardrobe /></div>
			<div class="wide"><Preferences /></div>
			<form class="settings-card card profile-card" onsubmit={saveProfile}>
				<div class="card-heading">
					<div>
						<p class="section-kicker">You</p>
						<h2 class="section-title">Profile</h2>
					</div>
					<div class="profile-preview" aria-hidden="true">
						<span class="profile-pill">
							<ProfileFace icon={profileIcon} frame={appState.me?.settings.frame} />
							<span class="profile-name">{displayName.trim() || 'You'}</span>
						</span>
					</div>
				</div>

				<div class="field">
					<label for="display-name">Display name</label>
					<input
						id="display-name"
						class="input"
						bind:value={displayName}
						maxlength="32"
						placeholder="Your name"
						autocomplete="nickname"
					/>
					<span class="hint">
						Shown in the top-left profile pill. Up to 32 characters; leave empty to use the
						start of your email.
					</span>
				</div>

				<div class="field">
					<span class="label">Profile icon</span>
					<div class="icon-picker" role="group" aria-label="Choose a profile icon">
						{#each PROFILE_ICONS as icon (icon.id)}
							<button
								type="button"
								class="icon-choice"
								class:active={profileIcon === icon.id}
								aria-pressed={profileIcon === icon.id}
								aria-label={icon.label}
								title={icon.label}
								onclick={() => (profileIcon = icon.id)}
							>
								<ProfileIcon name={icon.id} size={26} />
								<span>{icon.label}</span>
							</button>
						{/each}
					</div>
					<span class="hint">Twelve presets, drawn in the app's theme colors. No uploads.</span>
				</div>

				{#if profileError}<p class="error-box" role="alert">{profileError}</p>{/if}
				{#if profileMessage}<p class="saved-msg" role="status">{profileMessage}</p>{/if}

				<div class="form-actions">
					<button class="btn btn-primary" type="submit" disabled={savingProfile}>
						{savingProfile ? 'Saving…' : 'Save profile'}
					</button>
				</div>
			</form>

			<form class="settings-card card character-card" onsubmit={saveCharacter}>
				<div class="card-heading">
					<div>
						<p class="section-kicker">Your tutor</p>
						<h2 class="section-title">Character</h2>
					</div>
					{#if layered}
						<div class="mini-preview" aria-hidden="true"><Avatar parts={{ accessory }} /></div>
					{/if}
				</div>

				<div class="field">
					<label for="char-name">Name</label>
					<input
						id="char-name"
						class="input"
						bind:value={charName}
						maxlength="60"
						placeholder="Laoshi"
						required
					/>
				</div>

				<div class="field">
					<span class="label">Personality</span>
					<div class="presets">
						{#each personalityPresets as preset (preset.label)}
							<button
								class="preset"
								class:active={personality === preset.text}
								type="button"
								onclick={() => usePreset(preset.text)}
								aria-pressed={personality === preset.text}
							>
								{preset.label}
							</button>
						{/each}
					</div>
					<label class="sr-only" for="char-personality">Personality in your own words</label>
					<textarea
						id="char-personality"
						class="textarea"
						bind:value={personality}
						maxlength="2000"
						placeholder="How should your teacher sound? Warm, strict, funny, calm…"
					></textarea>
					<span class="hint">Pick a preset, then edit it. This goes into every prompt.</span>
				</div>

				<fieldset class="style-fields">
					<legend class="label">Teaching style</legend>

					<div class="style-block">
						<span class="style-label">Corrections</span>
						<div class="segmented" role="group" aria-label="Correction timing">
							<button
								type="button"
								class:active={strictness === 'inline'}
								aria-pressed={strictness === 'inline'}
								onclick={() => (strictness = 'inline')}
							>
								Under my messages
							</button>
							<button
								type="button"
								class:active={strictness === 'summary'}
								aria-pressed={strictness === 'summary'}
								onclick={() => (strictness = 'summary')}
							>
								Not in the chat
							</button>
						</div>
					</div>

					<div class="style-block">
						<div class="style-row">
							<label class="style-label" for="switch-speed">Switch speed</label>
							<output for="switch-speed">{Math.round(switchSpeed * 100)}%</output>
						</div>
						<input
							id="switch-speed"
							type="range"
							min="0"
							max="1"
							step="0.05"
							bind:value={switchSpeed}
						/>
						<span class="hint">
							Higher means more Chinese words appear for exposure, sooner.
						</span>
					</div>

					<div class="style-block">
						<div class="style-row">
							<label class="style-label" for="pace">Pace</label>
							<output for="pace">{Math.round(pace * 100)}%</output>
						</div>
						<input id="pace" type="range" min="0" max="1" step="0.05" bind:value={pace} />
						<span class="hint">Higher means brisker, shorter turns.</span>
					</div>
				</fieldset>

				<div class="field">
					{#each languages as language}
						{@const label = language === 'zh' ? 'Mandarin' : 'English'}
						{@const options = filteredVoices.filter((voice) => voice.language === language)}
						<div class="style-block">
							<label class="style-label" for={'voice-' + language}>{label} voice</label>
							<div class="voice-picker">
								<select id={'voice-' + language} class="select" value={selected[language]}
									disabled={!options.length || testingVoice}
									onchange={(e) => chooseVoice(language, e.currentTarget.value)}>
									<option value="">Default</option>
									{#each options as voice (voice.id)}
										<option value={voice.id}>{voice.name || voice.id}{voice.description ? ` · ${voice.description}` : ''}</option>
									{/each}
								</select>
								<button class="btn btn-ghost btn-sm" type="button" disabled={testingVoice}
									aria-label={'Preview ' + label + ' voice'}
									onclick={() => testVoice(language === 'zh' ? '我想买书。' : 'I want to buy a book.')}>
									<Icon name="volume" size={17} /> Test
								</button>
							</div>
						</div>
					{/each}
					<div class="voice-row">
						{#each [['买', 'mǎi'], ['卖', 'mài']] as [sample, reading]}
							<button class="btn btn-ghost btn-sm" type="button" disabled={testingVoice}
								onclick={() => testVoice(sample)}><span lang="zh">{sample}</span> {reading}</button>
						{/each}
						<button class="btn btn-ghost btn-sm" type="button" disabled={testingVoice}
							onclick={() => testVoice('我想买书。 I want to buy a book.')}>Test both</button>
					</div>
					{#if testingVoice}
						<span class="hint" role="status">Loading preview…</span>
					{:else if voicesError}
						<span class="hint error-text">{voicesError}</span>
					{:else if activeProvider !== ttsProvider}
						<span class="hint">Save study settings to switch providers here.</span>
					{:else if !filteredVoices.length}
						<span class="hint">Check the text-to-speech provider in study settings.</span>
					{/if}
					<div class="style-block">
						<div class="style-row">
							<label class="style-label" for="volume">App volume</label>
							<output for="volume">{Math.round(audioPlayer.volume * 100)}%</output>
						</div>
						<input type="range" id="volume" min="0" max="100" step="1"
							value={Math.round(audioPlayer.volume * 100)}
							oninput={(e) => audioPlayer.setVolume(e.currentTarget.valueAsNumber / 100)} />
						<span class="hint">Voices, room sounds and feedback. Saved on this device.</span>
					</div>
					{#if voiceError}<p class="error-box" role="alert">{voiceError}</p>{/if}
				</div>

				{#if layered}
					<div class="field">
						<label for="accessory">Glasses on the drawn teacher</label>
						<select id="accessory" class="select" bind:value={accessory}>
							<option value="none">None</option>
							<option value="glasses">Round glasses</option>
						</select>
					</div>
				{/if}

				{#if characterError}<p class="error-box" role="alert">{characterError}</p>{/if}
				{#if characterMessage}<p class="saved-msg" role="status">{characterMessage}</p>{/if}

				<div class="form-actions">
					<button class="btn btn-primary" type="submit" disabled={savingCharacter}>
						{savingCharacter ? 'Saving…' : 'Save character'}
					</button>
				</div>
			</form>

			<form class="settings-card card app-card" onsubmit={saveApp}>
				<div class="card-heading">
					<div>
						<p class="section-kicker">The app</p>
						<h2 class="section-title">Study settings</h2>
					</div>
				</div>

				<div class="field">
					<span class="label" id="theme-label">Appearance</span>
					<div class="segmented theme-segmented" role="group" aria-labelledby="theme-label">
						{#each themeOptions as option (option)}
							<button
								type="button"
								class:active={themePreference === option}
								aria-pressed={themePreference === option}
								onclick={() => chooseTheme(option)}
							>
								{option === 'light' ? 'Light' : option === 'dark' ? 'Dark' : 'System'}
							</button>
						{/each}
					</div>
					<span class="hint">
						System follows your device's light or dark preference. Saved with your settings.
					</span>
				</div>

				<div class="field">
					<span class="label" id="translations-label">Translations</span>
					<div class="segmented translations-segmented" role="group" aria-labelledby="translations-label">
						{#each translationOptions as option (option)}
							<button
								type="button"
								class:active={translationPreference === option}
								aria-pressed={translationPreference === option}
								onclick={() => (translationPreference = option)}
							>
								{option === 'auto'
									? 'Auto'
									: option === 'always'
										? 'Always'
										: option === 'tap'
											? 'Tap to reveal'
											: 'Off'}
							</button>
						{/each}
					</div>
					<span class="hint">
						Auto shows English under your teacher's lines up to HSK 2, lets you tap to reveal at HSK
						3 and 4, and turns translations off from HSK 5.
					</span>
				</div>

				<div class="field">
					<label for="new-words">New words per day</label>
					<input
						id="new-words"
						class="input"
						type="number"
						min="0"
						max="100"
						step="1"
						bind:value={newWords}
						disabled={savingApp}
					/>
					<span class="hint">New cards introduced by the review queue. 0 pauses new words.</span>
				</div>

				<div class="field">
					<label for="known-days">Known threshold (days of stability)</label>
					<input
						id="known-days"
						class="input"
						type="number"
						min="1"
						max="3650"
						step="1"
						bind:value={knownDays}
						disabled={savingApp}
					/>
					<span class="hint">
						A word counts as known when its FSRS stability reaches this many days and the last
						rating was not Again.
					</span>
				</div>

				<label class="toggle-row" for="voice-enabled">
					<span class="toggle-copy">
						<span class="label">Voice</span>
						<span class="hint">
							Talk with your teacher and dictate messages. Words and examples can be heard even when
							this is off.
						</span>
					</span>
					<input id="voice-enabled" type="checkbox" bind:checked={voiceEnabled} />
				</label>

				<label class="toggle-row" for="effects">
					<span class="toggle-copy">
						<span class="label">Interaction sounds</span>
						<span class="hint">Soft taps and answer feedback. Saved on this device.</span>
					</span>
					<input id="effects" type="checkbox" checked={audioPlayer.effects}
						onchange={(e) => audioPlayer.setEffects(e.currentTarget.checked)} />
				</label>

				<label class="toggle-row" for="autoplay-word">
					<span class="toggle-copy">
						<span class="label">Autoplay word on reveal</span>
						<span class="hint">
							Play the word's pronunciation as soon as you reveal a card. Card audio works even
							when chat voice is off.
						</span>
					</span>
					<input id="autoplay-word" type="checkbox" bind:checked={autoplayWord} />
				</label>

				<div class="field">
					<label for="stt-provider">Speech-to-text provider</label>
					<select id="stt-provider" class="select" bind:value={sttProvider}>
						{#each sttProviders as provider (provider)}
							<option value={provider}>
								{provider === 'local'
									? 'Local (faster-whisper)'
									: provider === 'cloud'
										? 'Cloud (OpenAI-compatible)'
										: provider}
							</option>
						{/each}
					</select>
				</div>

				<div class="field">
					<label for="tts-provider">Text-to-speech provider</label>
					<select id="tts-provider" class="select" bind:value={ttsProvider}>
						{#if !providers.includes(ttsProvider)}
							<option disabled value={ttsProvider}>{ttsProvider} (unavailable)</option>
						{/if}
						{#each providers as provider (provider)}
							<option value={provider}>{provider === 'local' ? 'Local (Kokoro)' : provider === 'edge' ? 'Cloud (edge-tts)' : provider}</option>
						{/each}
					</select>
					<span class="hint">
						Cloud sends spoken text to Microsoft. Short Chinese words play 25% slower.
						Local runs on your server. Save settings to apply the provider.
					</span>
				</div>

				<details class="advanced">
					<summary>Advanced</summary>
					<div class="field">
						<label for="learning-steps">Learning steps</label>
						<input
							id="learning-steps"
							class="input"
							bind:value={learningSteps}
							placeholder="1m 10m"
							spellcheck="false"
							autocomplete="off"
							disabled={savingApp}
						/>
						<span class="hint">
							Short FSRS intervals for new cards, in the order they are shown. Use seconds,
							minutes, hours or days, e.g. <code>1m 10m</code>. Leave empty to graduate new
							cards after the first rating. Default: 1m 10m.
						</span>
					</div>
				</details>

				{#if appError}<p class="error-box" role="alert">{appError}</p>{/if}
				{#if appMessage}<p class="saved-msg" role="status">{appMessage}</p>{/if}

				<div class="form-actions">
					<button class="btn btn-primary" type="submit" disabled={savingApp}>
						{savingApp ? 'Saving…' : 'Save settings'}
					</button>
				</div>
			</form>
		</div>

		<section id="account" class="account-card card">
			<div>
				<p class="section-kicker">Account</p>
				<h2 class="section-title">One owner, one study room</h2>
				<p class="muted small">
					Signed in as <strong>{appState.me.user.email ?? 'owner'}</strong>. Accounts are created
					by the owner in Supabase; there is no sign-up page.
				</p>
			</div>
			<div class="row wrap">
				<button class="btn btn-ghost" type="button" onclick={runSetupAgain}>
					<Icon name="revise" size={18} /> Run setup again
				</button>
				<button class="btn btn-ghost" type="button" onclick={reloadFromServer}>
					<Icon name="revise" size={18} /> Reload from server
				</button>
				<SignOut class="btn btn-danger"><Icon name="arrow-left" size={18} /> Sign out</SignOut>
			</div>
		</section>
	{/if}
</main>

<style>
	.customize {
		max-width: 1100px;
	}

	.settings-grid {
		display: grid;
		grid-template-columns: minmax(0, 1.12fr) minmax(0, 0.88fr);
		gap: 20px;
		align-items: start;
	}

	.settings-card {
		display: grid;
		gap: 16px;
		padding: clamp(18px, 3vw, 28px);
	}

	.wide,
	.profile-card {
		grid-column: 1 / -1;
	}

	.profile-preview {
		padding-top: 4px;
	}

	.profile-pill {
		display: inline-flex;
		align-items: center;
		gap: 8px;
		min-height: 46px;
		padding: 4px 12px 4px 4px;
		border: 1px solid var(--line);
		border-radius: 999px;
		background: color-mix(in srgb, var(--card) 70%, transparent);
		font-weight: 700;
		font-size: var(--text-sm);
	}

	.profile-name {
		max-width: 180px;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.icon-picker {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(92px, 1fr));
		gap: 8px;
	}

	.icon-choice {
		display: grid;
		justify-items: center;
		gap: 4px;
		min-height: 82px;
		padding: 10px 6px 8px;
		border: 1px solid var(--line);
		border-radius: var(--radius-sm);
		background: var(--card-bright);
		color: var(--ink-soft);
		font-size: 0.68rem;
		font-weight: 700;
		line-height: 1.2;
	}

	.icon-choice:hover {
		border-color: var(--line-strong);
		color: var(--ink);
	}

	.icon-choice.active {
		background: var(--jade-wash);
		border-color: var(--jade);
		color: var(--jade-deep);
	}

	.card-heading {
		display: flex;
		align-items: flex-start;
		justify-content: space-between;
		gap: 14px;
	}

	.section-kicker {
		font-family: var(--font-display);
		font-style: italic;
		font-size: var(--text-sm);
		color: var(--cinnabar-deep);
		margin-bottom: 2px;
	}

	.mini-preview {
		width: 86px;
		flex: 0 0 auto;
		align-self: flex-start;
		margin-top: -12px;
	}

	.presets {
		display: flex;
		flex-wrap: wrap;
		gap: 6px;
	}

	.preset {
		min-height: 44px;
		padding: 0 12px;
		border: 1px solid var(--line);
		border-radius: 999px;
		background: var(--card-bright);
		color: var(--ink-soft);
		font-size: var(--text-xs);
		font-weight: 700;
	}

	.preset:hover {
		border-color: var(--line-strong);
	}

	.preset.active {
		background: var(--solid);
		border-color: var(--solid);
		color: var(--on-solid);
	}

	.style-fields {
		min-width: 0;
		display: grid;
		gap: 14px;
		margin: 0;
		padding: 0;
		border: 0;
	}

	.style-fields legend {
		padding: 0;
		margin-bottom: 2px;
	}

	.style-block {
		display: grid;
		gap: 6px;
	}

	.style-row {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 10px;
	}

	.style-label {
		font-weight: 700;
		font-size: var(--text-sm);
		color: var(--ink-soft);
	}

	output {
		font-family: var(--font-display);
		font-size: 1rem;
		color: var(--cinnabar-deep);
		font-variant-numeric: tabular-nums;
	}

	input[type='range'] {
		width: 100%;
		accent-color: var(--cinnabar);
		min-height: 32px;
	}

	.segmented {
		display: grid;
		grid-template-columns: 1fr 1fr;
		border: 1px solid var(--line-strong);
		border-radius: var(--radius-sm);
		overflow: hidden;
	}

	.segmented.theme-segmented {
		grid-template-columns: repeat(3, 1fr);
	}

	.segmented.translations-segmented {
		grid-template-columns: repeat(4, 1fr);
	}

	.segmented button {
		min-height: 46px;
		padding: 0 12px;
		border: 0;
		background: var(--card-bright);
		color: var(--ink-soft);
		font-size: var(--text-sm);
		font-weight: 700;
	}

	.segmented button + button {
		border-left: 1px solid var(--line);
	}

	.segmented button.active {
		background: var(--solid);
		color: var(--on-solid);
	}

	.voice-picker {
		display: grid;
		grid-template-columns: minmax(0, 1fr) auto;
		gap: 8px;
	}

	.voice-row {
		display: flex;
		align-items: center;
		flex-wrap: wrap;
		gap: 8px;
	}

	.error-text {
		color: var(--cinnabar-deep);
	}

	.saved-msg {
		padding: 9px 12px;
		border-radius: var(--radius-sm);
		background: var(--jade-wash);
		color: var(--jade-deep);
		font-size: var(--text-sm);
		font-weight: 700;
	}

	.form-actions {
		display: flex;
		justify-content: flex-start;
		padding-top: 2px;
	}

	.advanced {
		border: 1px solid var(--line);
		border-radius: var(--radius-sm);
		background: color-mix(in srgb, var(--card-bright) 50%, transparent);
		padding: 0 14px;
	}

	.advanced summary {
		padding: 14px 0;
		cursor: pointer;
		font-size: var(--text-sm);
		font-weight: 700;
		color: var(--ink-soft);
	}

	.advanced[open] summary {
		border-bottom: 1px solid var(--line);
	}

	.advanced .field {
		padding: 14px 0;
	}

	.toggle-row {
		display: flex;
		align-items: flex-start;
		justify-content: space-between;
		gap: 14px;
		padding: 14px;
		border: 1px solid var(--line);
		border-radius: var(--radius-sm);
		background: color-mix(in srgb, var(--card-bright) 50%, transparent);
		cursor: pointer;
	}

	.toggle-copy {
		display: grid;
		gap: 3px;
	}

	.toggle-row input {
		width: 22px;
		height: 22px;
		flex: 0 0 auto;
		accent-color: var(--cinnabar);
	}

	code {
		font-size: 0.9em;
		padding: 1px 4px;
		border-radius: 4px;
		background: color-mix(in srgb, var(--ink) 7%, transparent);
	}

	.account-card {
		display: flex;
		align-items: flex-start;
		justify-content: space-between;
		gap: 18px;
		flex-wrap: wrap;
		margin-top: 20px;
		padding: clamp(18px, 3vw, 28px);
		scroll-margin-top: 16px;
	}

	.account-card > div:first-child {
		display: grid;
		gap: 6px;
		max-width: 60ch;
	}

	@media (max-width: 860px) {
		.settings-grid {
			grid-template-columns: 1fr;
		}
	}

	@media (max-width: 520px) {
		.mini-preview {
			width: 70px;
		}

		.segmented {
			grid-template-columns: 1fr;
		}

		.segmented button + button {
			border-left: 0;
			border-top: 1px solid var(--line);
		}

		.segmented.translations-segmented {
			grid-template-columns: 1fr 1fr;
		}

		.segmented.translations-segmented button + button {
			border-left: 0;
			border-top: 1px solid var(--line);
		}
	}
</style>
