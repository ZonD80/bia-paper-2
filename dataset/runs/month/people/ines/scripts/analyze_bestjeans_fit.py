import openpyxl, collections, csv, json, sys

SRC = '/home/bia/files/inbox/web/root/Territory Fit Report REF (3).xlsx'
OUT = '/home/bia/files/state/bestjeans'

wb = openpyxl.load_workbook(SRC, data_only=True)
ws = wb['Sheet1']
rows = list(ws.iter_rows(values_only=True))
data = [r[:7] for r in rows[1:] if r[0] is not None]

REGIONS = ['Midwest', 'South', 'Northeast', 'West Coast']
GENDERS = ['Men', 'Women']

# region x gender x fit -> units, revenue
agg = collections.defaultdict(lambda: [0, 0.0])
for store, region, state, gender, fit, units, rev in data:
    a = agg[(region, gender, fit)]
    a[0] += units
    a[1] += rev

stores = collections.defaultdict(set)
for store, region, state, gender, fit, units, rev in data:
    stores[region].add(store)

result = {}
for region in REGIONS:
    for gender in GENDERS:
        fits = [(fit, v[0], v[1]) for (rg, g, fit), v in agg.items() if rg == region and g == gender]
        tu = sum(f[1] for f in fits); tr = sum(f[2] for f in fits)
        by_units = sorted(fits, key=lambda f: (-f[1], -f[2]))
        by_rev = sorted(fits, key=lambda f: (-f[2], -f[1]))
        result[(region, gender)] = {
            'units': tu, 'revenue': tr, 'fits': len(fits),
            'by_units': by_units, 'by_rev': by_rev,
        }

with open(OUT + '/aggregates.csv', 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['region', 'gender', 'fit', 'units', 'revenue', 'rank_units', 'rank_revenue', 'share_units_pct', 'rev_per_unit'])
    for region in REGIONS:
        for gender in GENDERS:
            r = result[(region, gender)]
            ru = {f[0]: i + 1 for i, f in enumerate(r['by_units'])}
            rr = {f[0]: i + 1 for i, f in enumerate(r['by_rev'])}
            for fit, u, v in r['by_units']:
                w.writerow([region, gender, fit, int(u), int(v), ru[fit], rr[fit],
                            round(100.0 * u / r['units'], 1), round(v / u, 2)])

print('rows', len(data), 'stores', len({r[0] for r in data}), 'states', len({r[2] for r in data}))
print('store count per region:', {k: len(v) for k, v in sorted(stores.items())})
for region in REGIONS:
    for gender in GENDERS:
        r = result[(region, gender)]
        print('\n=== %s / %s: units %d, revenue %d, fits %d' % (region, gender, r['units'], r['revenue'], r['fits']))
        print('  by units  :', ' | '.join('%s %d (%.1f%%, $%d, $%.0f/u)' % (f, u, 100.0*u/r['units'], v, v/u) for f, u, v in r['by_units']))
        print('  by revenue:', ' | '.join('%s $%d (u %d)' % (f, v, u) for f, u, v in r['by_rev']))

# national, by gender
print('\n=== NATIONAL')
for gender in GENDERS:
    fits = collections.defaultdict(lambda: [0, 0.0])
    for (region, g, fit), v in agg.items():
        if g == gender:
            fits[fit][0] += v[0]; fits[fit][1] += v[1]
    tu = sum(v[0] for v in fits.values()); tr = sum(v[1] for v in fits.values())
    print('%s: units %d revenue %d' % (gender, tu, tr))
    for fit, v in sorted(fits.items(), key=lambda kv: -kv[1][0]):
        print('   %-16s %5d u  $%7d  %4.1f%% of units  $%.0f/u' % (fit, v[0], v[1], 100.0*v[0]/tu, v[1]/v[0]))

json.dump({f'{r}|{g}': {'units': result[(r,g)]['units'], 'revenue': result[(r,g)]['revenue'],
                        'by_units': result[(r,g)]['by_units'], 'by_rev': result[(r,g)]['by_rev']}
           for r in REGIONS for g in GENDERS},
          open(OUT + '/aggregates.json', 'w'), indent=1)
print('\nwritten', OUT + '/aggregates.csv')
