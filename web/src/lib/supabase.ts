import { createClient } from '@supabase/supabase-js';
import { env } from '$env/dynamic/public';

export const supabaseUrl = env.PUBLIC_SUPABASE_URL ?? '';
export const supabaseAnonKey = env.PUBLIC_SUPABASE_ANON_KEY ?? '';
export const supabaseConfigured = Boolean(supabaseUrl && supabaseAnonKey);

// A placeholder keeps module evaluation safe before the project env is filled in.
export const supabase = createClient(
	supabaseUrl || 'https://placeholder.supabase.co',
	supabaseAnonKey || 'placeholder-anon-key',
	{
		auth: {
			persistSession: true,
			autoRefreshToken: true,
			detectSessionInUrl: false
		}
	}
);
