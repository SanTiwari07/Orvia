const show = (options: Intl.DateTimeFormatOptions) => { const f = new Intl.DateTimeFormat('en-GB', options); return (iso: string) => f.format(new Date(iso)); };
export const day = show({ day: 'numeric', month: 'short', year: 'numeric' });
export const moment = show({ day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit', hour12: true });
export const count = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;
/** "1 min 42 s" */
export const lasted = (seconds: number) => (seconds < 60 ? `${seconds} s` : `${Math.floor(seconds / 60)} min${seconds % 60 ? ` ${seconds % 60} s` : ''}`);
