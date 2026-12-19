import type { Expression } from '../types';

export type Activity = 'resting' | 'reading' | 'listening' | 'thinking' | 'speaking' | 'talking';

// Laughing, thinking and surprise are still pictures, so speech uses a pose that can talk.
const SPEAKING: Record<Expression, string> = {
	neutral: 'explain',
	happy: 'welcome',
	thinking: 'explain',
	proud: 'proud',
	gentle_disappointed: 'concern',
	surprised: 'tease'
};

/** Which picture fits what Yue is doing. `expressions` comes from the outfit's manifest. */
export function poseFor(
	activity: Activity,
	expression: Expression,
	expressions: Record<string, string>
): string {
	if (activity === 'speaking') return SPEAKING[expression];
	if (activity === 'listening') return 'listen';
	if (activity === 'thinking') return 'think';
	if (activity === 'talking') return expressions[expression] ?? 'listen';
	if (expression !== 'neutral') return expressions[expression] ?? 'book';
	return activity === 'reading' ? 'read' : 'book';
}
