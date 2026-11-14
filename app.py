import json
import streamlit as st
import storage as db
from mentor import Ollama, MentorError

st.set_page_config(page_title='AI Project Mentor • Tabz', page_icon='🧭', layout='wide')
db.init_db()
client = Ollama()

st.title('🧭 AI Project Mentor')
st.caption('By Tabz · Build something real. Understand every step. Powered by local Ollama.')
with st.sidebar:
    st.header('Your workspace')
    if st.button('Refresh models'):
        st.session_state.pop('models', None)
    if 'models' not in st.session_state:
        try:
            st.session_state.models = client.models()
        except MentorError as exc:
            st.warning(str(exc))
    models = st.session_state.get('models', [])
    model = st.selectbox('Ollama model', models, placeholder='Start Ollama, then refresh')
    if not models:
        st.info('Install a model with: ollama pull qwen2.5-coder:3b')
    st.caption('Uses the Ollama server on this computer by default. No AI API key required.')
    all_projects = db.projects()
    ids = [p['id'] for p in all_projects]
    by_id = {p['id']: p for p in all_projects}
    active = st.selectbox('Saved projects', ids, format_func=lambda i: by_id[i]['name'],
                          index=ids.index(st.session_state.active) if st.session_state.get('active') in ids else 0,
                          placeholder='Create your first project')

with st.expander('✨ Start a new project', expanded=not all_projects):
    with st.form('new_project'):
        name = st.text_input('Project name', placeholder='My expense tracker', max_chars=100)
        idea = st.text_area('What do you want to build?', max_chars=3000)
        level = st.select_slider('Experience', ['Beginner', 'Intermediate', 'Advanced'])
        create = st.form_submit_button('Generate learning roadmap', disabled=not model)
    if create:
        if not name.strip() or not idea.strip():
            st.warning('Enter a project name and idea first.')
        else:
            try:
                with st.spinner('Breaking your idea into learnable steps…'):
                    tasks = client.plan(model, idea.strip(), level)
                st.session_state.active = db.create_project(name.strip(), idea.strip(), level, tasks)
                st.rerun()
            except MentorError as exc:
                st.error(str(exc))

if active is None:
    st.info('Start with an idea above. Your mentor will turn it into a step-by-step roadmap.')
    st.stop()

project = by_id[active]
tasks = db.records('tasks', active)
st.subheader(project['name'])
st.write(project['idea'])
completed = sum(t['done'] for t in tasks)
st.progress(completed / len(tasks) if tasks else 0, text=f'{completed} of {len(tasks)} tasks completed · {project["level"]}')
roadmap, chat, review, journal = st.tabs(['📍 Roadmap', '💬 Ask your mentor', '🔎 Code review', '📓 Learning journal'])
with roadmap:
    for i, task in enumerate(tasks, 1):
        with st.expander(f'{i}. {task["title"]}', expanded=not task['done']):
            st.markdown(task['description'])
            st.info('Learn first: ' + task['concepts'])
            done = st.checkbox('I built and checked this task', value=bool(task['done']), key=f'done_{task["id"]}')
            if done != bool(task['done']):
                db.set_done(task['id'], done)
                st.rerun()
with chat:
    mode = st.radio('Mentoring style', ['Give me a hint', 'Explain a concept', 'Walk me through it'], horizontal=True)
    for message in db.records('messages', active):
        with st.chat_message(message['role']):
            st.markdown(message['content'])
    question = st.chat_input('What are you stuck on?', disabled=not model, max_chars=4000)
    if question:
        history = [{'role': m['role'], 'content': m['content']} for m in db.records('messages', active)][-12:]
        context = f'Project: {project["idea"]}. Level: {project["level"]}. Roadmap: ' + json.dumps([dict(t) for t in tasks])
        try:
            with st.spinner('Your mentor is thinking…'):
                answer = client.chat(model, [{'role': 'user', 'content': context}] + history +
                                     [{'role': 'user', 'content': f'{mode}: {question}'}])
            db.save_exchange(active, question, answer)
            st.rerun()
        except MentorError as exc:
            st.error(str(exc))
with review:
    st.caption('Paste your attempt. The mentor reads code but never executes it.')
    with st.form('review'):
        language = st.selectbox('Language', ['Python', 'JavaScript', 'TypeScript', 'Java', 'Other'])
        goal = st.text_input('What should this code do?', max_chars=1000)
        code = st.text_area('Your code', height=260, max_chars=20000)
        submit = st.form_submit_button('Review my attempt', disabled=not model)
    if submit:
        if not code.strip():
            st.warning('Paste some code to review.')
        else:
            try:
                with st.spinner('Reading your code…'):
                    result = client.chat(model, [{'role': 'user', 'content':
                        f'Learner: {project["level"]}. Project: {project["idea"]}. Review this {language} code. '
                        f'Goal: {goal}. Explain what works, likely bugs with line references, small hints to fix them, '
                        f'and suggested tests. Do not claim execution. Code:\n```\n{code}\n```'}])
                db.save_note(active, '## Code review\n\n' + result)
                st.session_state[f'review_{active}'] = result
            except MentorError as exc:
                st.error(str(exc))
    if st.session_state.get(f'review_{active}'):
        st.markdown(st.session_state[f'review_{active}'])
        st.caption('Saved in your learning journal.')
with journal:
    with st.form('note'):
        note = st.text_area('What did you learn today?', max_chars=5000)
        save = st.form_submit_button('Save note')
    if save and note.strip():
        db.save_note(active, note.strip())
        st.success('Note saved.')
    notes = db.records('notes', active)
    for item in reversed(notes):
        with st.expander(item['created'] + ' · ' + item['content'].splitlines()[0][:70]):
            st.markdown(item['content'])
    export = {'project': dict(project), 'tasks': [dict(t) for t in db.records('tasks', active)],
              'messages': [dict(m) for m in db.records('messages', active)], 'notes': [dict(n) for n in notes]}
    st.download_button('Export project & learning history', json.dumps(export, indent=2),
                       file_name=f'mentor-project-{active}.json', mime='application/json')
