import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { brand } from '../src/brand';

const root = new URL('..', import.meta.url).pathname.replace(/%20/g, ' ');
const files = (dir: string): string[] =>
  readdirSync(join(root, dir), { withFileTypes: true }).flatMap((f) => (f.isDirectory() ? files(join(dir, f.name)) : [join(dir, f.name)]));
const site = [...files('src'), 'index.html', 'package.json'].map((f) => ({ f, text: readFileSync(join(root, f), 'utf8') }));
const naming = (pattern: RegExp, skip: RegExp = /^$/) => site.filter((s) => !skip.test(s.f) && pattern.test(s.text)).map((s) => s.f);

describe('brand', () => {
  it('reads the name from the one shared config file', () => {
    expect(brand.name).toBe(JSON.parse(readFileSync(join(root, '../brand/brand.json'), 'utf8')).name);
  });
  it('never hard-codes the name', () => expect(naming(/Orvia/)).toEqual([]));
  it('has no trace of the old names', () => expect(naming(/switchboard|callflow/i)).toEqual([]));
  it('does not link to the planned domain yet', () => expect(naming(/orvia\.ai/i)).toEqual([]));
  it('shows no plans, trials or bills', () => {
    expect(naming(/free trial|upgrade|subscription|billing|invoice|per month|\/month|pricing/i, /src\/domain/)).toEqual([]);
  });
});
