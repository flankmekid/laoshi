import { gsap } from 'gsap';

/** Leave layout and focus to the browser. Only animate the arrival. */
export function appear(node: HTMLElement, y = 8, duration = 0.22) {
	if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
	return gsap.fromTo(node, { y, opacity: 0 }, {
		y: 0, opacity: 1, duration, ease: 'power2.out', overwrite: true,
		clearProps: 'transform,opacity'
	});
}

export function enter(node: HTMLElement) {
	const tween = appear(node);
	return { destroy: () => { tween?.kill(); } };
}
