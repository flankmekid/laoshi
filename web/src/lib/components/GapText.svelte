<script lang="ts">
	let { text, solution }: { text: string; solution?: string } = $props();
</script>

{#each text.split(/[＿_]+/u) as part, index}
	{#if index > 0}<span class="blank">{#if solution}{solution}{:else}<span class="sr-only">blank</span>{/if}</span>{/if}{part}
{/each}

<style>
	.blank {
		display: inline-block;
		vertical-align: bottom;
		min-width: 1.8em;
		margin-inline: 0.15em;
		border-bottom: 2px solid currentColor;
		text-align: center;
		color: var(--jade);
	}
</style>
