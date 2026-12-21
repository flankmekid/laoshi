import { beforeEach, expect, it, vi } from 'vitest';
import { Exchange } from './world.svelte';
import { ApiError } from './api';

const fake = vi.hoisted(() => ({
	user: { id: 'alice' }, read: vi.fn(), remember: vi.fn(), post: vi.fn()
}));
vi.mock('./auth.svelte', () => ({ auth: { session: { user: fake.user } } }));
vi.mock('./offline/sync.svelte', () => ({ sync: fake }));
vi.mock('./api', async (original) => ({ ...await original<typeof import('./api')>(), postJson: fake.post }));

beforeEach(() => {
	vi.resetAllMocks();
	fake.user.id = 'alice';
	fake.read.mockResolvedValue({ data: { revision: 1 }, saved: true });
});

it('ignores a response after switching accounts', async () => {
	const world = new Exchange();
	const pending = world.load();
	fake.user.id = 'bob';
	await pending;
	expect(world.data).toBeUndefined();
});

it('refreshes a stale save without repeating a purchase', async () => {
	const world = new Exchange();
	await world.load();
	expect(world.offline).toBe(true);
	fake.read.mockResolvedValue({ data: { revision: 2 }, saved: false });
	fake.post.mockRejectedValue(new ApiError(409, 'Changed'));
	expect(await world.act('buy', 'plant')).toBe(false);
	expect(fake.post).toHaveBeenCalledTimes(1);
	expect(world.data?.revision).toBe(2);
	expect(world.offline).toBe(false);
	expect(world.busy).toBe(false);
});

it('keeps a confirmed purchase when offline storage fails', async () => {
	const world = new Exchange();
	await world.load();
	fake.post.mockResolvedValue({ revision: 2, coins: 50 });
	fake.remember.mockRejectedValue(new Error('Quota'));
	expect(await world.act('buy', 'plant')).toBe(true);
	expect(world.data?.coins).toBe(50);
	expect(world.error).toContain('Saved online');
});
