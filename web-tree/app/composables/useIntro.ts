export type IntroPhase = 'playing' | 'revealing' | 'done';

export function useIntro() {
    const phase = useState<IntroPhase>('intro-phase', () => 'playing');
    const revealed = computed(() => phase.value !== 'playing');
    const finished = computed(() => phase.value === 'done');

    const beginReveal = (): void => {
        if (phase.value === 'playing') {
            phase.value = 'revealing';
        }
    };

    const finish = (): void => {
        phase.value = 'done';
    };

    const replay = (): void => {
        phase.value = 'playing';
    };

    return {
        phase: readonly(phase),
        revealed,
        finished,
        beginReveal,
        finish,
        replay,
    };
}
