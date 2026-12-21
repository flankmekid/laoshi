<script lang="ts">
	import { initial, type Profile, type Exchange } from '$lib/world.svelte';
	let { world, close }: {world:Exchange; close?:()=>void} = $props();
	let form = $state<Profile>({...initial});
	let saved = $state(false);
	let loaded = false;
	$effect(() => {
		if (world.data && !loaded) {
			form = {...initial,...world.data.profile};
			loaded = true;
		}
	});
	const fields = [
		['preferred','Preferred name'],['chinese','Chinese name'],['pronouns','Pronouns'],
		['country','Home country'],['motivation','Why are you learning Chinese?'],
		['background','What brought you to the exchange?']
	] as const;
	async function save() {
		if (await world.act('profile','',{profile:form})) {
			saved = true;
			close?.();
		}
	}
</script>
<section oninput={() => saved=false}>
	<h2 class="section-title">Your exchange</h2>
	<p class="muted small">Optional. Leave any field blank and come back through Stories. Your answers belong to this save.</p>
	<div class="fields">
		{#each fields as [id,title]}
			<label>{title}<input class="input" maxlength="60" bind:value={form[id]} /></label>
		{/each}
		<label>Yue’s explanations
			<select class="select" bind:value={form.detail}>
				<option value="brief">Short</option><option value="normal">Balanced</option><option value="detailed">Detailed</option>
			</select>
		</label>
		<label>Musician and campus volunteer
			<select class="select" bind:value={form.pair} disabled={!!world.data?.volunteer}>
				<option value="random">Surprise me</option><option value="ff">Two women</option>
				<option value="fm">Female musician, male volunteer</option><option value="mf">Male musician, female volunteer</option>
				<option value="mm">Two men</option>
			</select>
		</label>
	</div>
	<p class="small muted">The cast stays the same after arrival. Yue is always your teacher and friend.</p>
	<label><input type="checkbox" bind:checked={form.friendship} /> Keep every storyline platonic</label>
	<div class="row">
		<button class="btn btn-primary" type="button" disabled={!world.data || world.busy} onclick={save}>{saved ? 'Saved' : 'Save preferences'}</button>
		<button class="btn btn-quiet" type="button" onclick={() => {form={...initial,pair:world.data?.volunteer ? form.pair : 'random'};saved=false}}>Clear fields</button>
		{#if close}<button class="btn btn-quiet" type="button" onclick={close}>Cancel</button>{/if}
	</div>
</section>
<style>
	section {display:grid;gap:12px}
	.fields {display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(min(100%,210px),1fr))}
	label {font-size:var(--text-sm);font-weight:600;min-width:0}
	.input,.select {margin-top:5px}
	.row {display:flex;flex-wrap:wrap;gap:6px}
</style>
