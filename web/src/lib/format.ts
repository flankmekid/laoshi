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
