import xlrd, pandas as pd, os

dataset_dir = os.path.join('Dataset', 'dataset')
files = [f for f in os.listdir(dataset_dir) if not f.startswith('._')]
all_rows = []

for fname in sorted(files):
    fpath = os.path.join(dataset_dir, fname)
    try:
        if fname.endswith('.ods'):
            df = pd.read_excel(fpath, engine='odf')
        else:
            df = pd.read_excel(fpath, engine='xlrd')
        df.columns = ['state_code','state_name','district_code','district_name','subdistrict_code','subdistrict_name','village_code','area_name']
        # Filter to village-level rows (skip header/summary rows)
        vc = df['village_code'].astype(str).str.strip().str.replace('.0','',regex=False)
        df = df[~vc.isin(['0','000000','nan',''])]
        all_rows.append(df)
        print(fname + ': ' + str(len(df)))
    except Exception as e:
        print('ERROR ' + fname + ': ' + str(e))

combined = pd.concat(all_rows, ignore_index=True)
combined['state_name'] = combined['state_name'].str.strip().str.title()
combined['district_name'] = combined['district_name'].str.strip().str.title()
combined['subdistrict_name'] = combined['subdistrict_name'].str.strip().str.title()
combined['area_name'] = combined['area_name'].str.strip().str.title()
combined['state_code'] = combined['state_code'].astype(str).str.replace('.0','',regex=False).str.strip()
combined['district_code'] = combined['district_code'].astype(str).str.replace('.0','',regex=False).str.strip()
combined['subdistrict_code'] = combined['subdistrict_code'].astype(str).str.replace('.0','',regex=False).str.strip()
combined['village_code'] = combined['village_code'].astype(str).str.replace('.0','',regex=False).str.strip()

print('Total villages: ' + str(len(combined)))
combined.to_csv('all_villages.csv', index=False)
print('Saved all_villages.csv')
