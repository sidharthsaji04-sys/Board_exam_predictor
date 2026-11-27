import streamlit as st
import sqlite3 as sql
import time as t

connect=sql.connect('user.db')
cursor=connect.cursor()

class Login:
    def signup(self):
        cursor.execute('CREATE TABLE IF NOT EXISTS user_data(name text,std integer,user_id text PRIMARY KEY)')
        st.header('Hi, welcome')
        st.subheader('Sign up by entering your data')
        with st.form(key='sample'):
          name=st.text_input('Enter your name: ')
          std=st.number_input('Enter your standard: ',min_value=11,max_value=12)
          user_id=st.text_input("create a id: ",help='id must be less than 4 charcters',max_chars=4)
          st.caption('id must be less than 4 charcters')
          submit_button=st.form_submit_button(label='Submit')
          if submit_button:
             cursor.execute("SELECT 1 FROM user_data WHERE user_id=?",(user_id,))
             checker=cursor.fetchone()
             if checker:
                st.warning('id already exists. Try another')
             if not name:
                st.warning("Fill the name column")
             if not std:
                st.warning('Fill the standard column')
             else:
                cursor.execute("INSERT INTO user_data VALUES(?,?,?)",(name,std,user_id))
                connect.commit()
                st.warning('verifying.......🔍')
                t.sleep(2)
                st.session_state.page='subject_selection'
                st.rerun()
       
           
    def login_page(self):
       st.title('BOARD EXAM SCORE PREDICTOR📚')
       st.caption("Your success begins here")
       st.subheader('Welcome!!!')
       with st.form(key='sample'):
        user_id=st.text_input('Enter your id: ',max_chars=4)
        submit_button=st.form_submit_button(label='Submit')
        if submit_button:
              cursor.execute('SELECT 1 FROM user_data WHERE user_id=?',(user_id,))
              result=cursor.fetchone()
              if result:
                 st.warning('verifying.......🔍')
                 t.sleep(2)
                 st.session_state.page='subject_selection'
                 st.rerun()
              else:
                 st.warning('Wrong id. Check again')
       st.subheader('Are you New user, sign up below👇')
       if st.button('Sign up'):
          st.session_state.page='signup'
          st.rerun()

class Predictor:
   def subject_comb(self):
      st.title('BOARD EXAM PREDICTOR📚')
      st.subheader('Select your subjects combination')
      subjects=['physics','chemistry','maths','biology','computer science','english']
      selected=st.multiselect("choose your subjects",subjects)
      for subs in selected:
         subject=subs
      if st.button('Enter'):
            cursor.execute(f"CREATE TABLE IF NOT EXISTS {subject}(user_id text,chapter text,theory integer default 0,PYQ integer default 0,NCERT_read integer default 0,PRIMARY KEY (user_id,chapter),FOREIGN KEY (user_id) REFERENCES user_data(id))")
            connect.commit()
            st.session_state.page='subject_page'
            st.rerun()

   def subject_selector(self):
      st.session_state.page='home'

         

      

l=Login()
p=Predictor()

if 'page' not in st.session_state:
    st.session_state.page = 'home'

if st.session_state.page=='home':
      l.login_page()

elif st.session_state.page=='signup':
   l.signup()

elif st.session_state.page=='subject_selection':
   p.subject_comb()

elif st.session_state.page=='subject_page':
   p.subject_selector


#Just look at the claude's latest chat!!!!!!!, you got this bro.......