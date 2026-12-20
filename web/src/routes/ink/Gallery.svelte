<script lang="ts">
	import { api } from '$lib/api';
	import { DEFAULT_INK, exportPng, type InkSettings } from '$lib/ink/brush';
	import type { InkStroke } from '$lib/ink/strokes';
	import { sync } from '$lib/offline/sync.svelte';
	import { shortDate } from '$lib/format';
	import ConfirmDialog from '$lib/components/ConfirmDialog.svelte';
	import Icon from '$lib/components/Icon.svelte';
	import InkPad from '$lib/components/InkPad.svelte';

	interface Piece {
		id: string;
		mode: 'trace' | 'recall' | 'free';
		text: string;
		strokes: InkStroke[];
		settings: Partial<InkSettings>;
		created_at: string;
	}

	let { text, seal, version }: { text: string; seal: InkSettings['seal']; version: number } = $props();

	const MODES = { trace: 'Traced', recall: 'From memory', free: 'Free' };

	let pieces = $state.raw<Piece[]>([]);
	let error = $state<string | null>(null);
	let removing = $state<Piece | null>(null);
	let busy = $state(false);

	/** The first and the latest from memory, side by side. */
	let compared = $derived.by(() => {
		const recalled = text ? pieces.filter((piece) => piece.mode === 'recall') : [];
		return recalled.length > 1 ? [recalled.at(-1)!, recalled[0]] : [];
	});

	$effect(() => {
		version;
		const path = text ? `/api/ink?text=${encodeURIComponent(text)}` : '/api/ink';
		let stale = false;
		sync.read<{ pieces: Piece[] }>(path).then(
			({ data }) => {
				if (!stale) pieces = data.pieces;
				error = null;
			},
			(cause) => {
				if (!stale) error = cause instanceof Error ? cause.message : 'The gallery did not load.';
			}
		);
		return () => {
			stale = true;
		};
	});

	const look = (piece: Piece): InkSettings => ({ ...DEFAULT_INK, ...piece.settings });

	async function save(piece: Piece) {
		const blob = await exportPng(piece.strokes, look(piece), seal);
		if (!blob) return;
		const link = document.createElement('a');
		link.href = URL.createObjectURL(blob);
		link.download = `${piece.text || 'ink'}-${piece.created_at.slice(0, 10)}.png`;
		link.click();
		setTimeout(() => URL.revokeObjectURL(link.href), 10_000);
	}

	async function remove() {
		busy = true;
		try {
			await api(`/api/ink/${removing!.id}`, { method: 'DELETE' });
			pieces = pieces.filter((piece) => piece.id !== removing!.id);
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'That could not be deleted.';
		} finally {
			removing = null;
			busy = false;
		}
	}
</script>

{#if error}<p class="error-box" role="alert">{error}</p>{/if}
{#if compared.length}
	<section>
		<h2 class="section-title">Then and now</h2>
		<div class="pair">
			{#each compared as piece (piece.id)}
				<figure>
					<InkPad strokes={piece.strokes} settings={look(piece)} disabled label={piece.text} />
					<figcaption>{shortDate(piece.created_at)}</figcaption>
				</figure>
			{/each}
		</div>
	</section>
{/if}
{#if pieces.length}
	<section>
		<h2 class="section-title">{text ? `Your ${text}` : 'Your pieces'}</h2>
		<ul>
			{#each pieces as piece (piece.id)}
				<li>
					<InkPad
						strokes={piece.strokes}
						settings={look(piece)}
						disabled
						label={piece.text || 'Free writing'}
					/>
					<div class="line">
						<span class="small">{MODES[piece.mode]}<br />{shortDate(piece.created_at)}</span>
						<span class="tools">
							<button type="button" aria-label="Save as picture" onclick={() => save(piece)}>
								<Icon name="download" size={18} />
							</button>
							<button type="button" aria-label="Delete" onclick={() => (removing = piece)}>
								<Icon name="trash" size={18} />
							</button>
						</span>
					</div>
				</li>
			{/each}
		</ul>
	</section>
{/if}

{#if removing}
	<ConfirmDialog
		title="Delete this piece?"
		message="It cannot be brought back. Your practice record stays."
		confirmLabel="Delete"
		danger
		{busy}
		onconfirm={remove}
		oncancel={() => (removing = null)}
	/>
{/if}

<style>
	section {
		display: grid;
		gap: 12px;
	}

	.pair {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: 14px;
		max-width: 460px;
	}

	figure {
		margin: 0;
	}

	figcaption {
		margin-top: 4px;
		font-size: var(--text-sm);
	}

	ul {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
		gap: 16px;
		margin: 0;
		padding: 0;
		list-style: none;
	}

	.line {
		display: flex;
		align-items: center;
		justify-content: space-between;
	}

	.tools {
		display: flex;
		margin-right: -10px;
	}

	.tools button {
		display: grid;
		place-items: center;
		width: 40px;
		height: 44px;
		padding: 0;
		border: 0;
		background: none;
		color: var(--ink-soft);
	}
</style>
