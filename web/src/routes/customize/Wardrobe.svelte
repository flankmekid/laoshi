<script lang="ts">
	import { onMount } from 'svelte';
	import { patchJson } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import { sync } from '$lib/offline/sync.svelte';
	import type { Outfit, Room as RoomName } from '$lib/yue/assets';
	import Room from '$lib/components/Room.svelte';
	import Teacher from '$lib/components/Teacher.svelte';

	const OUTFITS: [Outfit, string][] = [
		['calligraphy', 'Calligraphy studio'],
		['moonlight', 'Moonlight']
	];
	const ROOMS: [RoomName, string][] = [
		['auto', 'Follow local time'],
		['overcast', 'Overcast day'],
		['morning', 'Morning'],
		['sunset', 'Sunset'],
		['rainNight', 'Rainy night'],
		['winter', 'Winter']
	];

	let moonlight = $state<{ open: boolean; price: number } | null>(null);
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

	const look = (choice: { outfit?: Outfit; room?: RoomName }) =>
		change(() => patchJson('/api/me', { settings: choice }));

	function picture(renderer: 'rig' | 'yue') {
		const { id, avatar_parts } = appState.me!.character;
		void change(() =>
			patchJson(`/api/characters/${id}`, { avatar_parts: { ...avatar_parts, renderer } })
		);
	}

	onMount(async () => {
		try {
			const { data } = await sync.read<{
				preview: boolean;
				items: { id: string; owned: boolean; price: number }[];
			}>('/api/shop');
			const item = data.items.find((other) => other.id === 'moonlight');
			if (item) moonlight = { open: item.owned || data.preview, price: item.price };
		} catch {
			// Without the shop the outfit stays as it is.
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
			<fieldset disabled={saving || layered}>
				<legend class="label">Outfit</legend>
				{#each OUTFITS as [outfit, name] (outfit)}
					{@const locked = outfit === 'moonlight' && !moonlight?.open}
					<label>
						<input
							type="radio"
							name="outfit"
							checked={settings.outfit === outfit}
							disabled={locked}
							onchange={() => look({ outfit })}
						/>
						{name}
						{#if locked && moonlight}
							<a class="small" href="/progress">{moonlight.price} coins</a>
						{/if}
					</label>
				{/each}
			</fieldset>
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
