export const BAND_LABELS = ['1', '2', '3', '4', '5', '6', '7-9'];

export function bandName(band: number | null | undefined): string {
	if (band === null || band === undefined) return 'Dictionary';
	return band === 7 ? 'HSK 7-9' : `HSK ${band}`;
}

export function shortBandLabel(band: number | null | undefined): string {
	if (band === null || band === undefined) return '—';
	return band === 7 ? '7-9' : String(band);
}

export function percent(value: number | null | undefined, digits = 0): string {
	if (value === null || value === undefined || Number.isNaN(value)) return '—';
	return `${(value * 100).toFixed(digits)}%`;
}

export function shortDate(value: string | null | undefined): string {
	if (!value) return '';
	const date = new Date(value);
	if (Number.isNaN(date.getTime())) return '';
	return date.toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
}

/** Compact FSRS interval for a grade button: 45s, 6m, 10m, 3d. */
export function formatInterval(seconds: number | null | undefined): string {
	if (seconds === null || seconds === undefined || !Number.isFinite(seconds)) return '';
	const total = Math.max(0, Math.round(seconds));
	if (total < 60) return `${total}s`;
	if (total < 3600) return `${Math.max(1, Math.round(total / 60))}m`;
	if (total < 86400) return `${Math.max(1, Math.round(total / 3600))}h`;
	return `${Math.max(1, Math.round(total / 86400))}d`;
}

/** Live countdown text: 45 sec, 6 min, 5 min 30 sec, 2 h 5 min. */
export function formatCountdown(seconds: number | null | undefined): string {
	if (seconds === null || seconds === undefined || !Number.isFinite(seconds)) return '';
	const total = Math.max(0, Math.ceil(seconds));
	if (total < 60) return `${total} sec`;
	const minutes = Math.floor(total / 60);
	const secs = total % 60;
	if (minutes < 60) {
		return secs === 0 ? `${minutes} min` : `${minutes} min ${secs} sec`;
	}
	const hours = Math.floor(minutes / 60);
	const rest = minutes % 60;
	return rest === 0 ? `${hours} h` : `${hours} h ${rest} min`;
}
