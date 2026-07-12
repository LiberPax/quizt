import json
import os
import streamlit as st

st.set_page_config(page_title="Hệ Thống Luyện Đề Trắc Nghiệm", page_icon="🎯", layout="centered")

# Configure the directory where structured quiz files live
DATA_DIR = "data"

@st.cache_data
def discover_and_load_quizzes():
    """Scans the data directory and extracts the title from each JSON quiz file."""
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)
        
    quiz_catalog = {}
    files = [f for f in os.listdir(DATA_DIR) if f.endswith(".json")]
    
    for filename in files:
        full_path = os.path.join(DATA_DIR, filename)
        try:
            with open(full_path, "r", encoding="utf-8") as f:
                quiz_content = json.load(f)
                # Use the descriptive text title inside the JSON, fallback to filename if missing
                title = quiz_content.get("title", filename.replace(".json", ""))
                quiz_catalog[title] = full_path
        except Exception:
            pass # Skips corrupted or malformed json files safely
            
    return quiz_catalog

# Discover files dynamically
quizzes = discover_and_load_quizzes()

st.title("🎯 Hệ Thống Luyện Đề Trắc Nghiệm")
st.write("Vui lòng chọn đề bài trắc nghiệm bạn muốn ôn tập bên dưới.")

if not quizzes:
    st.info(f"Chưa tìm thấy dữ liệu đề thi nào! Hãy đặt các file `.json` đã được parse vào thư mục `{DATA_DIR}/`.")
else:
    # 1. Provide drop-down to toggle between quizzes
    selected_title = st.selectbox("Chọn đề kiểm tra ôn tập:", list(quizzes.keys()))
    selected_path = quizzes[selected_title]
    
    # 2. Track currently selected quiz file to manage state updates accurately 
    if "current_quiz_file" not in st.session_state or st.session_state.current_quiz_file != selected_path:
        st.session_state.current_quiz_file = selected_path
        st.session_state.user_answers = {}
        st.session_state.submitted = False

    # Load selected quiz contents
    with open(selected_path, "r", encoding="utf-8") as f:
        quiz_data = json.load(f)
        
    st.write("---")
    st.header(quiz_data.get("title", "Bài Kiểm Tra"))
    
    # Render Quiz Items
    for q in quiz_data["questions"]:
        q_id = str(q["id"])
        st.subheader(f"Câu {q_id}: {q['question']}")
        
        options_list = [f"{key}. {value}" for key, value in q["options"].items()]
        
        # Pull any existing selected answer from memory state
        current_selection = st.session_state.user_answers.get(q_id, None)
        index = options_list.index(current_selection) if current_selection in options_list else None
        
        choice = st.radio(
            label=f"hidden_label_{q_id}",
            options=options_list,
            index=index,
            key=f"render_q_{q_id}",
            label_visibility="collapsed",
            disabled=st.session_state.submitted
        )
        st.session_state.user_answers[q_id] = choice
        st.write("") 

    st.write("---")
    
    # Handle Submission Mechanics
    if not st.session_state.submitted:
        if st.button("Nộp bài chấm điểm", type="primary", use_container_width=True):
            # Enforce that every single option is filled out
            if len([ans for ans in st.session_state.user_answers.values() if ans is not None]) < len(quiz_data["questions"]):
                st.warning("Bạn chưa hoàn thành toàn bộ câu hỏi. Vui lòng chọn đáp án đầy đủ trước khi nộp bài!")
            else:
                st.session_state.submitted = True
                st.rerun()
    else:
        # Score Evaluation Phase
        score = 0
        total = len(quiz_data["questions"])
        st.header("📊 Kết Quả Chi Tiết")
        
        for q in quiz_data["questions"]:
            q_id = str(q["id"])
            user_choice = st.session_state.user_answers.get(q_id)
            user_key = user_choice.split(".")[0] if user_choice else None
            correct_key = q["answer"]
            
            st.markdown(f"**Câu {q_id}:** {q['question']}")
            if user_key == correct_key:
                score += 1
                st.success(f" Đúng rồi! Đáp án của bạn: {user_choice}")
            else:
                st.error(f" Sai rồi! Bạn đã chọn: {user_choice} | **Đáp án đúng: {correct_key}. {q['options'][correct_key]}**")
                
        # Final Dashboard Summary Card
        percentage = (score / total) * 100
        st.metric(label="Tổng điểm số đạt được", value=f"{score}/{total}", delta=f"{percentage:.1f}%")
        
        if st.button("Làm Lại Đề Này từ Đầu", use_container_width=True):
            st.session_state.user_answers = {}
            st.session_state.submitted = False
            st.rerun()