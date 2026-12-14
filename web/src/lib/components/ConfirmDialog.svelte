<script lang="ts">
	let {
		title = 'Are you sure?',
		message = '',
		confirmLabel = 'Confirm',
		cancelLabel = 'Cancel',
		busy = false,
		danger = false,
		onconfirm,
		oncancel
	}: {
		title?: string;
		message?: string;
		confirmLabel?: string;
		cancelLabel?: string;
		busy?: boolean;
		danger?: boolean;
		onconfirm: () => void;
		oncancel: () => void;
	} = $props();
</script>

<div class="overlay" role="presentation" onclick={(event) => event.target === event.currentTarget && oncancel()}>
	<div class="dialog card" role="dialog" aria-modal="true" aria-label={title} tabindex="-1">
		<p class="page-kicker">Please confirm</p>
		<h2 class="section-title">{title}</h2>
		{#if message}<p class="message">{message}</p>{/if}
		<div class="actions">
			<button class="btn btn-ghost" type="button" onclick={oncancel} disabled={busy}>
				{cancelLabel}
			</button>
			<button
				class="btn {danger ? 'btn-danger' : 'btn-primary'}"
				type="button"
				onclick={onconfirm}
				disabled={busy}
			>
				{busy ? 'Working…' : confirmLabel}
			</button>
		</div>
	</div>
</div>

<style>
	.overlay {
		position: fixed;
		z-index: 80;
		inset: 0;
		display: grid;
		place-items: center;
		padding: 20px;
		background: var(--overlay, rgba(20, 16, 12, 0.45));
		backdrop-filter: blur(3px);
	}

	.dialog {
		width: min(440px, 100%);
		display: grid;
		gap: 12px;
		padding: 22px;
	}

	.message {
		color: var(--ink-soft);
		line-height: 1.55;
	}

	.actions {
		display: flex;
		justify-content: flex-end;
		gap: 10px;
		padding-top: 4px;
	}
</style>
