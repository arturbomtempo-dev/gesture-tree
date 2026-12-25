<script setup lang="ts">
import { FILM_ANCHOR } from '~/data/navigation';
import { AUTHOR, FILM } from '~/data/site';
</script>

<template>
    <section id="meaning" class="meaning section" aria-labelledby="meaning-title">
        <div class="meaning__glow" aria-hidden="true" />
        <div class="meaning__inner container">
            <SectionHeading v-reveal eyebrow="O verdadeiro significado" title-id="meaning-title">
                <template #title>
                    Um menino nasceu, e o mundo recebeu <em>a sua luz.</em>
                </template>
            </SectionHeading>

            <div class="meaning__grid">
                <article class="meaning__story">
                    <p v-reveal class="meaning__lead">
                        Por trás das luzes, das músicas e dos presentes, o Natal celebra o
                        acontecimento que mudou a história: o nascimento de Jesus.
                    </p>
                    <p v-reveal>
                        Há mais de dois mil anos, na pequena cidade de Belém, Deus escolheu se
                        aproximar de nós. Não em um palácio, mas em uma manjedoura, nascido em uma
                        família humilde que não tinha onde ficar.
                    </p>
                    <p v-reveal>
                        Esse é o coração do Natal. É a história de um amor que desce para nos
                        encontrar exatamente onde estamos. Jesus veio trazer paz aos inquietos,
                        perdão aos feridos e esperança para todos. Cada presente que trocamos é um
                        pequeno eco do maior presente já dado.
                    </p>
                    <blockquote v-reveal class="meaning__quote">
                        <span class="meaning__quote-mark" aria-hidden="true">&ldquo;</span>
                        <p class="meaning__quote-text">
                            Não tenham medo. Estou lhes trazendo boas novas de grande alegria, que
                            são para todo o povo: Hoje, na cidade de Davi, lhes nasceu o Salvador,
                            que é Cristo, o Senhor.
                        </p>
                        <cite class="meaning__cite">Lucas 2:10-11</cite>
                    </blockquote>
                    <p v-reveal>
                        A estrela que abriu esta página lembra a estrela de Belém, a luz que guiou
                        os magos até o menino. Ela ainda aponta o caminho hoje: amar uns aos outros,
                        ser generosos e abrir espaço para Jesus em nossas casas e em nossos
                        corações.
                    </p>
                </article>

                <aside :id="FILM_ANCHOR" class="meaning__film" aria-labelledby="film-title">
                    <div v-reveal="150" class="meaning__film-card">
                        <VideoEmbed :title="FILM.title" :video-id="FILM.youtubeId" />
                        <div class="meaning__film-copy">
                            <p class="meaning__film-label">Assista ao vídeo</p>
                            <h3 id="film-title" class="meaning__film-title">{{ FILM.title }}</h3>
                            <p class="meaning__film-text">
                                Um vídeo idealizado e roteirizado por {{ AUTHOR.name }} para
                                mostrar, em poucos minutos, o verdadeiro significado do Natal.
                            </p>
                        </div>
                    </div>
                </aside>
            </div>
        </div>
    </section>
</template>

<style scoped>
.meaning {
    overflow: clip;
}

.meaning__glow {
    position: absolute;
    top: 10%;
    right: -20%;
    width: min(56rem, 120vw);
    aspect-ratio: 1;
    border-radius: 50%;
    background: radial-gradient(closest-side, rgb(236 200 130 / 0.08), transparent);
    pointer-events: none;
}

.meaning__inner {
    position: relative;
    display: grid;
    gap: clamp(3rem, 6vw, 4.5rem);
}

.meaning__grid {
    display: grid;
    gap: clamp(3.5rem, 8vw, 5rem);
}

.meaning__story {
    display: grid;
    gap: 1.5rem;
    max-width: 38rem;
    font-size: clamp(1.02rem, 1.5vw, 1.12rem);
    line-height: 1.8;
    color: var(--color-text-soft);
    text-wrap: pretty;
}

.meaning__lead {
    font-family: var(--font-display);
    font-size: clamp(1.45rem, 2.6vw, 1.85rem);
    font-weight: 300;
    line-height: 1.45;
    color: var(--color-text);
}

.meaning__quote {
    display: grid;
    gap: 1.25rem;
    margin-block: 1.25rem;
    padding-block: clamp(1.75rem, 4vw, 2.5rem);
    border-block: 1px solid var(--color-line);
}

.meaning__quote-mark {
    height: 1.6rem;
    font-family: var(--font-display);
    font-size: 4.5rem;
    font-weight: 300;
    line-height: 1;
    color: var(--color-gold);
    opacity: 0.85;
}

.meaning__quote-text {
    font-family: var(--font-display);
    font-size: clamp(1.25rem, 2.2vw, 1.55rem);
    font-style: italic;
    font-weight: 300;
    line-height: 1.5;
    color: var(--color-text);
}

.meaning__cite {
    font-family: var(--font-mono);
    font-size: 0.72rem;
    font-style: normal;
    letter-spacing: 0.24em;
    text-transform: uppercase;
    color: var(--color-gold);
}

.meaning__film-card {
    display: grid;
    gap: 1.75rem;
}

.meaning__film-copy {
    display: grid;
    gap: 0.75rem;
}

.meaning__film-label {
    font-family: var(--font-mono);
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.24em;
    text-transform: uppercase;
    color: var(--color-gold);
}

.meaning__film-title {
    font-family: var(--font-display);
    font-size: clamp(1.5rem, 2.6vw, 1.9rem);
    font-weight: 300;
    line-height: 1.2;
}

.meaning__film-text {
    max-width: 30rem;
    line-height: 1.75;
    color: var(--color-muted);
}

@media (max-width: 59.99rem) {
    .meaning__film-card {
        max-width: 38rem;
    }
}

@media (min-width: 60rem) {
    .meaning__grid {
        grid-template-columns: minmax(0, 1fr) minmax(0, 1.05fr);
        align-items: start;
    }

    .meaning__film-card {
        position: sticky;
        top: calc(var(--header-height) + 2.5rem);
    }

    .meaning__film {
        align-self: stretch;
    }
}
</style>
