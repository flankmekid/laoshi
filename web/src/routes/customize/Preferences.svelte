<script lang="ts">
	import { patchJson } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import type { Skill, UserSettings } from '$lib/types';

	type Choice = { [K in keyof UserSettings]: UserSettings[K] extends string ? K : never }[keyof UserSettings];
	type Switch = 'memory_enabled' | 'teacher_messages' | 'web_lookup';

	const CHOICES: {
		key: Extract<Choice, 'script' | 'pinyin' | 'ui_immersion' | 'familiarity'>;
		title: string;
		hint?: string;
		options: [value: string, name: string][];
	}[] = [
		{
			key: 'script',
			title: 'Characters',
			options: [
				['simplified', 'Simplified'],
				['traditional', 'Traditional']
			]
		},
		{
			key: 'pinyin',
			title: 'Pinyin above words',
			options: [
				['all', 'Every word'],
				['new', 'New words only'],
				['tap', 'Only when I tap']
			]
		},
		{
			key: 'ui_immersion',
			title: 'Menus',
			hint: 'Screen readers always get English names.',
			options: [
				['off', 'English'],
				['partial', 'Chinese with English'],
				['full', 'Chinese']
			]
		},
		{
			key: 'familiarity',
			title: 'How your teacher talks to you',
			options: [
				['reserved', 'Politely'],
				['friendly', 'Like a friend'],
				['playful', 'With teasing']
			]
		}
	];
	const SWITCHES: { key: Switch; title: string; hint: string }[] = [
		{
			key: 'memory_enabled',
			title: 'Remember things about me',
			hint: 'Off means nothing new is kept and nothing old is used.'
		},
		{
			key: 'teacher_messages',
			title: 'Let my teacher write first sometimes',
			hint: 'A chat waits for you on Home. You can put it away.'
		},
		{
			key: 'web_lookup',
			title: 'Let my teacher look things up',
			hint: 'Only for questions that need current facts. Sources are shown.'
		}
	];
	const SKILLS: [Exclude<Skill, 'recognition'>, string][] = [
		['meaning', 'Meaning'],
		['listening', 'Listening'],
		['pronunciation', 'Pronunciation'],
		['production', 'Writing sentences'],
		['context', 'Words in context'],
		['handwriting', 'Handwriting']
	];

	let settings = $derived(appState.me?.settings);
	let saving = $state(false);
	let error = $state<string | null>(null);

	async function save(change: Partial<UserSettings>) {
		saving = true;
		error = null;
		try {
			await patchJson('/api/me', { settings: change });
			await appState.load();
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'That could not be saved.';
		} finally {
			saving = false;
		}
	}

	function toggleSkill(skill: Skill) {
		const focus = settings!.skill_focus;
		void save({
			skill_focus: focus.includes(skill)
				? focus.filter((other) => other !== skill)
				: [...focus, skill]
		});
	}
</script>

{#if settings}
	<section class="card">
		<h2 class="section-title">How you learn</h2>
		{#each CHOICES as choice (choice.key)}
			<div class="field">
				<label for={`choice-${choice.key}`}>{choice.title}</label>
				<select
					id={`choice-${choice.key}`}
					class="select"
					disabled={saving}
					value={settings[choice.key]}
					onchange={(event) => save({ [choice.key]: event.currentTarget.value })}
				>
					{#each choice.options as [value, name] (value)}<option {value}>{name}</option>{/each}
				</select>
				{#if choice.hint}<span class="hint">{choice.hint}</span>{/if}
			</div>
		{/each}

		<fieldset>
			<legend class="label">Practise more of</legend>
			<div class="skills">
				{#each SKILLS as [skill, name] (skill)}
					<label>
						<input
							type="checkbox"
							checked={settings.skill_focus.includes(skill)}
							disabled={saving}
							onchange={() => toggleSkill(skill)}
						/>
						{name}
					</label>
				{/each}
			</div>
			<span class="hint">Leave all empty to practise whatever is weakest.</span>
		</fieldset>

		<div class="field">
			<label for="chat-words">New words from chats per day</label>
			<input
				id="chat-words"
				class="input"
				type="number"
				min="0"
				max="20"
				disabled={saving}
				value={settings.chat_words_per_day}
				onchange={(event) =>
					save({
						chat_words_per_day: Math.max(0, Math.min(20, event.currentTarget.valueAsNumber || 0))
					})}
			/>
			<span class="hint">Counted apart from the new words of your HSK level.</span>
		</div>

		{#each SWITCHES as item (item.key)}
			<label class="switch">
				<span>
					<span class="label">{item.title}</span>
					<span class="hint">{item.hint}</span>
				</span>
				<input
					type="checkbox"
					checked={settings[item.key]}
					disabled={saving}
					onchange={(event) => save({ [item.key]: event.currentTarget.checked })}
				/>
			</label>
		{/each}
		<a href="/memories">See what is remembered</a>
		{#if error}<p class="error-box" role="alert">{error}</p>{/if}
	</section>
{/if}

<style>
	section {
		display: grid;
		gap: 18px;
		padding: clamp(18px, 3vw, 28px);
	}

	fieldset {
		margin: 0;
		padding: 0;
		border: 0;
	}

	.skills {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
	}

	.skills label {
		display: flex;
		align-items: center;
		gap: 10px;
		min-height: 44px;
	}

	input[type='checkbox'] {
		flex: none;
		width: 22px;
		height: 22px;
		accent-color: var(--jade);
	}

	.switch {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 16px;
		min-height: 44px;
	}

	.switch > span {
		display: grid;
	}

	.hint {
		font-size: var(--text-xs);
		color: var(--muted);
	}
</style>
