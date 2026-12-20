<script lang="ts">
	import { appState } from '$lib/app.svelte';
	import Friendship from '$lib/components/Friendship.svelte';
	import Icon from '$lib/components/Icon.svelte';
</script>

<svelte:head><title>Friendship · laoshi</title></svelte:head>

<main class="page">
	<a class="back-link" href="/chat"><Icon name="arrow-left" size={18} /> Chat</a>
	<h1 class="page-title">You and {appState.me?.character.name ?? 'Yue'}</h1>
	<Friendship />
</main>

<style>
	main { max-width: 660px; }
	h1 { margin: 18px 0 24px; }
</style>
