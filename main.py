import streamlit as st
import sql
import pandas as pd
from chapters import CHAPTERS as ch

sql.init_db()  

SUBJECTS = ['physics', 'chemistry', 'maths', 'biology', 'english']


class Login:
    def signup(self):
        st.header('Hi, welcome')
        st.subheader('Sign up by entering your data')
        with st.form(key='signup_form'):
            name = st.text_input('Enter your name: ')
            std = st.number_input('Enter your standard: ', min_value=11, max_value=12)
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
    "chemistry": {"theory": 0.3, "pyq": 0.3, "ncert_read": 0.4},
    "biology":   {"theory": 0.3, "pyq": 0.3, "ncert_read": 0.4},
    "maths":     {"theory": 0.4, "pyq": 0.55, "ncert_read": 0.05},
    "physics":   {"theory": 0.45, "pyq": 0.45, "ncert_read": 0.1},
    "english":   {"theory": 0.34, "pyq": 0.33, "ncert_read": 0.33}
     }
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
        for chapter,mark in chapters.items():
            row=saved.get(chapter,{})
            calculation=(weight['theory']*row.get('theory',0) + weight['pyq']*row.get('pyq',0) +weight['ncert_read']*row.get('ncert_read',0))
            expected+=mark*calculation
            sql.save_prediction(uid,subject,expected,total)
        return round(expected/total*100,1)

class Predictor:
    def subject_selector(self):
        subjects = sql.get_subjects(st.session_state.user_id)
        st.title('Subject page')
        for subject in subjects:
         if st.button(subject.title(), key=f'btn_{subject}', use_container_width=True):
            st.session_state.current_subject = subject
            st.session_state.page = 'sub_entry'
            st.rerun()

    def subject_comb(self):
        st.title('BOARD EXAM PREDICTOR📚')
        st.subheader('Select your subjects combination')
        selected_subs= st.multiselect('choose your subjects', SUBJECTS)

        if st.button('Enter'):
            if not selected_subs:
                st.warning('Pick at least one subject')
            else:
                sql.save_subjects(st.session_state.user_id, selected_subs)
                st.session_state.page = 'subject_page'
                st.rerun()

    def subject_entry(self):
        uid=st.session_state.user_id
        subject=st.session_state.current_subject

        st.title(subject.title())
        rows=sql.get_progress(uid,subject)
        saved={}
        for row in rows:
            saved[row['chapter']]=row
            
        h1, h2, h3, h4,h5 = st.columns([3, 1, 1, 1,2])
        h1.write('**Chapter**')
        h2.write('**Theory**')
        h3.write('**PYQ**')
        h4.write('**NCERT READ**')
        h5.write('**PROGRESS**')

        ticks = {}
        for chapter in ch[subject]:
            old = saved.get(chapter, {})
            c1, c2, c3, c4,c5= st.columns([3, 1, 1, 1,2])
            c1.write(chapter)
            theory = c2.checkbox('theory', value=bool(old.get('theory', 0)),
                                 key='theory_' + subject + chapter, label_visibility='collapsed')
            pyq = c3.checkbox('pyq', value=bool(old.get('pyq', 0)),
                              key='pyq_' + subject + chapter, label_visibility='collapsed')
            ncert_read = c4.checkbox('ncert_read', value=bool(old.get('ncert_read', 0)),
                                key='ncert_read_' + subject + chapter, label_visibility='collapsed')
            done = theory + pyq + ncert_read      
            if done == 3:
             c5.write('Finished ☑️')
            elif done == 2:
             c5.write('One more to go :)')
            else:
             c5.write('Incomplete :(')

            ticks[chapter] = (theory, pyq, ncert_read)
        left,right=st.columns([5,1])
        with right:
            if st.button('Get progress'):
              for chapter in ticks:
                theory, pyq, ncert_read = ticks[chapter]
                sql.save_progress(uid, subject, chapter, int(theory), int(pyq), int(ncert_read))
              predicted_mark=r.progress()
              past_score=sql.get_history(uid,subject)
              st.write(f'Expected score for {subject} - {predicted_mark}%')
              for row in past_score:
                  previous_mark=row['predicted_marks']
              st.write(f'Previous score-{round(previous_mark)}%')
              difference=predicted_mark-previous_mark
              if predicted_mark>previous_mark:
                  st.write(f'Increased {difference}%')
              else:
                  st.write(f"Reduced {difference}%")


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


