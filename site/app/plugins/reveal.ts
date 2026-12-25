import type { Directive } from 'vue';

type RevealDirective = Directive<HTMLElement, number | undefined>;

declare module 'vue' {
    interface GlobalDirectives {
        vReveal: RevealDirective;
    }
}

export default defineNuxtPlugin((nuxtApp) => {
    let observer: IntersectionObserver | null = null;

    const getObserver = (): IntersectionObserver => {
        observer ??= new IntersectionObserver(
            (entries) => {
                for (const entry of entries) {
                    if (entry.isIntersecting) {
                        entry.target.classList.add('is-revealed');
                        observer?.unobserve(entry.target);
                    }
                }
            },
            { rootMargin: '0px 0px -10% 0px', threshold: 0.1 }
        );

        return observer;
    };

    const reveal: RevealDirective = {
        getSSRProps: () => ({}),
        mounted(element, { value }) {
            element.classList.add('reveal');

            if (value) {
                element.style.setProperty('--reveal-delay', `${value}ms`);
            }

            getObserver().observe(element);
        },
        unmounted(element) {
            observer?.unobserve(element);
        },
    };

    nuxtApp.vueApp.directive('reveal', reveal);
});
