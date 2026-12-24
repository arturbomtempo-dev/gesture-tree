<script setup lang="ts">
import { FILM_ANCHOR } from '~/data/navigation';
import { AUTHOR, FILM } from '~/data/site';
</script>

<template>
    <section id="meaning" class="meaning section" aria-labelledby="meaning-title">
        <div class="meaning__glow" aria-hidden="true" />
        <div class="meaning__inner container">
            <SectionHeading v-reveal eyebrow="The true meaning" title-id="meaning-title">
                <template #title>
                    A child was born, and the world received <em>its light.</em>
                </template>
            </SectionHeading>

            <div class="meaning__grid">
                <article class="meaning__story">
                    <p v-reveal class="meaning__lead">
                        Behind the lights, the songs and the gifts, Christmas celebrates the event
                        that changed history: the birth of Jesus.
                    </p>
                    <p v-reveal>
                        More than two thousand years ago, in the small town of Bethlehem, God chose
                        to come close to us. Not in a palace, but in a manger, born to a humble
                        family who had nowhere else to stay.
                    </p>
                    <p v-reveal>
                        That is the heart of Christmas. It is the story of a love that comes down to
                        meet us exactly where we are. Jesus came to bring peace to the restless,
                        forgiveness to the broken and hope to everyone. Every gift we exchange is a
                        small echo of the greatest gift ever given.
                    </p>
                    <blockquote v-reveal class="meaning__quote">
                        <p>
                            "Do not be afraid. I bring you good news that will cause great joy for
                            all the people. Today in the town of David a Savior has been born to
                            you; he is the Messiah, the Lord."
                        </p>
                        <cite class="meaning__cite">Luke 2:10-11</cite>
                    </blockquote>
                    <p v-reveal>
                        The star that opened this page recalls the star over Bethlehem, the light
                        that guided the wise men to the child. It still points the way today: to
                        love one another, to be generous, and to make room for Jesus in our homes
                        and in our hearts.
                    </p>
                </article>

                <aside :id="FILM_ANCHOR" class="meaning__film" aria-labelledby="film-title">
                    <div v-reveal="150" class="meaning__film-card">
                        <VideoEmbed :title="FILM.title" :video-id="FILM.youtubeId" />
                        <div class="meaning__film-copy">
                            <p class="meaning__film-label">A short film by {{ AUTHOR.name }}</p>
                            <h3 id="film-title" class="meaning__film-title">{{ FILM.title }}</h3>
                            <p class="meaning__film-text">
                                Watch the short film I created to share this message: the story
                                behind Christmas, told in a few minutes and from the heart.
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
    position: relative;
    display: grid;
    gap: 1rem;
    margin-block: 1rem;
    padding: 0.25rem 0 0.25rem clamp(1.25rem, 3vw, 2rem);
    border-left: 1px solid var(--color-gold);
}

.meaning__quote p {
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
