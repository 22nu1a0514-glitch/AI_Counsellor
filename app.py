from flask import Flask, render_template, request
import pickle
import pandas as pd
from preprocessing.preprocess import preprocess_text

app = Flask(__name__)

# Load model and vectorizer
with open('models/model.pkl', 'rb') as f:
    model = pickle.load(f)

with open('models/vectorizer.pkl', 'rb') as f:
    vectorizer = pickle.load(f)

# Load colleges data
colleges_df = pd.read_csv('datasets/colleges.csv')

try:
    eamcet_df = pd.read_csv('datasets/eamcet_colleges.csv')
except FileNotFoundError:
    eamcet_df = pd.DataFrame(columns=['college','recommended_course','min_rank','avg_rank','branch_count'])

try:
    andhra_df = pd.read_csv('datasets/andhra_eamcet_colleges.csv')
except FileNotFoundError:
    andhra_df = pd.DataFrame(columns=['college','recommended_course','min_rank','avg_rank','branch_count'])

try:
    telangana_df = pd.read_csv('datasets/telangana_eamcet_colleges.csv')
except FileNotFoundError:
    telangana_df = pd.DataFrame(columns=['college','recommended_course','min_rank','avg_rank','branch_count'])

STREAM_OPTIONS = [
    'Computer Science', 'Data Science', 'Cyber Security',
    'Web Development', 'Cloud Computing', 'Artificial Intelligence'
]

def predict_course(user_input, marks, stream, location):
    # Preprocess input
    combined = preprocess_text(user_input) + " " + preprocess_text(stream) + " " + location
    X = vectorizer.transform([combined])
    prediction = model.predict(X)[0]
    return prediction

import re

def parse_profile(message):
    text = message.lower()
    profile = {'name': None, 'marks': None, 'interests': None, 'stream': None, 'location': None}

    # Name
    m = re.search(r"name\s+is\s+([a-zA-Z]+)", text)
    if m:
        profile['name'] = m.group(1).title()

    # Marks
    m = re.search(r"(\b[0-9]{1,3}\b)", text)
    if m:
        val = int(m.group(1))
        if 0 <= val <= 100:
            profile['marks'] = val

    # Stream
    for s in STREAM_OPTIONS:
        if s.lower() in text:
            profile['stream'] = s
            break

    # Location
    for l in colleges_df['college'].tolist() + colleges_df['course'].tolist():
        pass
    common_locations = ['hyderabad', 'delhi', 'mumbai', 'chennai', 'trichy']
    for loc in common_locations:
        if loc in text:
            profile['location'] = loc.title()
            break

    # Interests
    if 'interested in' in text:
        interests = text.split('interested in',1)[1].strip()
        if interests:
            profile['interests'] = interests
    elif 'I like' in message or 'i like' in text:
        sp = re.split(r'i like|i enjoy|i love', text, 1)
        if len(sp) > 1:
            profile['interests'] = sp[1].strip()

    return profile


def answer_general_query(message):
    m = message.lower()
    if 'why' in m and 'ai' in m:
        return "AI is a strong career path due to automation demand, high salary, and broad industry use."
    if 'what is' in m and 'data science' in m:
        return "Data Science combines statistics, programming, and domain knowledge to extract insights from data."
    if 'top college' in m or 'best college' in m:
        # fallback to simple information
        return "Use the bot entry flow to specify your course and location; we'll give top college options accordingly."
    return None

def extract_city(college_name):
    if pd.isna(college_name):
        return ''
    parts = [p.strip() for p in college_name.split(',') if p.strip()]
    if not parts:
        return ''
    # look at last token for city
    return parts[-1].lower()


def get_colleges(course, location=None):
    location = (location or '').strip().lower()

    if not eamcet_df.empty and course in eamcet_df['recommended_course'].unique():
        df = eamcet_df[eamcet_df['recommended_course'] == course].copy()
        df['city'] = df['college'].apply(extract_city)

        if location:
            loc_keywords = {location}
            if location in ['vizag', 'visakhapatnam']:
                loc_keywords.update(['vizag', 'visakhapatnam'])
            if location in ['hyderabad']:
                loc_keywords.update(['hyderabad', 'secunderabad'])

            loc_df = pd.DataFrame()
            for key in loc_keywords:
                mask = df['city'].str.contains(key, case=False, na=False) | df['college'].str.contains(key, case=False, na=False)
                loc_df = pd.concat([loc_df, df[mask]])
            loc_df = loc_df.drop_duplicates().copy()

            if not loc_df.empty:
                loc_df = loc_df.sort_values(by='min_rank').head(5)
                return [{'college': row['college'], 'nirf_rank': int(row['min_rank'] if not pd.isna(row['min_rank']) else 999999)} for _, row in loc_df.iterrows()]

            # fallback to college master dataset (includes manually added Vizag/Andhra entries)
            location_pattern = '|'.join(loc_keywords)
            fallback_df = colleges_df[(colleges_df['course'] == course) & (colleges_df['college'].str.contains(location_pattern, case=False, na=False))]
            if not fallback_df.empty:
                fallback_df = fallback_df.sort_values(by='nirf_rank').head(5)
                # if we have less than 3 local matches, append best overall to give more options
                if len(fallback_df) < 3:
                    extra = df.sort_values(by='min_rank').head(5)
                    extra = extra[~extra['college'].isin(fallback_df['college'])]
                    extra_records = [{'college': r['college'], 'nirf_rank': int(r['min_rank'] if not pd.isna(r['min_rank']) else 999999)} for _, r in extra.iterrows()]
                    existing = [{'college': r['college'], 'nirf_rank': int(r['nirf_rank'])} for _, r in fallback_df.iterrows()]
                    return existing + extra_records[:3-len(existing)]
                return fallback_df.to_dict('records')

        # fallback: best overall in course
        df = df.sort_values(by='min_rank').head(5)
        return [{'college': row['college'], 'nirf_rank': int(row['min_rank'] if not pd.isna(row['min_rank']) else 999999)} for _, row in df.iterrows()]

    result = colleges_df[colleges_df['course'] == course].sort_values(by='nirf_rank').head(3)
    return result.to_dict('records')

@app.route('/chat', methods=['POST'])
def chat():
    data = request.get_json() or {}
    name = data.get('name', '').strip()
    marks = data.get('marks')
    interests = data.get('interests', '').strip()
    stream = data.get('stream', '').strip()
    location = data.get('location', '').strip()

    # first answer general knowledge queries if any
    general_reply = answer_general_query(data.get('message', ''))
    if general_reply:
        return {'reply': general_reply}

    # try parse profile from free text if not all fields present
    if not all([name, marks, interests, stream, location]):
        parsed = parse_profile(data.get('message', ''))
        name = name or parsed.get('name')
        marks = marks or parsed.get('marks')
        interests = interests or parsed.get('interests')
        stream = stream or parsed.get('stream')
        location = location or parsed.get('location')

    if not all([name, marks, interests, stream, location]):
        missing = [k for k,v in [('name',name),('marks',marks),('interests',interests),('stream',stream),('location',location)] if not v]
        return {'reply': f"Please provide the following details: {', '.join(missing)}."}, 400

    try:
        marks = int(marks)
    except (ValueError, TypeError):
        return {'reply': 'Marks should be a number between 0 and 100, please send valid marks.'}, 400

    recommended_course = predict_course(interests, marks, stream, location)
    recommended_colleges = get_colleges(recommended_course, location)

    reply = (
        f"Great {name}! With {marks} marks and interests in '{interests}', "
        f"I recommend you pursue: {recommended_course}. "
        f"Top colleges in {location} for this course: "
        + ", ".join([c['college'] for c in recommended_colleges])
    )

    return {
        'reply': reply,
        'name': name,
        'marks': marks,
        'course': recommended_course,
        'colleges': recommended_colleges,
    }

@app.route("/", methods=["GET"])
def home():
    return render_template("index.html")

if __name__ == "__main__":
    app.run(debug=True)
