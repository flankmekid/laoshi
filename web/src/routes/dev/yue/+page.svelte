<script lang="ts">
	import { composite, CANVAS, type Eyes, type Mouth } from '$lib/yue/face';
	import { OUTFITS as NAMES, type Outfit } from '$lib/cosmetics';
	import { loadManifest, loadOutfit, loadPose, roomUrl, type Room } from '$lib/yue/assets';

	const OUTFITS = Object.keys(NAMES) as Outfit[];
	const EYES: Eyes[] = ['open', 'half', 'closed'];
	const MOUTHS: Mouth[] = ['rest', 'parted', 'open'];
	const ROOMS: Room[] = ['overcast', 'morning', 'sunset', 'rainNight', 'winter'];

	/** Full poses, or each face state cut out at the artwork's own size. */
	async function sheet(outfit: Outfit) {
		const assets = await loadOutfit(outfit);
		return Promise.all(
			Object.keys(assets.manifest.poses).map(async (pose) => {
				const base = await loadPose(assets, pose);
				const face = assets.atlas.poses[pose] ?? null;
				const states = face
					? EYES.flatMap((eyes) => MOUTHS.map((mouth) => ({ eyes, mouth })))
					: [{ eyes: 'open' as Eyes, mouth: 'rest' as Mouth }];
				const pictures = states.map(({ eyes, mouth }) => {
					const canvas = document.createElement('canvas');
					canvas.width = CANVAS.width;
					canvas.height = CANVAS.height;
					composite(canvas.getContext('2d')!, base, assets.atlasImage, face, eyes, mouth);
					return { name: `${eyes} ${mouth}`, url: canvas.toDataURL('image/webp', 0.95) };
				});
				const box = face && {
					x: face.eyes.at[0],
					y: face.eyes.at[1],
					right: Math.max(
						face.eyes.at[0] + face.eyes.half[2],
						face.mouth.at[0] + face.mouth.rest[2]
					),
					bottom: face.mouth.at[1] + face.mouth.rest[3]
				};
				base.close();
				return { pose, pictures, box };
			})
		);
	}

	const PAD = 60;
</script>

<svelte:head><title>Yue artwork check</title></svelte:head>

<main>
	{#each OUTFITS as outfit (outfit)}
		{#await sheet(outfit)}
			<p>Loading {outfit}</p>
		{:then poses}
			{@const count = poses.reduce((sum, item) => sum + (item.box ? item.pictures.length : 0), 0)}
			<h1>{outfit}: {poses.length} poses, {count} faces</h1>
			<div class="poses">
				{#each poses as item (item.pose)}
					<figure><img src={item.pictures[0].url} alt="" /><figcaption>{item.pose}</figcaption></figure>
				{/each}
			</div>
			{#each poses.filter((item) => item.box) as item (item.pose)}
				{@const box = item.box!}
				<div class="faces">
					{#each item.pictures as picture (picture.name)}
						<svg
							viewBox={`${box.x - PAD} ${box.y - PAD} ${box.right - box.x + PAD * 2} ${box.bottom - box.y + PAD * 2}`}
							role="img"
							aria-label={`${item.pose} ${picture.name}`}
						>
							<image href={picture.url} width={CANVAS.width} height={CANVAS.height} />
						</svg>
					{/each}
				</div>
			{/each}
		{:catch error}
			<p class="error-box">{error}</p>
		{/await}
	{/each}
	{#await loadManifest() then manifest}
		<h1>rooms</h1>
		<div class="rooms">
			{#each ROOMS as room (room)}
				<img src={roomUrl(manifest, room, true)} alt={room} />
				<img src={roomUrl(manifest, room, false)} alt={room} />
			{/each}
		</div>
	{/await}
</main>

<style>
	main {
		padding: 16px;
	}

	.poses {
		display: grid;
		grid-template-columns: repeat(6, 1fr);
	}

	.poses img {
		width: 100%;
	}

	figure {
		margin: 0;
		text-align: center;
	}

	.faces {
		display: grid;
		grid-template-columns: repeat(9, 1fr);
		gap: 4px;
	}

	.rooms {
		display: flex;
		flex-wrap: wrap;
		gap: 8px;
	}

	.rooms img {
		height: 240px;
	}
</style>
