import type { Outfit } from '../cosmetics';
import type { FaceAtlas } from './face';
import { yueUrl } from './url';

const ROOT = '/yue/v1/';

export type Room = 'auto' | 'overcast' | 'morning' | 'sunset' | 'rainNight' | 'winter';

export function roomAt(room: Room, hour: number): Exclude<Room, 'auto'> {
	if (room !== 'auto') return room;
	if (hour < 6 || hour >= 20) return 'rainNight';
	if (hour < 11) return 'morning';
	return hour < 17 ? 'overcast' : 'sunset';
}

interface Scene {
	portrait: string;
	landscape: string;
}

export interface Manifest {
	faceAtlas: string;
	defaultPose: string;
	poses: Record<string, string>;
	expressions: Record<string, string>;
	backgrounds: Scene;
	backgroundVariants: Record<string, Scene>;
	outfits: Record<string, string>;
	/** The milestone books that have a picture, such as "50" for 50 known words. */
	shelf?: string[];
}

export interface OutfitAssets {
	manifest: Pick<Manifest, 'poses' | 'expressions' | 'defaultPose'>;
	/** Folder of this outfit's manifest. Its poses and atlas are relative to it. */
	base: string;
	atlas: FaceAtlas;
	atlasImage: ImageBitmap;
}

const folder = (path: string): string => path.slice(0, path.lastIndexOf('/') + 1);

async function getJson<T>(url: string): Promise<T> {
	const response = await fetch(yueUrl(url));
	if (!response.ok) throw new Error(`${url}: HTTP ${response.status}`);
	return response.json() as Promise<T>;
}

async function getImage(url: string, signal?: AbortSignal): Promise<ImageBitmap> {
	const response = await fetch(yueUrl(url), { signal });
	if (!response.ok) throw new Error(`${url}: HTTP ${response.status}`);
	return createImageBitmap(await response.blob());
}

/** Remember a successful load. A failure is forgotten, so the next call tries again. */
function remembered<K, V>(load: (key: K) => Promise<V>): (key: K) => Promise<V> {
	const kept = new Map<K, Promise<V>>();
	return (key) => {
		let value = kept.get(key);
		if (!value) {
			value = load(key);
			kept.set(key, value);
			value.catch(() => kept.delete(key));
		}
		return value;
	};
}

const manifestOnce = remembered((url: string) => getJson<Manifest>(url));
export const loadManifest = (): Promise<Manifest> => manifestOnce(`${ROOT}manifest.json`);

export const loadOutfit = remembered(async (outfit: Outfit): Promise<OutfitAssets> => {
	const root = await loadManifest();
	const nested = root.outfits[outfit];
	const base = nested ? ROOT + folder(nested) : ROOT;
	const manifest = nested ? await getJson<Manifest>(ROOT + nested) : root;
	const atlasUrl = base + manifest.faceAtlas;
	const atlas = await getJson<FaceAtlas>(atlasUrl);
	return { manifest, base, atlas, atlasImage: await getImage(folder(atlasUrl) + atlas.image) };
});

/** Address of one still pose, for a small picture outside the room. */
export async function poseUrl(outfit: Outfit, pose: string): Promise<string> {
	const { manifest, base } = await loadOutfit(outfit);
	return yueUrl(base + (manifest.poses[pose] ?? manifest.poses[manifest.defaultPose]));
}

export async function loadPose(
	assets: OutfitAssets,
	pose: string,
	signal?: AbortSignal
): Promise<ImageBitmap> {
	const file = assets.manifest.poses[pose] ?? assets.manifest.poses[assets.manifest.defaultPose];
	return getImage(assets.base + file, signal);
}

/** The books on top of the bookcase, lowest first. One without a picture is left out. */
export function shelfBooks(manifest: Pick<Manifest, 'shelf'>, keepsakes: string[] = []): string[] {
	return (manifest.shelf ?? [])
		.filter((goal) => keepsakes.includes(`known-${goal}`))
		.sort((a, b) => Number(a) - Number(b));
}

export const bookUrl = (goal: string): string => yueUrl(`${ROOT}shelf/${goal}.webp`);

export function roomUrl(manifest: Manifest, room: Room, portrait: boolean): string {
	const scene = manifest.backgroundVariants[room] ?? manifest.backgrounds;
	return ROOT + (portrait ? scene.portrait : scene.landscape);
}
