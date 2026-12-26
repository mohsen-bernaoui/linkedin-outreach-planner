export type Look = 'focus' | 'list' | 'split';

export const LOOKS: { value: Look; label: string; help: string }[] = [
  { value: 'focus', label: 'One by one', help: 'One person large, the next ones beside. Fastest with the keyboard.' },
  { value: 'list', label: 'Checklist', help: 'The whole day as a numbered list; open one at a time.' },
  { value: 'split', label: 'Inbox', help: 'Names on the left, message on the right. Jump around freely.' },
];

export const storedLook = (): Look => (localStorage.getItem('today-look') as Look | null) ?? 'focus';
