<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { ApiError, patchJson, postJson } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import { audioPlayer } from '$lib/audio.svelte';
	import { setThemePreference } from '$lib/theme';
	import type {
		OnboardingGreeting,
		OnboardingStep,
		PlacementAnswerResult,
		PlacementResultInfo,
		PlacementStart,
		TestItem,
		ThemePreference,
		TranslationPreference
	} from '$lib/types';
	import { PROFILE_ICONS, profileIconId, profileIconValue } from '$lib/profileIcons';
	import type { ProfileIconId } from '$lib/profileIcons';
	import { PERSONALITY_PRESETS, personalityPreset } from '$lib/personality';
	import type { PersonalityPresetId } from '$lib/personality';
	import {
		ONBOARDING_STEPS,
		STYLE_QUESTIONS,
		stepIndex,
		styleAnswersFromCharacter,
		styleResult
	} from '$lib/onboarding';
	import type { MistakeTiming, StyleAnswers } from '$lib/onboarding';
	import Avatar from '$lib/components/Avatar.svelte';
	import Teacher from '$lib/components/Teacher.svelte';
	import Icon from '$lib/components/Icon.svelte';
	import ProfileIcon from '$lib/components/ProfileIcon.svelte';
	import TokenText from '$lib/components/TokenText.svelte';
	import Translation from '$lib/components/Translation.svelte';

	const themeOptions: ThemePreference[] = ['light', 'dark', 'system'];
	const translationOptions: TranslationPreference[] = ['auto', 'always', 'tap', 'off'];
	const stepTitles: Record<string, { kicker: string; title: string; sub: string }> = {
		theme: {
			kicker: 'First, the room',
			title: 'Choose your light.',
			sub: 'Pick how the app looks. It changes right away, so the rest of setup uses it.'
		},
		profile: {
			kicker: 'You',
			title: 'What should we call you?',
			sub: 'Your teacher uses this name too.'
		},
		placement: {
			kicker: 'Placement',
			title: 'Where is your Chinese today?',
			sub: 'A short adaptive check finds a good starting band. It is not a pass/fail exam.'
		},
		style: {
			kicker: 'Teaching style',
			title: 'How do you like to learn?',
			sub: 'Four quick preferences become your tutor’s personality and correction habits.'
		},
		laoshi: {
			kicker: 'Your tutor',
			title: 'Meet your teacher.',
			sub: 'Give your tutor a name and shape the look. You can change everything later.'
		},
		goal: {
			kicker: 'Daily habit',
			title: 'Set today’s rhythm.',
			sub: 'A small daily goal is easier to keep. You can adjust it any time in Customize.'
		},
		finish: {
			kicker: 'Ready',
			title: 'Your study room is ready.',
			sub: 'Your teacher has something to say before you begin.'
		}
	};

	let step = $state<OnboardingStep>('theme');
	let initialized = $state(false);
	let busy = $state(false);
	let error = $state<string | null>(null);
	let me = $derived(appState.me);
	let teacherName = $derived(me?.character.name ?? '林月');
	let layered = $derived(me?.character.avatar_parts.renderer === 'rig');
	let stepMeta = $derived(stepTitles[step] ?? stepTitles.theme);
	let stepNumber = $derived(stepIndex(step) + 1);
	let totalSteps = ONBOARDING_STEPS.length;
	let translationMode = $derived(me?.translation_mode ?? 'off');

	let themePreference = $state<ThemePreference>('system');
	let savedTheme = $state<ThemePreference>('system');

	let displayName = $state('');
	let profileIcon = $state<ProfileIconId>('seal');

	let placementMode = $state<'choice' | 'test' | 'result'>('choice');
	let placementTestId = $state('');
	let placementItem = $state<TestItem | null>(null);
	let placementBand = $state(1);
	let placementAnswered = $state(0);
	let placementResult = $state<PlacementResultInfo | null>(null);
	let placementBusy = $state(false);
	let placementError = $state<string | null>(null);
	let lastPlacementCorrect = $state<boolean | null>(null);

	let styleAnswers = $state<StyleAnswers>({
		mistake: 'inline',
		vibe: 'chill',
		exposure: 'steady',
		pace: 'steady'
	});
	let stylePreset = $state<PersonalityPresetId>('warm');
	let stylePersonality = $state('');
	let styleStrictness = $state<MistakeTiming>('inline');
	let styleSwitch = $state(0.5);
	let stylePace = $state(0.5);

	let charName = $state('Laoshi');
	let personality = $state('');
	let accessory = $state('none');

	let newWords = $state(10);
	let autoplayWord = $state(true);
	let translationPreference = $state<TranslationPreference>('auto');

	let greeting = $state<OnboardingGreeting | null>(null);
	let greetingLoading = $state(false);
	let greetingError = $state<string | null>(null);
	let greetingRequested = $state(false);
	let greetingAudioLoading = $state(false);
	let greetingAudioError = $state<string | null>(null);
	let greetingAudioUrl = $state<string | null>(null);
	let greetingAudioActive = $state(false);

	let greetingName = $derived(
		me?.user.display_name?.trim() || me?.user.email?.split('@')[0] || 'friend'
	);
	let placementLevel = $derived(Math.max(1, me?.settings.placement_band ?? 1));
	let placementLevelLabel = $derived(placementLevel >= 7 ? '7-9' : String(placementLevel));
	let fallbackGreeting = $derived(
		`Hi ${greetingName}, I’m ${charName}. Let’s begin at HSK ${placementLevelLabel}.`
	);

	function applyStyleResult() {
		const result = styleResult(styleAnswers);
		stylePreset = result.presetId;
		stylePersonality = result.personality;
		styleStrictness = result.correction_strictness;
		styleSwitch = result.switch_speed;
		stylePace = result.pace;
	}

	function syncFromMe() {
		const current = appState.me;
		if (!current) return;
		themePreference = current.settings.theme ?? 'system';
		savedTheme = themePreference;
		displayName = current.user.display_name ?? '';
		profileIcon = profileIconId(current.user.avatar_url);
		charName = current.character.name;
		personality = current.character.personality;
		accessory =
			typeof current.character.avatar_parts?.accessory === 'string'
				? (current.character.avatar_parts.accessory as string)
				: 'none';
		newWords = current.settings.new_words_per_day;
		autoplayWord = current.settings.autoplay_word_on_reveal !== false;
		translationPreference = current.settings.translations ?? 'auto';
		styleAnswers = styleAnswersFromCharacter(current.character);
		applyStyleResult();
	}

	function initialize() {
		if (initialized || !appState.me) return;
		syncFromMe();
		const persisted = appState.me.settings.onboarding_step;
		const valid = ONBOARDING_STEPS.includes(persisted as Exclude<OnboardingStep, 'done'>);
		step = persisted === 'done' || !valid ? 'finish' : persisted;
		initialized = true;
		if (step === 'finish') void loadGreeting();
	}

	$effect(() => {
		if (appState.me) initialize();
	});

	$effect(() => {
		if (initialized && step === 'finish') void loadGreeting();
	});

	function nextStep(current: OnboardingStep): OnboardingStep {
		const index = ONBOARDING_STEPS.indexOf(current as Exclude<OnboardingStep, 'done'>);
		if (index < 0 || index >= ONBOARDING_STEPS.length - 1) return 'done';
		return ONBOARDING_STEPS[index + 1];
	}

	interface AdvanceOptions {
		mePatch?: Record<string, unknown>;
		characterPatch?: Record<string, unknown>;
		settingsPatch?: Record<string, unknown>;
	}

	async function advance(next: OnboardingStep, options: AdvanceOptions = {}) {
		if (busy || !appState.me) return;
		busy = true;
		error = null;
		try {
			if (options.characterPatch) {
				await patchJson(`/api/characters/${appState.me.character.id}`, options.characterPatch);
			}
			const body: Record<string, unknown> = { ...(options.mePatch ?? {}) };
			body.settings = { ...(options.settingsPatch ?? {}), onboarding_step: next };
			await patchJson('/api/me', body);
			step = next;
			await appState.load();
			syncFromMe();
		} catch (cause) {
			error = cause instanceof ApiError ? cause.message : 'Could not save this step.';
		} finally {
			busy = false;
		}
	}

	async function skipCurrent() {
		if (step === 'finish') {
			await completeOnboarding();
			return;
		}
		if (step === 'theme') {
			setThemePreference(savedTheme);
			themePreference = savedTheme;
		}
		await advance(nextStep(step));
	}

	async function saveTheme() {
		setThemePreference(themePreference);
		await advance('profile', { settingsPatch: { theme: themePreference } });
	}

	function chooseTheme(option: ThemePreference) {
		themePreference = option;
		setThemePreference(option);
	}

	async function saveProfile() {
		await advance('placement', {
			mePatch: {
				display_name: displayName.trim() || null,
				avatar_url: profileIconValue(profileIcon)
			}
		});
	}

	async function chooseBeginner() {
		if (placementBusy) return;
		placementBusy = true;
		placementError = null;
		try {
			const result = await postJson<PlacementResultInfo>('/api/placement/beginner');
			placementResult = result;
			placementMode = 'result';
			placementItem = null;
			await appState.load();
			syncFromMe();
		} catch (cause) {
			placementError =
				cause instanceof ApiError ? cause.message : 'Could not save your placement choice.';
		} finally {
			placementBusy = false;
		}
	}

	async function startPlacementTest() {
		if (placementBusy) return;
		placementBusy = true;
		placementError = null;
		lastPlacementCorrect = null;
		try {
			const data = await postJson<PlacementStart>('/api/placement/start');
			placementTestId = data.test_id;
			placementItem = data.item;
			placementBand = data.band;
			placementAnswered = data.answered;
			placementMode = 'test';
		} catch (cause) {
			placementError =
				cause instanceof ApiError ? cause.message : 'Could not start the placement test.';
		} finally {
			placementBusy = false;
		}
	}

	async function answerPlacement(index: number) {
		if (placementBusy || !placementItem) return;
		placementBusy = true;
		placementError = null;
		try {
			const result = await postJson<PlacementAnswerResult>(
				`/api/placement/${placementTestId}/answer`,
				{ answer: index }
			);
			lastPlacementCorrect = result.correct;
			placementAnswered = result.answered ?? placementAnswered;
			if (result.finished) {
				placementResult = {
					result_band: result.result_band ?? 0,
					label: result.label ?? '0',
					starting_band: result.starting_band ?? 1,
					starting_label: result.starting_label ?? '1'
				};
				placementMode = 'result';
				placementItem = null;
				await appState.load();
				syncFromMe();
			} else if (result.item) {
				placementItem = result.item;
				placementBand = result.band ?? placementBand;
			}
		} catch (cause) {
			placementError =
				cause instanceof ApiError ? cause.message : 'Could not record that answer.';
		} finally {
			placementBusy = false;
		}
	}

	async function playPlacementAudio() {
		if (!placementItem?.audio_url) return;
		await audioPlayer.unlock();
		await audioPlayer.play(placementItem.audio_url);
	}

	function answerStyle(id: keyof StyleAnswers, value: string) {
		styleAnswers = { ...styleAnswers, [id]: value } as StyleAnswers;
		applyStyleResult();
	}

	function chooseStylePreset(id: PersonalityPresetId) {
		stylePreset = id;
		stylePersonality = personalityPreset(id).text;
	}

	async function saveStyle() {
		await advance('laoshi', {
			characterPatch: {
				personality: stylePersonality,
				teaching_style: {
					correction_strictness: styleStrictness,
					pace: stylePace,
					switch_speed: styleSwitch
				}
			}
		});
	}

	async function saveLaoshi() {
		if (!charName.trim()) {
			error = 'Give your tutor a name first.';
			return;
		}
		await advance('goal', {
			characterPatch: {
				name: charName.trim(),
				personality,
				avatar_parts: { ...(appState.me?.character.avatar_parts ?? {}), accessory }
			}
		});
	}

	async function saveGoal() {
		const count = Math.max(0, Math.min(100, Math.round(Number(newWords) || 0)));
		newWords = count;
		await advance('finish', {
			settingsPatch: {
				new_words_per_day: count,
				autoplay_word_on_reveal: autoplayWord,
				translations: translationPreference
			}
		});
	}

	async function completeOnboarding() {
		if (busy || !appState.me) return;
		busy = true;
		error = null;
		try {
			await patchJson('/api/me', {
				settings: { onboarding_completed: true, onboarding_step: 'done' }
			});
			await appState.load();
			await goto('/', { replaceState: true });
		} catch (cause) {
			error = cause instanceof ApiError ? cause.message : 'Could not finish setup.';
		} finally {
			busy = false;
		}
	}

	async function loadGreeting() {
		if (greetingLoading || greetingRequested) return;
		audioPlayer.stop();
		greetingAudioLoading = false;
		greetingAudioError = null;
		greetingAudioUrl = null;
		greetingAudioActive = false;
		greetingRequested = true;
		greetingLoading = true;
		greetingError = null;
		try {
			greeting = await postJson<OnboardingGreeting>('/api/onboarding/greeting');
		} catch (cause) {
			greetingError =
				cause instanceof ApiError ? cause.message : `${teacherName} could not say hello right now.`;
		} finally {
			greetingLoading = false;
		}
	}

	async function retryGreeting() {
		greetingRequested = false;
		await loadGreeting();
	}

	async function toggleGreetingAudio() {
		if (!greeting) return;
		if (greetingAudioLoading || (greetingAudioActive && audioPlayer.playing)) {
			audioPlayer.stop();
			greetingAudioLoading = false;
			greetingAudioActive = false;
			return;
		}
		audioPlayer.stop();
		greetingAudioActive = true;
		greetingAudioLoading = true;
		greetingAudioError = null;
		try {
			let url = greetingAudioUrl || greeting.audio_url || '';
			if (!url) {
				const result = await postJson<{ audio_url: string }>('/api/voice/tts', {
					text: greeting.reply
				});
				url = result.audio_url;
				greetingAudioUrl = url;
			}
			if (!greetingAudioActive) return;
			await audioPlayer.unlock();
			const ok = await audioPlayer.play(url);
			if (!ok) {
				greetingAudioError = audioPlayer.error ?? 'Audio could not be played.';
			}
		} catch (cause) {
			if (!greetingAudioActive) return;
			greetingAudioError =
				cause instanceof ApiError ? cause.message : 'Audio could not be played.';
		} finally {
			if (greetingAudioActive) greetingAudioLoading = false;
		}
	}

	onMount(() => {
		void appState.load();
		return () => {
			audioPlayer.stop();
		};
	});
</script>

<svelte:head>
	<title>Setup · laoshi</title>
</svelte:head>

<main class="onboarding">
	<header class="onb-head">
		<div class="onb-progress">
			<p class="page-kicker">Setup · {stepNumber} of {totalSteps}</p>
			<div class="progress-track" aria-hidden="true">
				<span class="progress-fill" style={`width: ${(stepNumber / totalSteps) * 100}%`}></span>
			</div>
		</div>
		{#if step !== 'placement'}
			<button class="btn btn-quiet btn-sm" type="button" onclick={skipCurrent} disabled={busy}>
				Skip
			</button>
		{/if}
	</header>

	{#if !me}
		<section class="panel onb-panel">
			<div class="empty-state">
				<span class="spinner"></span>
				<strong>Opening your study room…</strong>
			</div>
		</section>
	{:else}
		<section class="panel onb-panel" aria-live="polite">
			<div class="onb-title">
				<p class="page-kicker">{stepMeta.kicker}</p>
				<h1 class="page-title">{stepMeta.title}</h1>
				<p class="page-sub">{stepMeta.sub}</p>
			</div>

			{#if error}<p class="error-box" role="alert">{error}</p>{/if}

			{#if step === 'theme'}
				<div class="theme-grid" role="group" aria-label="Choose a theme">
					{#each themeOptions as option (option)}
						<button
							type="button"
							class="theme-choice"
							class:active={themePreference === option}
							aria-pressed={themePreference === option}
							onclick={() => chooseTheme(option)}
						>
							<span class="swatch swatch-{option}" aria-hidden="true">
								<span></span><span></span><span></span>
							</span>
							<strong>{option === 'light' ? 'Light' : option === 'dark' ? 'Dark' : 'System'}</strong>
							<span class="hint">
								{option === 'light'
									? 'Warm paper, dark ink.'
									: option === 'dark'
										? 'Low light, soft contrast.'
										: 'Follow your device.'}
							</span>
						</button>
					{/each}
				</div>
				<div class="onb-actions">
					<button class="btn btn-primary" type="button" onclick={saveTheme} disabled={busy}>
						Continue
					</button>
				</div>
			{:else if step === 'profile'}
				<div class="onb-grid two">
					<div class="field">
						<label for="onb-name">Display name</label>
						<input
							id="onb-name"
							class="input"
							maxlength="32"
							placeholder="Your name"
							autocomplete="nickname"
							bind:value={displayName}
						/>
						<span class="hint">Up to 32 characters.</span>
					</div>
					<div class="profile-preview" aria-hidden="true">
						<span class="profile-pill">
							<span class="profile-face"><ProfileIcon name={profileIcon} size={26} /></span>
							<span>{displayName.trim() || 'You'}</span>
						</span>
					</div>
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
				</div>
				<div class="onb-actions">
					<button class="btn btn-primary" type="button" onclick={saveProfile} disabled={busy}>
						Continue
					</button>
				</div>
			{:else if step === 'placement'}
				{#if placementError}
					<p class="error-box" role="alert">{placementError}</p>
				{/if}

				{#if placementMode === 'choice'}
					<div class="placement-choice-list">
						<button
							class="placement-choice"
							type="button"
							onclick={chooseBeginner}
							disabled={placementBusy}
						>
							<span class="placement-choice-mark">1</span>
							<span>
								<strong>I am a total beginner</strong>
								<span class="hint">Skip the test and start at HSK 1.</span>
							</span>
						</button>
						<button
							class="placement-choice"
							type="button"
							onclick={startPlacementTest}
							disabled={placementBusy}
						>
							<span class="placement-choice-mark">2</span>
							<span>
								<strong>Test me</strong>
								<span class="hint">A short adaptive check, at most 25 items.</span>
							</span>
						</button>
					</div>
				{:else if placementMode === 'test' && placementItem}
					<div class="placement-status">
						<span class="chip chip-band">HSK {placementBand >= 7 ? '7-9' : placementBand}</span>
						<span class="muted small">Item {placementAnswered + 1} · at most 25</span>
						{#if lastPlacementCorrect !== null}
							<span class="placement-feedback" class:correct={lastPlacementCorrect}>
								{lastPlacementCorrect ? 'Correct' : 'Not quite'}
							</span>
						{/if}
					</div>
					{#if placementItem.type === 'listening'}
						<button
							class="btn btn-ghost listen-btn"
							type="button"
							onclick={playPlacementAudio}
							disabled={!placementItem.audio_url}
						>
							<Icon name="volume" size={18} /> Listen
						</button>
					{/if}
					<h2 class="placement-prompt cjk-display">{placementItem.prompt}</h2>
					<div class="choice-grid" role="group" aria-label="Choose an answer">
						{#each placementItem.choices ?? [] as choice, index (index)}
							<button
								type="button"
								class="answer-choice"
								onclick={() => answerPlacement(index)}
								disabled={placementBusy}
							>
								{choice}
							</button>
						{/each}
					</div>
				{:else if placementMode === 'result' && placementResult}
					<div class="placement-result">
						<p class="page-kicker">Placement result</p>
						<h2>
							{#if placementResult.result_band > 0}
								Highest band passed: HSK {placementResult.label}
							{:else}
								Starting at HSK 1
							{/if}
						</h2>
						<p class="muted">
							{#if placementResult.result_band > 0}
								New words will start at HSK {placementResult.starting_label}. Words from the
								bands you passed are in your deck as seen, with a longer first review interval.
							{:else}
								We’ll begin with the HSK 1 words and move up as you learn them.
							{/if}
						</p>
					</div>
					<div class="onb-actions">
						<button class="btn btn-primary" type="button" onclick={() => advance('style')} disabled={busy}>
							Continue
						</button>
					</div>
				{/if}
			{:else if step === 'style'}
				<div class="style-questions">
					{#each STYLE_QUESTIONS as question (question.id)}
						<div class="style-question">
							<span class="label">{question.prompt}</span>
							<div class="option-row" role="group" aria-label={question.prompt}>
								{#each question.options as option (option.value)}
									<button
										type="button"
										class="option-pill"
										class:active={styleAnswers[question.id] === option.value}
										aria-pressed={styleAnswers[question.id] === option.value}
										onclick={() => answerStyle(question.id, option.value)}
									>
										{option.label}
									</button>
								{/each}
							</div>
						</div>
					{/each}
				</div>

				<div class="style-result">
					<p class="page-kicker">Your tutor, so far</p>
					<p class="style-result-line">
						<strong>{PERSONALITY_PRESETS.find((preset) => preset.id === stylePreset)?.label}</strong>
						<span>·</span>
						<span>{styleStrictness === 'inline' ? 'Corrects at once' : 'Lets you keep talking'}</span>
						<span>·</span>
						<span>{Math.round(styleSwitch * 100)}% new Chinese</span>
					</p>
					<div class="style-result-controls">
						<div class="field">
							<span class="label">Personality preset</span>
							<div class="option-row">
								{#each PERSONALITY_PRESETS as preset (preset.id)}
									<button
										type="button"
										class="option-pill"
										class:active={stylePreset === preset.id}
										aria-pressed={stylePreset === preset.id}
										onclick={() => chooseStylePreset(preset.id)}
									>
										{preset.label}
									</button>
								{/each}
							</div>
						</div>
						<div class="style-result-grid">
							<div class="field">
								<span class="label">Corrections</span>
								<div class="segmented" role="group" aria-label="Correction timing">
									<button
										type="button"
										class:active={styleStrictness === 'inline'}
										aria-pressed={styleStrictness === 'inline'}
										onclick={() => (styleStrictness = 'inline')}
									>
										At once
									</button>
									<button
										type="button"
										class:active={styleStrictness === 'summary'}
										aria-pressed={styleStrictness === 'summary'}
										onclick={() => (styleStrictness = 'summary')}
									>
										At the end
									</button>
								</div>
							</div>
							<div class="field">
								<label class="label" for="onb-switch">Switch speed</label>
								<input id="onb-switch" type="range" min="0" max="1" step="0.05" bind:value={styleSwitch} />
								<span class="hint">{Math.round(styleSwitch * 100)}% new Chinese allowed.</span>
							</div>
							<div class="field">
								<label class="label" for="onb-pace">Pace</label>
								<input id="onb-pace" type="range" min="0" max="1" step="0.05" bind:value={stylePace} />
								<span class="hint">{Math.round(stylePace * 100)}% — higher is brisker.</span>
							</div>
						</div>
					</div>
				</div>
				<div class="onb-actions">
					<button class="btn btn-primary" type="button" onclick={saveStyle} disabled={busy}>
						Continue
					</button>
				</div>
			{:else if step === 'laoshi'}
				<div class="laoshi-layout">
					<div class="laoshi-preview" aria-hidden="true">
						{#if layered}<Avatar parts={{ accessory }} />{:else}<Teacher />{/if}
					</div>
					<div class="laoshi-fields">
						<div class="field">
							<label for="onb-tutor-name">Tutor name</label>
							<input
								id="onb-tutor-name"
								class="input"
								maxlength="60"
								required
								bind:value={charName}
							/>
						</div>
						<div class="field">
							<span class="label">Personality</span>
							<div class="option-row">
								{#each PERSONALITY_PRESETS as preset (preset.id)}
									<button
										type="button"
										class="option-pill"
										class:active={personality === preset.text}
										aria-pressed={personality === preset.text}
										onclick={() => (personality = preset.text)}
									>
										{preset.label}
									</button>
								{/each}
							</div>
							<label class="sr-only" for="onb-personality">Personality in your own words</label>
							<textarea
								id="onb-personality"
								class="textarea"
								maxlength="2000"
								bind:value={personality}
							></textarea>
							<span class="hint">Pick a preset, then edit it in your own words.</span>
						</div>
						{#if layered}
							<div class="field">
								<label for="onb-accessory">Glasses</label>
								<select id="onb-accessory" class="select" bind:value={accessory}>
									<option value="none">No accessory</option>
									<option value="glasses">Round glasses</option>
								</select>
							</div>
						{/if}
					</div>
				</div>
				<div class="onb-actions">
					<button class="btn btn-primary" type="button" onclick={saveLaoshi} disabled={busy}>
						Continue
					</button>
				</div>
			{:else if step === 'goal'}
				<div class="field">
					<span class="label">New words per day</span>
					<div class="option-row">
						{#each [5, 10, 20] as option (option)}
							<button
								type="button"
								class="option-pill"
								class:active={newWords === option}
								aria-pressed={newWords === option}
								onclick={() => (newWords = option)}
							>
								{option}
							</button>
						{/each}
						<label class="custom-goal">
							<span class="sr-only">Custom new words per day</span>
							<input
								class="input"
								type="number"
								min="0"
								max="100"
								step="1"
								bind:value={newWords}
							/>
							<span class="hint">custom</span>
						</label>
					</div>
					<span class="hint">New cards introduced by the review queue. 0 pauses new words.</span>
				</div>
				<label class="toggle-row" for="onb-autoplay">
					<span class="toggle-copy">
						<span class="label">Autoplay word audio</span>
						<span class="hint">Play a word as soon as you reveal its card.</span>
					</span>
					<input id="onb-autoplay" type="checkbox" bind:checked={autoplayWord} />
				</label>
				<div class="field">
					<span class="label" id="onb-translations-label">Translations</span>
					<div
						class="segmented translations-segmented"
						role="group"
						aria-labelledby="onb-translations-label"
					>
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
						Auto shows English up to HSK 2, lets you tap at HSK 3 and 4, and turns
						translations off from HSK 5.
					</span>
				</div>
				<div class="onb-actions">
					<button class="btn btn-primary" type="button" onclick={saveGoal} disabled={busy}>
						Continue
					</button>
				</div>
			{:else if step === 'finish'}
				<div class="finish-layout">
					<div class="finish-avatar">
						<Teacher activity="talking" />
					</div>
					<div class="finish-copy">
						<div class="bubble finish-bubble">
							{#if greetingLoading}
								<span class="skeleton finish-skeleton" aria-hidden="true"></span>
							{:else if greeting}
								<TokenText tokens={greeting.tokens} source="chat" />
								<Translation translation={greeting.translation} mode={translationMode} />
								<button
									class="bubble-audio"
									class:audio-error={Boolean(greetingAudioError)}
									type="button"
									onclick={toggleGreetingAudio}
									title={greetingAudioError ?? undefined}
								>
									{#if greetingAudioLoading}
										<span class="greeting-spinner spinner" aria-hidden="true"></span> Loading…
									{:else if greetingAudioError}
										<Icon name="alert" size={15} /> Audio failed
									{:else if greetingAudioActive && audioPlayer.playing}
										<Icon name="pause" size={15} /> Stop
									{:else}
										<Icon name="volume" size={15} /> Listen
									{/if}
								</button>
							{:else}
								<p>{fallbackGreeting}</p>
								{#if greetingError}
									<p class="hint">{greetingError}</p>
									<button class="btn btn-ghost btn-sm" type="button" onclick={retryGreeting}>
										Try again
									</button>
								{/if}
							{/if}
						</div>
						<p class="muted small">
							Your placement level is HSK {placementLevelLabel}. You can change any of this
							later in Customize.
						</p>
					</div>
				</div>
				<div class="onb-actions">
					<button class="btn btn-primary" type="button" onclick={completeOnboarding} disabled={busy}>
						Start learning
					</button>
				</div>
			{/if}
		</section>
	{/if}
</main>

<style>
	.onboarding {
		width: min(920px, 100%);
		margin: 0 auto;
		padding: calc(18px + var(--safe-top)) var(--gutter) 40px;
		display: grid;
		gap: 16px;
	}

	.onb-head {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 16px;
	}

	.onb-progress {
		flex: 1;
		display: grid;
		gap: 6px;
	}

	.progress-track {
		height: 5px;
		border-radius: 999px;
		background: color-mix(in srgb, var(--ink) 12%, transparent);
		overflow: hidden;
	}

	.progress-fill {
		display: block;
		height: 100%;
		background: var(--cinnabar);
		transition: width 240ms ease;
	}

	.onb-panel {
		display: grid;
		gap: 20px;
		padding: clamp(20px, 4vw, 36px);
	}

	.onb-title {
		display: grid;
		gap: 6px;
	}

	.onb-title .page-sub {
		max-width: 56ch;
	}

	.onb-actions {
		display: flex;
		flex-wrap: wrap;
		gap: 10px;
		padding-top: 4px;
	}

	.theme-grid {
		display: grid;
		grid-template-columns: repeat(3, 1fr);
		gap: 12px;
	}

	.theme-choice {
		display: grid;
		gap: 6px;
		padding: 14px;
		border: 1px solid var(--line);
		border-radius: var(--radius-sm);
		background: var(--card-bright);
		color: var(--ink);
		text-align: left;
	}

	.theme-choice.active {
		border-color: var(--cinnabar);
		box-shadow: 0 0 0 2px var(--cinnabar-wash);
	}

	.swatch {
		display: grid;
		grid-template-columns: 1fr 1fr 1fr;
		gap: 4px;
		height: 52px;
		padding: 8px;
		border-radius: 8px;
		border: 1px solid var(--line);
	}

	.swatch span {
		border-radius: 4px;
	}

	.swatch-light {
		background: #fffaf1;
	}

	.swatch-light span:nth-child(1) {
		background: #b23a26;
	}

	.swatch-light span:nth-child(2),
	.swatch-light span:nth-child(3) {
		background: #e8d9c1;
	}

	.swatch-dark {
		background: #18140f;
	}

	.swatch-dark span:nth-child(1) {
		background: #f08a78;
	}

	.swatch-dark span:nth-child(2),
	.swatch-dark span:nth-child(3) {
		background: #3a2f25;
	}

	.swatch-system {
		background: linear-gradient(110deg, #fffaf1 50%, #18140f 50%);
	}

	.swatch-system span:nth-child(1) {
		background: #b23a26;
	}

	.swatch-system span:nth-child(2),
	.swatch-system span:nth-child(3) {
		background: #d8ccbb;
	}

	.onb-grid {
		display: grid;
		gap: 16px;
	}

	.onb-grid.two {
		grid-template-columns: minmax(0, 1fr) auto;
		align-items: end;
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

	.profile-face {
		display: grid;
		place-items: center;
		width: 36px;
		height: 36px;
		border-radius: 50%;
		background: var(--solid);
		color: var(--on-solid);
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

	.icon-choice.active {
		background: var(--jade-wash);
		border-color: var(--jade);
		color: var(--jade-deep);
	}

	.placement-choice-list {
		display: grid;
		gap: 12px;
	}

	.placement-choice {
		display: flex;
		align-items: flex-start;
		gap: 14px;
		width: 100%;
		padding: 18px;
		border: 1px solid var(--line);
		border-radius: var(--radius-sm);
		background: var(--card-bright);
		color: var(--ink);
		text-align: left;
	}

	.placement-choice:hover {
		border-color: var(--cinnabar);
	}

	.placement-choice > span:last-child {
		display: grid;
		gap: 4px;
	}

	.placement-choice-mark {
		display: grid;
		place-items: center;
		width: 28px;
		height: 28px;
		flex: 0 0 auto;
		border-radius: 50%;
		background: var(--cinnabar-wash);
		color: var(--cinnabar-deep);
		font-weight: 700;
	}

	.placement-status {
		display: flex;
		align-items: center;
		flex-wrap: wrap;
		gap: 10px;
	}

	.placement-feedback {
		font-size: var(--text-sm);
		font-weight: 700;
		color: var(--cinnabar-deep);
	}

	.placement-feedback.correct {
		color: var(--jade-deep);
	}

	.placement-prompt {
		font-size: clamp(1.8rem, 4vw, 2.6rem);
		line-height: 1.2;
	}

	.listen-btn {
		justify-self: start;
	}

	.choice-grid {
		display: grid;
		grid-template-columns: repeat(2, minmax(0, 1fr));
		gap: 10px;
	}

	.answer-choice {
		min-height: 54px;
		padding: 10px 14px;
		border: 1px solid var(--line);
		border-radius: var(--radius-sm);
		background: var(--card-bright);
		color: var(--ink);
		font-size: var(--text-base);
		text-align: left;
	}

	.answer-choice:hover:not(:disabled) {
		border-color: var(--cinnabar);
		background: var(--card);
	}

	.placement-result {
		display: grid;
		gap: 8px;
		padding: 18px;
		border: 1px solid var(--line);
		border-radius: var(--radius-sm);
		background: var(--jade-wash);
	}

	.placement-result h2 {
		font-family: var(--font-display);
		font-size: var(--text-xl);
	}

	.style-questions {
		display: grid;
		gap: 16px;
	}

	.style-question {
		display: grid;
		gap: 8px;
	}

	.option-row {
		display: flex;
		flex-wrap: wrap;
		gap: 8px;
	}

	.option-pill {
		min-height: 44px;
		padding: 0 14px;
		border: 1px solid var(--line);
		border-radius: 999px;
		background: var(--card-bright);
		color: var(--ink-soft);
		font-size: var(--text-sm);
		font-weight: 700;
	}

	.option-pill.active {
		background: var(--solid);
		border-color: var(--solid);
		color: var(--on-solid);
	}

	.style-result {
		display: grid;
		gap: 10px;
		padding: 18px;
		border: 1px solid var(--line);
		border-radius: var(--radius-sm);
		background: color-mix(in srgb, var(--card) 70%, transparent);
	}

	.style-result-line {
		display: flex;
		flex-wrap: wrap;
		align-items: baseline;
		gap: 8px;
		font-size: var(--text-sm);
		color: var(--ink-soft);
	}

	.style-result-controls {
		display: grid;
		gap: 14px;
		padding-top: 12px;
		border-top: 1px solid var(--line);
	}

	.style-result-grid {
		display: grid;
		grid-template-columns: repeat(3, minmax(0, 1fr));
		gap: 14px;
	}

	.segmented {
		display: grid;
		grid-template-columns: 1fr 1fr;
		border: 1px solid var(--line-strong);
		border-radius: var(--radius-sm);
		overflow: hidden;
	}

	.segmented button {
		min-height: 44px;
		padding: 0 10px;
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

	.segmented.translations-segmented {
		grid-template-columns: repeat(4, 1fr);
	}

	input[type='range'] {
		width: 100%;
		min-height: 32px;
		accent-color: var(--cinnabar);
	}

	.laoshi-layout {
		display: grid;
		grid-template-columns: 190px minmax(0, 1fr);
		gap: clamp(18px, 3vw, 30px);
		align-items: start;
	}

	.laoshi-preview {
		width: 190px;
		aspect-ratio: 3 / 4;
	}

	.laoshi-fields {
		display: grid;
		gap: 14px;
		min-width: 0;
	}

	.custom-goal {
		display: flex;
		align-items: center;
		gap: 8px;
	}

	.custom-goal .input {
		width: 84px;
		min-height: 44px;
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

	.finish-layout {
		display: grid;
		grid-template-columns: 190px minmax(0, 1fr);
		gap: clamp(18px, 3vw, 30px);
		align-items: end;
	}

	.finish-avatar {
		width: 190px;
		aspect-ratio: 3 / 4;
	}

	.finish-copy {
		display: grid;
		gap: 10px;
	}

	.bubble {
		position: relative;
		display: grid;
		gap: 4px;
		padding: 15px 18px 16px;
		background: var(--card-bright);
		border: 1px solid var(--line);
		border-radius: var(--radius-lg);
		box-shadow: var(--shadow);
		font-size: 1.02rem;
	}

	.finish-skeleton {
		display: block;
		width: 80%;
		height: 44px;
	}

	.bubble-audio {
		display: inline-flex;
		align-items: center;
		gap: 6px;
		justify-self: start;
		min-height: 40px;
		margin-top: 6px;
		padding: 0 10px;
		border: 1px solid var(--line);
		border-radius: 999px;
		background: transparent;
		color: var(--jade-deep);
		font-size: var(--text-xs);
		font-weight: 700;
	}

	.bubble-audio:hover {
		background: var(--jade-wash);
	}

	.bubble-audio.audio-error {
		border-color: var(--cinnabar);
		color: var(--cinnabar-deep);
	}

	.greeting-spinner {
		width: 14px;
		height: 14px;
		border-width: 2px;
	}

	@media (max-width: 700px) {
		.theme-grid,
		.choice-grid,
		.style-result-grid {
			grid-template-columns: 1fr;
		}

		.onb-grid.two {
			grid-template-columns: 1fr;
		}

		.laoshi-layout,
		.finish-layout {
			grid-template-columns: 108px minmax(0, 1fr);
			align-items: end;
		}

		.laoshi-preview,
		.finish-avatar {
			width: 108px;
		}

		.segmented.translations-segmented {
			grid-template-columns: 1fr 1fr;
		}
	}
</style>
