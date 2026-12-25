/** Dollars, with more decimals for amounts under a cent. */
export const dollars = (n: number) => `$${n.toFixed(n > 0 && n < 0.01 ? 4 : 2)}`;
