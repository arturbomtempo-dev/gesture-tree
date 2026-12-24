export interface NavigationItem {
    id: string;
    label: string;
}

export const NAVIGATION: readonly NavigationItem[] = [
    { id: 'home', label: 'Home' },
    { id: 'together', label: 'Together' },
    { id: 'meaning', label: 'Meaning' },
    { id: 'share', label: 'Pass it on' },
];

export const FILM_ANCHOR = 'film';
