export interface Credit {
    name: string;
    url: string;
}

export const AUTHOR: Credit = {
    name: 'Artur Bomtempo',
    url: 'https://www.arturbomtempo.dev',
};

export const FILM = {
    youtubeId: 'dKx2m4u5HhQ' as string | null,
    title: 'O nascimento de Jesus: a promessa que atravessou gerações',
};

export const PHOTO_CREDITS: readonly Credit[] = [
    { name: 'Osman Rana', url: 'https://unsplash.com/photos/GivWtOgGyAY' },
    { name: 'Vladimir Gladkov', url: 'https://unsplash.com/photos/6QtccoZQnpk' },
    { name: 'JESHOOTS.COM', url: 'https://unsplash.com/photos/MCm43tSNVhY' },
    { name: 'Simon Berger', url: 'https://unsplash.com/photos/2moDfzogTUc' },
];
