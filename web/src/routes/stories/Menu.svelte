<script lang="ts">
	import { audioPlayer } from '$lib/audio.svelte';
	import { CREDIT, music } from '$lib/music.svelte';
	import { prefs, speeds } from './preferences.svelte';
	let { auto=$bindable(), skip, saver, log, hide, leave }: {
		auto:boolean; skip?:()=>void; saver:boolean; log:()=>void; hide:()=>void; leave:()=>void;
	} = $props();
</script>

{#snippet option(label:string, note:string, on:boolean, change:(on:boolean)=>void, disabled=false)}
	<label class:off={disabled}><span>{label}<small>{note}</small></span>
		<input type="checkbox" role="switch" checked={on} {disabled} onchange={(event) => change(event.currentTarget.checked)}/></label>
{/snippet}

<section class="menu" aria-label="Story menu">
	<div class="actions">
		<button onclick={log}>Backlog</button>
		<button aria-pressed={auto} onclick={() => auto=!auto}>Auto</button>
		{#if skip}<button onclick={skip}>Skip</button>{/if}
		<button onclick={hide}>Hide text</button>
	</div>
	{@render option('Pinyin','Above the characters',prefs.pinyin,on => {prefs.pinyin=on; prefs.save();})}
	{@render option('English','Always under Chinese. Otherwise tap a line',prefs.english,on => {prefs.english=on; prefs.save();})}
	{@render option('Voices','Speaks Chinese lines and hides listening questions',prefs.voice,on => {prefs.voice=on; prefs.save();})}
	{@render option('Music',saver ? 'Off while data saver is on' : '',music.enabled && !saver,on => music.setEnabled(on),saver)}
	{@render option('Sound effects','',audioPlayer.effects,on => audioPlayer.setEffects(on))}
	<fieldset><legend>Text speed</legend>
		{#each speeds as speed}
			<label class="speed"><input type="radio" name="speed" checked={prefs.speed===speed} onchange={() => {prefs.speed=speed; prefs.save();}}/>{speed}</label>
		{/each}
	</fieldset>
	<button class="leave" onclick={leave}>Back to stories</button>
	<p class="credit">Music: <a href={CREDIT.site} target="_blank" rel="noreferrer">{CREDIT.artist}</a>, <a href={CREDIT.licence} target="_blank" rel="license noreferrer">CC BY 4.0</a></p>
</section>

<style>
	.menu {position:absolute;z-index:7;top:calc(var(--safe-top) + 62px);right:14px;width:min(340px,calc(100vw - 28px));max-height:calc(100dvh - 80px - var(--safe-top) - var(--safe-bottom));overflow-y:auto;
		display:grid;gap:2px;background:#171b20f5;border:1px solid #ffffff26;border-radius:18px;padding:14px;cursor:auto;box-shadow:0 18px 50px #0009;font-size:.95rem}
	.actions {display:flex;flex-wrap:wrap;gap:8px;margin-bottom:6px}
	button {flex:1;font:600 .88rem var(--font-body);color:inherit;background:#ffffff14;border:0;border-radius:12px;padding:10px 12px;min-height:42px;white-space:nowrap}
	button:hover {background:#ffffff24}
	button[aria-pressed=true] {background:#fff0cf;color:#2d251c}
	label {display:flex;align-items:center;justify-content:space-between;gap:14px;min-height:46px}
	.off {opacity:.55}
	small {display:block;color:#fffaf199;font-size:.78rem;line-height:1.35}
	input {accent-color:#e8b45c;width:20px;height:20px;flex:none;margin:0}
	fieldset {border:0;padding:6px 0 10px;margin:0;display:flex;flex-wrap:wrap;gap:4px 14px}
	legend {padding:0}
	.speed {min-height:36px;gap:6px;font-size:.88rem}
	.leave {margin-top:2px}
	.credit {margin:8px 0 0;font-size:.76rem;color:#fffaf199;text-align:center}
	a {color:inherit}
</style>
