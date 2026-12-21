import type { UserSettings } from './types';

/** Short interface words that can appear in Chinese. Full sentences stay in English. */
const LABELS = {
	review: ['Review', '复习'],
	learn: ['Learn', '学习'],
	home: ['Home', '主页'],
	chat: ['Chat', '聊天'],
	stories: ['Stories', '故事'],
	notebook: ['Notebook', '笔记本'],
	ink: ['Ink', '写字'],
	voice: ['Speak', '说话'],
	progress: ['Progress', '进步'],
	customize: ['Customize', '设置'],
	dictionary: ['Dictionary', '词典'],
	start: ['Start', '开始'],
	next: ['Next', '下一个'],
	showAnswer: ['Show answer', '看答案'],
	again: ['Again', '再来'],
	hard: ['Hard', '难'],
	good: ['Good', '好'],
	easy: ['Easy', '容易'],
	done: ['Done', '完成'],
	newChat: ['New chat', '新聊天']
} as const;

export type LabelKey = keyof typeof LABELS;
type Immersion = UserSettings['ui_immersion'];

/** The main word, and the small one that goes with it. Full immersion drops the English. */
export function label(key: LabelKey, immersion: Immersion = 'off'): { main: string; small: string } {
	const [english, chinese] = LABELS[key];
	if (immersion === 'full') return { main: chinese, small: '' };
	if (immersion === 'partial') return { main: chinese, small: english };
	return { main: english, small: chinese };
}

/** Always English, for screen readers and titles. */
export const spoken = (key: LabelKey): string => LABELS[key][0];
