import { isAuthRetryableFetchError, type Session } from '@supabase/supabase-js';
import { sync } from './offline/sync.svelte';
import { sessionKey, supabase, supabaseConfigured } from './supabase';

/** The last session on this device. Offline study needs to know whose data to open. */
function savedSession(): Session | null {
	try {
		const saved = JSON.parse(localStorage.getItem(sessionKey) ?? 'null') as Session | null;
		return saved?.user ? saved : null;
	} catch {
		return null;
	}
}

class AuthState {
	session = $state<Session | null>(null);
	ready = $state(false);
	error = $state<string | null>(null);
	private initPromise: Promise<void> | null = null;
	private unsubscribe: (() => void) | null = null;

	init(): Promise<void> {
		if (this.initPromise) return this.initPromise;
		this.initPromise = (async () => {
			if (!supabaseConfigured) {
				this.error = 'Supabase is not configured. Set PUBLIC_SUPABASE_URL and PUBLIC_SUPABASE_ANON_KEY.';
				this.ready = true;
				return;
			}
			try {
				const { data, error } = await supabase.auth.getSession();
				// An expired token cannot be renewed offline. That is not a sign-out.
				const offline = isAuthRetryableFetchError(error);
				this.session = data.session ?? (offline ? savedSession() : null);
				const { data: listener } = supabase.auth.onAuthStateChange((event, session) => {
					if (session || event === 'SIGNED_OUT') this.session = session;
				});
				this.unsubscribe = () => listener.subscription.unsubscribe();
			} catch (error) {
				this.error = error instanceof Error ? error.message : 'Could not check your session.';
			} finally {
				this.ready = true;
			}
		})();
		return this.initPromise;
	}

	async signIn(email: string, password: string): Promise<boolean> {
		this.error = null;
		if (!supabaseConfigured) {
			this.error = 'Supabase is not configured.';
			return false;
		}
		const { data, error } = await supabase.auth.signInWithPassword({ email, password });
		if (error) {
			this.error = error.message;
			return false;
		}
		this.session = data.session;
		return true;
	}

	async signOut(): Promise<void> {
		this.error = null;
		const userId = this.session?.user.id;
		if (supabaseConfigured) await supabase.auth.signOut();
		this.session = null;
		if (userId) await sync.erase();
	}

	async refresh(): Promise<Session | null> {
		if (!supabaseConfigured) return null;
		const { data, error } = await supabase.auth.refreshSession();
		if (isAuthRetryableFetchError(error)) return null;
		if (data.session) {
			this.session = data.session;
			return data.session;
		}
		this.session = null;
		return null;
	}

	dispose(): void {
		this.unsubscribe?.();
		this.unsubscribe = null;
	}
}

export const auth = new AuthState();
