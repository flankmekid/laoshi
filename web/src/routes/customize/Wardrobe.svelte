<script lang="ts">
	import { onMount } from 'svelte';
	import { patchJson } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import { sync } from '$lib/offline/sync.svelte';
	import { DESK, FRAMES, itemId, lookPicture, OUTFITS, WALL, type Look } from '$lib/cosmetics';
	import { available, type Shop } from '$lib/ink/cosmetics';
	import type { Room as RoomName } from '$lib/yue/assets';
	import Room from '$lib/components/Room.svelte';
	import Teacher from '$lib/components/Teacher.svelte';

	const KINDS = [
		{ kind: 'outfit', title: 'Outfit', names: OUTFITS },
		{ kind: 'desk', title: 'On the desk', names: DESK },
		{ kind: 'wall', title: 'On the wall', names: WALL },
		{ kind: 'frame', title: 'Profile frame', names: FRAMES }
	] as const;
	const ROOMS: [RoomName, string][] = [
		['auto', 'Follow local time'],
		['overcast', 'Overcast day'],
		['morning', 'Morning'],
		['sunset', 'Sunset'],
		['rainNight', 'Rainy night'],
		['winter', 'Winter']
	];

	let open = $state<string[]>([]);
	let saving = $state(false);
	let error = $state<string | null>(null);

	let settings = $derived(appState.me?.settings);
	let layered = $derived(appState.me?.character.avatar_parts.renderer === 'rig');

	async function change(action: () => Promise<unknown>) {
		saving = true;
		error = null;
		try {
			await action();
			await appState.load();
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'That could not be saved.';
		} finally {
			saving = false;
		}
	}

	const look = (choice: Partial<Look & { room: RoomName }>) =>
		change(() => patchJson('/api/me', { settings: choice }));

	function picture(renderer: 'rig' | 'yue') {
		const { id, avatar_parts } = appState.me!.character;
		void change(() =>
			patchJson(`/api/characters/${id}`, { avatar_parts: { ...avatar_parts, renderer } })
		);
	}

	onMount(async () => {
		try {
			open = available((await sync.read<Shop>('/api/shop')).data);
		} catch {
			// Without the shop the look stays as it is.
		}
	});
</script>

{#if settings}
	<section class="card">
		<div class="preview">
			<Room />
			<div class="figure"><Teacher /></div>
		</div>
		<div class="choices">
			<h2 class="section-title">Look and room</h2>
			{#each KINDS as { kind, title, names } (kind)}
				{@const choices = Object.entries(names).filter(([choice], i) => i === 0 || open.includes(itemId(kind, choice)))}
				{#if kind === 'outfit' || choices.length > 1}
					<fieldset disabled={saving || (kind === 'outfit' && layered)}>
						<legend class="label">{title}</legend>
						{#each choices as [choice, name] (choice)}
							{@const picture = lookPicture(itemId(kind, choice))}
							<label>
								<input
									type="radio"
									name={kind}
									checked={settings[kind] === choice}
									onchange={() => look({ [kind]: choice })}
								/>
								{#if picture}<img class={kind} src={picture} alt="" loading="lazy" />{/if}
								{name}
							</label>
						{/each}
					</fieldset>
				{/if}
			{/each}
			<a class="small" href="/?shop=Outfits">Try on more in the shop</a>
			<fieldset disabled={saving}>
				<legend class="label">Room</legend>
				{#each ROOMS as [room, name] (room)}
					<label>
						<input
							type="radio"
							name="room"
							checked={settings.room === room}
							onchange={() => look({ room })}
						/>
						{name}
					</label>
				{/each}
			</fieldset>
			<fieldset disabled={saving}>
				<legend class="label">Picture</legend>
				<label>
					<input type="radio" name="picture" checked={!layered} onchange={() => picture('yue')} />
					林月
				</label>
				<label>
					<input type="radio" name="picture" checked={layered} onchange={() => picture('rig')} />
					The earlier drawn teacher
				</label>
			</fieldset>
			{#if error}<p class="error-box" role="alert">{error}</p>{/if}
		</div>
	</section>
{/if}

<style>
	section {
		display: grid;
		grid-template-columns: minmax(0, 340px) minmax(0, 1fr);
		overflow: hidden;
	}

	.preview {
		position: relative;
		display: grid;
		min-height: 440px;
	}

	.figure {
		position: relative;
		align-self: end;
		height: 400px;
	}

	.choices {
		display: grid;
		align-content: start;
		gap: 18px;
		padding: clamp(18px, 3vw, 28px);
	}

	fieldset {
		margin: 0;
		padding: 0;
		border: 0;
	}

	label {
		display: flex;
		align-items: center;
		gap: 10px;
		min-height: 44px;
	}

	input {
		width: 20px;
		height: 20px;
		accent-color: var(--cinnabar);
	}

	label:has(img) {
		min-height: 56px;
	}

	img {
		width: 48px;
		height: 48px;
		border-radius: 10px;
		object-fit: contain;
	}

	img.outfit {
		object-fit: cover;
		object-position: center top;
	}

	@media (max-width: 720px) {
		section {
			grid-template-columns: 1fr;
		}

		.preview {
			min-height: 380px;
		}

		.figure {
			height: 350px;
		}
	}
</style>
