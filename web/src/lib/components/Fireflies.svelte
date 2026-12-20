<div aria-hidden="true">
	{#each Array(20) as _, i}
		<i style:left={8 + (i * 41) % 80 + '%'} style:top={12 + (i * 23) % 75 + '%'}
			style:animation-delay={-i * 1.17 + 's'} style:animation-duration={4 + (i % 5) + 's'}></i>
	{/each}
</div>

<style>
	div {
		position: absolute;
		inset: 0;
		overflow: hidden;
		background: linear-gradient(160deg, #19312755, transparent);
	}
	i {
		position: absolute;
		width: clamp(2px, 0.4cqw, 5px);
		aspect-ratio: 1;
		border-radius: 50%;
		background: #fffbc0;
		box-shadow: 0 0 4px 2px #ffd457b0, 0 0 11px 5px #ffd45761;
	}
	@media (prefers-reduced-motion: no-preference) {
		i { animation: hover ease-in-out infinite alternate; }
	}
	@keyframes hover {
		from { opacity: 0.15; transform: translate(-6px, 8px); }
		48% { opacity: 1; transform: translate(4px, -6px); }
		to { opacity: 0.35; transform: translate(12px, 2px); }
	}
</style>
