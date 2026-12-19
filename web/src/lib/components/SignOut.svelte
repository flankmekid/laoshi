<script lang="ts">
	import type { Snippet } from 'svelte';
	import { goto } from '$app/navigation';
	import { appState } from '$lib/app.svelte';
	import { auth } from '$lib/auth.svelte';
	import { sync } from '$lib/offline/sync.svelte';
	import ConfirmDialog from './ConfirmDialog.svelte';

	let {
		class: className = '',
		role,
		children
	}: { class?: string; role?: 'menuitem'; children: Snippet } = $props();

	let unsent = $state(0);

	async function leave() {
		unsent = 0;
		await auth.signOut();
		appState.clear();
		await goto('/login', { replaceState: true });
	}

	/** Signing out erases this device's copy, so unsent work gets one more chance first. */
	async function ask() {
		await sync.flush();
		unsent = sync.pending;
		if (!unsent) await leave();
	}
</script>

<button type="button" {role} class={className} onclick={ask}>{@render children()}</button>

{#if unsent}
	<ConfirmDialog
		title="Sign out and lose unsent work?"
		message={`${unsent} ${unsent === 1 ? 'change is' : 'changes are'} only on this device, because there is no connection. Signing out deletes ${unsent === 1 ? 'it' : 'them'}.`}
		confirmLabel="Sign out anyway"
		cancelLabel="Stay signed in"
		danger
		onconfirm={leave}
		oncancel={() => (unsent = 0)}
	/>
{/if}
