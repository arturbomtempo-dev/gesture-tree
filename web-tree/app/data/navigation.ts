export interface NavigationItem {
    id: string;
    label: string;
}

export const NAVIGATION: readonly NavigationItem[] = [
    { id: 'home', label: 'Início' },
    { id: 'together', label: 'Juntos' },
    { id: 'meaning', label: 'Significado' },
    { id: 'share', label: 'Compartilhe' },
];

export const FILM_ANCHOR = 'film';
