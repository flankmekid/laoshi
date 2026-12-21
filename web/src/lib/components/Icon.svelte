<script lang="ts">
	let { name = 'home', size = 24, stroke = 1.8 }: { name?: string; size?: number; stroke?: number } =
		$props();

	const paths: Record<string, string[]> = {
		home: [
			'M3.5 10.8 12 3.5l8.5 7.3',
			'M5.5 9.5V20.5h13V9.5',
			'M9.5 20.5v-5.5h5v5.5'
		],
		revise: ['M20 12a8 8 0 1 1-2.34-5.66', 'M20 4.2v5h-5'],
		book: [
			'M4.5 5.5A2.5 2.5 0 0 1 7 3h12.5v16H7a2.5 2.5 0 0 0-2.5 2.5z',
			'M4.5 5.5v16',
			'M8.5 7.5h7',
			'M8.5 11h5'
		],
		chat: [
			'M20.5 11.5a8.2 8.2 0 0 1-11.7 7.4L4 20l1.1-4.3A8.2 8.2 0 1 1 20.5 11.5z',
			'M8.5 11h.01',
			'M12 11h.01',
			'M15.5 11h.01'
		],
		sliders: ['M4 7h6', 'M14 7h6', 'M4 17h10', 'M18 17h2', 'M10 4.5v5', 'M14 14.5v5'],
		stories: ['M3 5l6-2 6 2 6-2v16l-6 2-6-2-6 2z','M9 3v16M15 5v16'],
		note: ['M6 3h12v18H6z', 'M3.5 7.5H8', 'M3.5 12H8', 'M3.5 16.5H8', 'M11 8h4', 'M11 12h4'],
		pencil: ['M4 20l1-4L15.5 5.5l3 3L8 19z', 'm13 8 3 3'],
		brush: ['M20.5 3.5 11 13', 'M13.8 15.6 8.4 10.2', 'M8.4 10.2c-3 .4-3.4 2.6-3.6 5.2-.1 1.8-.7 3.4-2.3 4.6 4.4 1 9.6.2 11.3-4.400z'],
		undo: ['M9 7 4 12l5 5', 'M4 12h11a4.5 4.5 0 0 1 0 9h-3'],
		trash: ['M4 7h16', 'M9 7V4h6v3', 'M6.5 7l1 13h9l1-13'],
		download: ['M12 4v12', 'M7 11l5 5 5-5', 'M4 20h16'],
		image: ['M4 5h16v14H4z', 'M4 16l5-5 4 4 2-2 5 5', 'M15.5 9h.01'],
		coin: ['M12 3.500a8.5 8.5 0 1 0 0 17 8.5 8.5 0 0 0 0-17z', 'M9.5 9.500h5v5h-5z'],
		lightbulb: ['M9 18h6', 'M10 21h4', 'M12 3a6 6 0 0 0-3.5 10.900c.6.5 1 1.2 1 2.100h5c0-.9.4-1.6 1-2.100A6 6 0 0 0 12 3z'],
		play: ['M8 5.2v13.6L19 12z'],
		pause: ['M8 5h3v14H8z', 'M13 5h3v14h-3z'],
		volume: [
			'M4 9.5v5h3l4.5 3.5V6L7 9.5z',
			'M15 9.3a4 4 0 0 1 0 5.4',
			'M17.8 6.6a8 8 0 0 1 0 10.8'
		],
		send: ['M4 12 20 4l-6.8 16-2.4-6.8z', 'M10.8 13.2 20 4'],
		mic: [
			'M12 4a3 3 0 0 0-3 3v5a3 3 0 0 0 6 0V7a3 3 0 0 0-3-3z',
			'M5.5 11.5a6.5 6.5 0 0 0 13 0',
			'M12 18v3',
			'M8.5 21h7'
		],
		'arrow-left': ['M20 12H4', 'M10 6l-6 6 6 6'],
		x: ['M6 6l12 12', 'M18 6 6 18'],
		plus: ['M12 5v14', 'M5 12h14'],
		check: ['M5 12.5 9.5 17 19 7'],
		'chevron-right': ['M9 5l7 7-7 7'],
		upload: [
			'M12 16V4',
			'M7 9l5-5 5 5',
			'M4 16v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3'
		],
		file: ['M6 3h8l4 4v14H6z', 'M14 3v5h4', 'M9 13h6', 'M9 17h4'],
		clock: ['M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z', 'M12 7v5l3 2'],
		user: ['M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8z', 'M4.5 21a7.5 7.5 0 0 1 15 0'],
		star: ['M12 3.5l2 5.3 5.5 1.7-5.5 1.7-2 5.3-2-5.3L4.5 10.5 10 8.8z'],
		headphones: [
			'M4 14v-1.5a8 8 0 0 1 16 0V14',
			'M4 14h3v5.5H6a2 2 0 0 1-2-2z',
			'M20 14h-3v5.5h1a2 2 0 0 0 2-2z'
		],
		spark: ['M12 3l1.6 5.4L19 10l-5.4 1.6L12 17l-1.6-5.4L5 10l5.4-1.6z'],
		eye: [
			'M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z',
			'M12 14.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z'
		],
		'check-circle': ['M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z', 'M8 12.2l2.7 2.8L16 9.5'],
		alert: ['M12 4 2.8 20h18.4z', 'M12 10v4', 'M12 17h.01'],
		search: ['M10.5 4a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13z', 'M15.5 15.5 21 21'],
		lock: ['M7 11V8a5 5 0 0 1 10 0v3', 'M5 11h14v9H5z', 'M12 15v2']
	};
	const filled = new Set(['play', 'pause']);

	let iconPaths = $derived(paths[name] ?? paths.home);
	let isFilled = $derived(filled.has(name));
</script>

<svg
	width={size}
	height={size}
	viewBox="0 0 24 24"
	fill={isFilled ? 'currentColor' : 'none'}
	stroke={isFilled ? 'none' : 'currentColor'}
	stroke-width={stroke}
	stroke-linecap="round"
	stroke-linejoin="round"
	aria-hidden="true"
	focusable="false"
>
	{#each iconPaths as d}
		<path {d} />
	{/each}
</svg>
