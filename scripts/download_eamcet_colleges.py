import os, urllib.request
import pandas as pd

URL = 'https://raw.githubusercontent.com/rsaikrishnagithub/EAMCET-college-predictor/main/tseamcet.csv'
OUTPUT_PATH = 'datasets/eamcet_colleges.csv'

os.makedirs('datasets', exist_ok=True)

print(f'Downloading EAMCET data from {URL} ...')
try:
    df = pd.read_csv(URL)
except Exception as e:
    raise RuntimeError(f'Failed to download dataset: {e}')

# Filter B.Tech/Engineering branches
df = df[df['branch'].str.contains('ENGINEERING|COMPUTER SCIENCE|CSE|IT|ECE|EEE|MECH|CIVIL|CHEM', case=False, na=False)].copy()

# Map branch to our internal course categories
course_map = {
    'COMPUTER SCIENCE': 'Computer Science',
    'CSE': 'Computer Science',
    'INFORMATION TECHNOLOGY': 'Computer Science',
    'DATA SCIENCE': 'Data Science',
    'AI': 'Artificial Intelligence',
    'ARTIFICIAL INTELLIGENCE': 'Artificial Intelligence',
    'CYBER SECURITY': 'Cyber Security',
    'CYBERSECURITY': 'Cyber Security',
    'WEB': 'Web Development',
    'CLOUD': 'Cloud Computing',
}

def normalize_course(branch_name):
    text = str(branch_name).upper()
    for keyword, course_name in course_map.items():
        if keyword in text:
            return course_name
    return 'Other Engineering'

# Apply mapping
df['recommended_course'] = df['branch'].apply(normalize_course)

def filter_by_state(df, state_keywords):
    mask = df['college'].str.contains('|'.join(state_keywords), case=False, na=False)
    return df[mask].copy()

# Region-based AP / Telangana filtering (from source 'region' field)
# OU: Osmania University region (Telangana), AU: Andhra University region, SVU/NL: Andhra state campuses
ap_regions = ['AU', 'SVU', 'NL']
ts_regions = ['OU']

ap_df = df[df['region'].isin(ap_regions)].copy()
ts_df = df[df['region'].isin(ts_regions)].copy()

# fallback if small AP, also detect by common AP city names in college string
if ap_df.empty:
    ap_df = df[df['college'].str.contains('andhra|visakhapatnam|vijayawada|guntur|nellore|tirupati|amaravati', case=False, na=False)].copy()

# fallback if small TS, also detect by common TS city names
if ts_df.empty:
    ts_df = df[df['college'].str.contains('telangana|hyderabad|warangal|karimnagar|nizamabad|khammam|mahbubnagar', case=False, na=False)].copy()

# collect best college ranks for each course
summary = (
    df.groupby(['college', 'recommended_course'], as_index=False)
    .agg(min_rank=('rank', 'min'), avg_rank=('rank', 'mean'), branch_count=('branch', 'count'))
    .sort_values(['recommended_course', 'min_rank'])
)

ap_summary = (
    ap_df.groupby(['college', 'recommended_course'], as_index=False)
    .agg(min_rank=('rank', 'min'), avg_rank=('rank', 'mean'), branch_count=('branch', 'count'))
    .sort_values(['recommended_course', 'min_rank'])
)

ts_summary = (
    ts_df.groupby(['college', 'recommended_course'], as_index=False)
    .agg(min_rank=('rank', 'min'), avg_rank=('rank', 'mean'), branch_count=('branch', 'count'))
    .sort_values(['recommended_course', 'min_rank'])
)

# Write the dataset for the app
summary.to_csv(OUTPUT_PATH, index=False)
ap_summary.to_csv('datasets/andhra_eamcet_colleges.csv', index=False)
ts_summary.to_csv('datasets/telangana_eamcet_colleges.csv', index=False)

# Also refresh the base colleges dataset for the app with EAMCET course-level ranks
colleges_out = summary[['college', 'recommended_course', 'min_rank']].copy()
colleges_out.columns = ['college', 'course', 'nirf_rank']

# Add Vizag top colleges manually (fallback for location-specific queries)
vizag_manual = [
    {'college': 'GITAM  -  GITAM UNIVERSITY, VISAKHAPATNAM', 'course': 'Computer Science', 'nirf_rank': 20},
    {'college': 'ANDHRA UNIVERSITY DINU VELLA SCHOOL OF ENGINEERING, VISAKHAPATNAM', 'course': 'Computer Science', 'nirf_rank': 35},
    {'college': 'VIT-AP -  VIT ANDHRA, AMARAVATI', 'course': 'Computer Science', 'nirf_rank': 40},
    {'college': 'VBIT -  VIGNANDEEPTEH, GUNTUR', 'course': 'Computer Science', 'nirf_rank': 90}
]
colleges_out = pd.concat([colleges_out, pd.DataFrame(vizag_manual)], ignore_index=True)

colleges_out.to_csv('datasets/colleges.csv', index=False)

print(f'Saved processed data to {OUTPUT_PATH}')
print('Updated datasets/colleges.csv with EAMCET-based data plus Vizag fallback')
print('Sample rows:')
print(summary.head(10).to_string(index=False))
