<script lang="ts">
	import { page } from '$app/state';
	import Icon from './Icon.svelte';

	const tabs = [
		{ href: '/revise', label: 'Revise', hanzi: '复习', icon: 'revise' },
		{ href: '/study', label: 'Study', hanzi: '学习', icon: 'book' },
		{ href: '/', label: 'Home', hanzi: '主页', icon: 'home', center: true },
		{ href: '/chat', label: 'Chat', hanzi: '聊天', icon: 'chat' },
		{ href: '/customize', label: 'Customize', hanzi: '设置', icon: 'sliders' }
	];

	function isActive(href: string): boolean {
		const path = page.url.pathname;
		if (href === '/') return path === '/';
		return path === href || path.startsWith(href + '/');
	}
</script>

<nav class="tabbar" aria-label="Main">
	{#each tabs as tab (tab.href)}
		<a
			href={tab.href}
			class:active={isActive(tab.href)}
			class:center={tab.center}
			aria-current={isActive(tab.href) ? 'page' : undefined}
		>
			<span class="icon"><Icon name={tab.icon} size={tab.center ? 25 : 22} /></span>
			<span class="label">{tab.label}</span>
			<span class="hanzi" aria-hidden="true">{tab.hanzi}</span>
		</a>
	{/each}
</nav>

<style>
	.tabbar {
		position: fixed;
		z-index: 40;
		left: 50%;
		bottom: calc(10px + var(--safe-bottom));
		transform: translateX(-50%);
		width: min(560px, calc(100vw - 24px));
		display: grid;
		grid-template-columns: repeat(5, minmax(0, 1fr));
		align-items: end;
		padding: 8px 8px 6px;
		background: color-mix(in srgb, var(--card) 96%, transparent);
		border: 1px solid var(--line);
		border-radius: var(--radius-lg);
		box-shadow: var(--shadow);
		backdrop-filter: blur(10px);
	}

	a {
		display: grid;
		justify-items: center;
		gap: 1px;
		min-height: 52px;
		padding: 5px 2px 3px;
		border-radius: var(--radius-sm);
		color: var(--muted);
		text-decoration: none;
		font-size: 0.72rem;
		font-weight: 700;
		letter-spacing: 0.01em;
	}

	a:hover {
		color: var(--ink);
		background: color-mix(in srgb, var(--ink) 4%, transparent);
	}

	a.active {
		color: var(--cinnabar-deep);
		background: color-mix(in srgb, var(--cinnabar) 8%, transparent);
	}

	a.active .hanzi {
		color: var(--cinnabar-deep);
		opacity: 0.9;
	}

	a:not(.center).active .icon {
		color: var(--cinnabar);
	}

	.icon {
		display: grid;
		place-items: center;
		height: 28px;
	}

	.hanzi {
		font-family: var(--font-cjk);
		font-size: 0.62rem;
		font-weight: 500;
		color: var(--muted);
		opacity: 0.72;
	}

	a.center .icon {
		width: 46px;
		height: 46px;
		margin-top: -20px;
		border-radius: 50%;
		background: var(--solid);
		color: var(--on-solid);
		border: 3px solid var(--card);
		box-shadow: 0 8px 18px -12px color-mix(in srgb, var(--cinnabar-fill) 90%, transparent);
	}

	a.center .label {
		margin-top: 1px;
	}

	a.center.active .icon {
		background: var(--cinnabar-fill);
	}

	@media (max-width: 360px) {
		.hanzi {
			display: none;
		}
	}
</style>
