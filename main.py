import streamlit as st
import sql
import pandas as pd
from chapters import CHAPTERS as ch
from datetime import date

@st.cache_resource
def setup_db():
    sql.init_db()

setup_db() 

SUBJECTS = ['physics', 'chemistry', 'maths', 'biology', 'english']


class Login:
    def signup(self):
        st.header('Hi, welcome')
        st.subheader('Sign up by entering your data')
        with st.form(key='signup_form'):
            name = st.text_input('Enter your name: ')
            std = st.number_input('Enter your standard: ', min_value=12, max_value=12)
            user_id = st.text_input('Create an id: ', max_chars=4)
            st.caption('id can be up to 4 characters')
            submit_button = st.form_submit_button(label='Submit')

        if submit_button:
            name = name.strip()
            user_id = user_id.strip()
            if not name:
                st.warning('Fill the name column')
            elif not user_id:
                st.warning('Enter an id')
            elif sql.user_exists(user_id):
                st.warning('id already exists. Try another')
            else:
                sql.create_user(user_id, name, int(std))
                st.session_state.user_id = user_id
                st.session_state.page = 'subject_selection'
                st.rerun()

        if st.button('Back to login'):
            st.session_state.page = 'home'
            st.rerun()

    def login_page(self):
        st.title('BOARD EXAM SCORE PREDICTOR📚')
        st.caption('Your success begins here')
        st.subheader('Welcome!!!')
        with st.form(key='login_form'):
            user_id = st.text_input('Enter your id: ', max_chars=4)
            submit_button = st.form_submit_button(label='Submit')

        if submit_button:
            user_id = user_id.strip()
            if sql.user_exists(user_id):
                st.session_state.user_id = user_id
                if sql.get_subjects(user_id):
                    st.session_state.page = 'subject_page'
                else:
                    st.session_state.page = 'subject_selection'
                st.rerun()
            else:
                st.warning('Wrong id. Check again')


        st.subheader('Are you a new user? Sign up below👇')
        if st.button('Sign up'):
            st.session_state.page = 'signup'
            st.rerun()

class Progression_cal:
    tick_weightage={
    "chemistry": {"theory": 0.5, "pyq": 0.3, "ncert_read": 0.2},
    "biology":   {"theory": 0.4, "pyq": 0.3, "ncert_read": 0.3},
    "maths":     {"theory": 0.4, "pyq": 0.6, "ncert_read": 0},
    "physics":   {"theory": 0.55, "pyq": 0.45, "ncert_read": 0},
    "english":   {"theory": 0.34, "pyq": 0.33, "ncert_read": 0.33}
     }
    theory_includes_ncert = ('maths', 'physics')

    def progress(self):
        uid=st.session_state.user_id
        subject=st.session_state.current_subject
        chapters=ch[subject]
        total=sum(chapters.values())
        rows=sql.get_progress(uid,subject)
        saved={}
        for row in rows:
            saved[row['chapter']]=row
        expected=0
        weight=self.tick_weightage.get(subject)
        for chapter, mark in chapters.items():
          row = saved.get(chapter, {})
          theory = row.get('theory', 0)
          pyq = row.get('pyq', 0)
          ncert = row.get('ncert_read', 0)
          calculation = (weight['theory'] * theory
                   + weight['pyq'] * pyq
                   + weight['ncert_read'] * ncert)
          expected += mark * calculation  
        return expected,total

class Predictor:
    def subject_selector(self):
        subjects = sql.get_subjects(st.session_state.user_id)
        name=sql.user_name(st.session_state.user_id)
        st.title('BOARD EXAM PREDICTOR')
        st.header(f'Here you go,{name}')
        st.subheader('Subject page')
        for subject in subjects:
         if st.button(subject.title(), key=f'btn_{subject}', use_container_width=True):
            st.session_state.current_subject = subject
            st.session_state.page = 'sub_entry'
            st.rerun()

    def subject_comb(self):
        st.title('BOARD EXAM PREDICTOR📚')
        name=sql.user_name(st.session_state.user_id)
        st.header(f'Hi,{name}')
        st.subheader('Select your subjects combination')
        selected_subs= st.multiselect('choose your subjects', SUBJECTS)
                                                            
        if st.button('Enter'):
            if not selected_subs:
                st.warning('Pick at least one subject')
            else:
                st.write('Great selection of subjects')
                sql.save_subjects(st.session_state.user_id, selected_subs)
                st.session_state.page = 'subject_page'
                st.rerun()

    def subject_entry(self):
        uid = st.session_state.user_id
        subject = st.session_state.current_subject
        st.title(subject.title())
        NCERT_subjects = ('biology', 'chemistry')
        has_ncert = subject in NCERT_subjects

        # 1. saved ticks, as a dict: chapter -> row
        saved = {}
        for row in sql.get_progress(uid, subject):
            saved[row['chapter']] = row

        # 2. build the table (one row per chapter)
        table_rows = []
        for chapter in ch[subject]:
            old = saved.get(chapter, {})
            line = {
                'Chapter': chapter,
                'Theory': bool(old.get('theory', 0)),
                'PYQ': bool(old.get('pyq', 0)),
            }
            if has_ncert:
                line['NCERT'] = bool(old.get('ncert_read', 0))
            table_rows.append(line)
        df = pd.DataFrame(table_rows)

        # 3. show it as an editable table
        edited = st.data_editor(
            df,
            hide_index=True,
            width='stretch',
            disabled=['Chapter'],
            key='editor_' + subject,
        )

        # 4. live count of finished chapters
        tick_columns = [c for c in edited.columns if c != 'Chapter']
        finished = edited[tick_columns].all(axis=1).sum()
        st.caption(f'{finished} of {len(edited)} chapters finished')

        # 5. save button
        if st.button('Save and get progress'):
            with st.spinner('Calculating your expected score...'):
             for i, row in edited.iterrows():
                ncert = int(row['NCERT']) if has_ncert else 0
                sql.save_progress(uid, subject, row['Chapter'],
                                  int(row['Theory']), int(row['PYQ']), ncert)

            # read old history BEFORE saving today's prediction
             today = date.today().isoformat()
             earlier = []
             for h in sql.get_history(uid, subject):
                if h['day']:
                    earlier.append(h)

            marks, total = r.progress()
            pct = round(marks/total*100,1)
            sql.save_prediction(uid, subject, marks, total)
            st.write(f'Expected score for {subject}: {pct}%')

            if len(earlier) == 0:
                st.write('No previous score yet. Come back after your next study session!')
            else:
                last = earlier[-1]
                previous = round(last['predicted_marks'] / last['out_of'] * 100, 1)
                difference = round(pct - previous, 1)
                st.write(f"Previous score: {previous}% on {last['day']}")
                if difference > 0:
                    st.success(f'Increased by {difference}%')
                elif difference < 0:
                    st.warning(f'Reduced by {abs(difference)}%')
                else:
                    st.write('No change since last time')

        if st.button('Back to home'):
            st.session_state.page='subject_page'
            st.rerun()


l = Login()
p = Predictor()
r=Progression_cal()

if 'page' not in st.session_state:
    st.session_state.page = 'home'

if st.session_state.page in ('subject_selection', 'subject_page') and 'user_id' not in st.session_state:
    st.session_state.page = 'home'

if st.session_state.page == 'home':
    l.login_page()
elif st.session_state.page == 'signup':
    l.signup()
elif st.session_state.page == 'subject_selection':
    p.subject_comb()
elif st.session_state.page == 'subject_page':
    p.subject_selector()
elif st.session_state.page=='sub_entry':
    p.subject_entry()

