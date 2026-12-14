import { EXPRESSIONS, type Expression } from './types';

class AvatarState {
	expression = $state<Expression>('neutral');
	private timer: ReturnType<typeof setTimeout> | null = null;

	set(expression: string | null | undefined, holdMs = 0): void {
		const next = EXPRESSIONS.includes(expression as Expression)
			? (expression as Expression)
			: 'neutral';
		this.expression = next;
		if (this.timer) clearTimeout(this.timer);
		this.timer = null;
		if (holdMs > 0) {
			this.timer = setTimeout(() => {
				this.expression = 'neutral';
				this.timer = null;
			}, holdMs);
		}
	}
}

export const avatarState = new AvatarState();
