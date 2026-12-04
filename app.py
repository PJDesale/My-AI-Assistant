import hashlib
import re
from io import BytesIO

import streamlit as st
from pypdf import PdfReader

from database import (
    initialize_database,
    register_user,
    authenticate_user,
    create_chat,
    save_message,
    get_user_chats,
    get_chat_messages,
    delete_chat
)

from ai_service import stream_ai, MODEL
from admin import render_admin_page, is_admin

from style import (
    apply_custom_style,
    apply_auth_style,
    apply_chat_style,
    hero_html,
    auth_header_html,
    brand_html,
    welcome_html,
    topbar_html,
    profile_html,
    pdf_status_html,
    side_label_html,
    TYPING_HTML,
    COMPOSER_NOTE_HTML
)


# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="My AI Assistant",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

apply_custom_style()


# =====================================================
# SUGGESTED PROMPTS (welcome screen cards)
# =====================================================

SUGGESTIONS = [
    {
        "key": "explain",
        "icon": "💡",
        "title": "Explain a concept",
        "desc": "Break down any topic in simple English",
        "prompt": "Explain how machine learning works in simple English "
                  "with a real-life example."
    },
    {
        "key": "python",
        "icon": "🐍",
        "title": "Write Python code",
        "desc": "Clean, commented code with examples",
        "prompt": "Write a Python function that checks whether a string "
                  "is a palindrome, with comments and example usage."
    },
    {
        "key": "sql",
        "icon": "🗄️",
        "title": "Help with SQL queries",
        "desc": "Learn joins, filters and aggregations",
        "prompt": "Explain SQL JOINs with simple examples and sample queries."
    },
    {
        "key": "document",
        "icon": "📄",
        "title": "Analyze a document",
        "desc": "Summarize the PDF you upload",
        "prompt": "Summarize this PDF in simple English.",
        "needs_pdf": True
    },
]


# =====================================================
# SESSION STATE
# =====================================================

DEFAULTS = {
    "user": None,
    "active_chat_id": None,
    "messages": [],
    "database_ready": False,
    "search_chat": "",
    "pdf_name": None,
    "pdf_text": "",
    "pdf_hash": None,
    "pdf_uploader_version": 0,
    "confirm_delete": None,
    "pending_question": None,
    "view": "chat"
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


# =====================================================
# DATABASE INITIALIZATION
# =====================================================

if not st.session_state.database_ready:

    try:
        if not initialize_database():
            st.error(
                "Database connection failed. Check the [postgresql] section "
                "of your secrets (host, user, password, dbname, port)."
            )
            st.stop()

        st.session_state.database_ready = True

    except Exception as e:
        st.error("Database connection failed.")
        st.exception(e)
        st.stop()


# =====================================================
# HELPER FUNCTIONS
# =====================================================

def get_user_id():
    return st.session_state.user["user_id"]


def get_chat_id(chat):

    if isinstance(chat, dict):
        return chat.get("chat_id")

    return chat[0]


def get_chat_title(chat):

    if isinstance(chat, dict):
        return chat.get("chat_title", "New Chat")

    return chat[2]


def escape_markdown(text):
    """Stop chat titles from being rendered as markdown/LaTeX in buttons."""
    return re.sub(r"([\\`*_{}\[\]()#+!|~:<>$])", r"\\\1", text)


def short_title(title, limit=34):
    title = " ".join(str(title).split())
    return title if len(title) <= limit else title[:limit - 1] + "…"


def start_new_chat():

    user_id = get_user_id()

    chat_id = create_chat(user_id)

    st.session_state.active_chat_id = chat_id
    st.session_state.messages = []
    st.session_state.view = "chat"

    st.rerun()


def load_chat(chat_id):

    user_id = get_user_id()

    rows = get_chat_messages(chat_id, user_id)

    messages = []

    for row in rows:

        if isinstance(row, dict):

            role = row.get("role")
            content = row.get("message_text", "")

        else:

            role = row[1]
            content = row[2]

        messages.append({
            "role": role,
            "content": content
        })

    st.session_state.active_chat_id = chat_id
    st.session_state.messages = messages
    st.session_state.view = "chat"

    st.rerun()


# =====================================================
# PDF EXTRACTION
# =====================================================

def extract_pdf_text(pdf_bytes):

    reader = PdfReader(BytesIO(pdf_bytes))

    pages = []

    for page_number, page in enumerate(reader.pages, start=1):

        page_text = page.extract_text() or ""

        if page_text.strip():

            pages.append(
                f"Page {page_number}:\n{page_text}"
            )

    return "\n\n".join(pages)


def clear_pdf():

    st.session_state.pdf_name = None
    st.session_state.pdf_text = ""
    st.session_state.pdf_hash = None

    # New uploader key => the uploader widget is reset, so the removed
    # file is not silently re-extracted on the next run.
    st.session_state.pdf_uploader_version += 1

    st.rerun()


# =====================================================
# PDF UPLOAD SECTION
# =====================================================

def pdf_upload_section():

    uploaded_file = st.file_uploader(
        "Choose a PDF file",
        type=["pdf"],
        key=f"pdf_uploader_{st.session_state.pdf_uploader_version}"
    )

    if uploaded_file is not None:

        pdf_bytes = uploaded_file.getvalue()

        current_hash = hashlib.sha256(
            pdf_bytes
        ).hexdigest()

        if current_hash != st.session_state.pdf_hash:

            try:

                with st.spinner("Extracting PDF text..."):

                    extracted_text = extract_pdf_text(pdf_bytes)

                    if not extracted_text.strip():

                        st.warning(
                            "No selectable text found. "
                            "This may be a scanned PDF."
                        )

                    else:

                        st.session_state.pdf_name = uploaded_file.name
                        st.session_state.pdf_text = extracted_text[:16000]
                        st.session_state.pdf_hash = current_hash

                        st.success("PDF uploaded successfully!")

            except Exception as e:

                st.error("Unable to read PDF.")
                st.exception(e)

    if st.session_state.pdf_text:

        st.markdown(
            pdf_status_html(
                st.session_state.pdf_name,
                len(st.session_state.pdf_text)
            ),
            unsafe_allow_html=True
        )

        with st.expander("🔍 View Extracted PDF Text"):

            st.text_area(
                "Extracted PDF content",
                value=st.session_state.pdf_text[:5000],
                height=220,
                disabled=True
            )

        if st.button("🗑️ Remove PDF", key="remove_pdf"):
            clear_pdf()


# =====================================================
# AUTHENTICATION PAGE (full-screen split layout)
# =====================================================

def authentication_page():

    apply_auth_style()

    with st.container(key="auth_root"):

        left_col, right_col = st.columns(
            [1.15, 1],
            gap="small",
            vertical_alignment="center"
        )

        # LEFT: AI hero artwork (pure CSS / inline SVG)

        with left_col:

            st.markdown(hero_html(), unsafe_allow_html=True)

        # RIGHT: login / sign-up form

        with right_col:

            with st.container(key="auth_card"):

                st.markdown(
                    auth_header_html(),
                    unsafe_allow_html=True
                )

                login_tab, signup_tab = st.tabs(
                    ["Sign In", "Sign Up"]
                )

                # SIGN IN

                with login_tab:

                    with st.form("login_form"):

                        email = st.text_input(
                            "Email Address",
                            placeholder="you@example.com",
                            key="login_email"
                        )

                        # type="password" shows Streamlit's built-in
                        # show / hide (eye) toggle.
                        password = st.text_input(
                            "Password",
                            type="password",
                            placeholder="Enter your password",
                            key="login_password"
                        )

                        login_submit = st.form_submit_button(
                            "Sign In  →",
                            type="primary"
                        )

                    if login_submit:

                        if not email.strip() or not password:

                            st.warning("Please enter email and password.")

                        else:

                            try:

                                user = authenticate_user(
                                    email.strip(),
                                    password
                                )

                                if user and user.get("disabled"):

                                    st.error(
                                        "This account has been disabled. "
                                        "Please contact an administrator."
                                    )

                                elif user:

                                    st.session_state.user = user

                                    chats = get_user_chats(
                                        user["user_id"]
                                    )

                                    if chats:

                                        latest_chat_id = get_chat_id(chats[0])
                                        load_chat(latest_chat_id)

                                    else:

                                        start_new_chat()

                                else:

                                    st.error("Invalid email or password.")

                            except Exception as e:

                                st.error("Login failed.")
                                st.exception(e)

                # SIGN UP

                with signup_tab:

                    with st.form("signup_form"):

                        full_name = st.text_input(
                            "Full Name",
                            placeholder="Enter your full name",
                            key="signup_name"
                        )

                        signup_email = st.text_input(
                            "Email Address",
                            placeholder="you@example.com",
                            key="signup_email"
                        )

                        signup_password = st.text_input(
                            "Create Password",
                            type="password",
                            placeholder="Create a password",
                            key="signup_password"
                        )

                        confirm_password = st.text_input(
                            "Confirm Password",
                            type="password",
                            placeholder="Re-enter your password",
                            key="confirm_password"
                        )

                        signup_submit = st.form_submit_button(
                            "Create Account  →",
                            type="primary"
                        )

                    if signup_submit:

                        if (
                            not full_name.strip()
                            or not signup_email.strip()
                            or not signup_password
                            or not confirm_password
                        ):

                            st.warning("Please fill all fields.")

                        elif signup_password != confirm_password:

                            st.error("Passwords do not match.")

                        else:

                            try:

                                result = register_user(
                                    full_name.strip(),
                                    signup_email.strip(),
                                    signup_password
                                )

                                if isinstance(result, tuple):

                                    success = (
                                        bool(result[0])
                                        if len(result) > 0
                                        else False
                                    )

                                    message = (
                                        str(result[1])
                                        if len(result) > 1
                                        else "Registration completed."
                                    )

                                else:

                                    success = bool(result)

                                    message = (
                                        "Account created successfully."
                                        if success
                                        else "Registration failed."
                                    )

                                if success:

                                    st.success(message)

                                    st.info(
                                        "Please sign in using your account."
                                    )

                                else:

                                    st.error(message)

                            except Exception as e:

                                st.error("Registration failed.")
                                st.exception(e)


# =====================================================
# AI RESPONSE GENERATION
# =====================================================

def _hide_loader_on_first_chunk(chunks, loader):
    """Pass chunks through; remove the 'thinking' dots when text arrives."""

    first = True

    for chunk in chunks:

        if first:
            loader.empty()
            first = False

        yield chunk


def generate_response(question, container):

    user_id = get_user_id()
    chat_id = st.session_state.active_chat_id

    save_message(
        chat_id,
        "user",
        question,
        user_id=user_id
    )

    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    history = st.session_state.messages[:-1]

    document_context = st.session_state.pdf_text

    with container:

        with st.chat_message("user"):

            st.markdown(question)

        with st.chat_message("assistant"):

            loader = st.empty()
            loader.markdown(TYPING_HTML, unsafe_allow_html=True)

            try:

                response = st.write_stream(
                    _hide_loader_on_first_chunk(
                        stream_ai(
                            question,
                            history,
                            document_context=document_context
                        ),
                        loader
                    )
                )

                if not response:

                    response = (
                        "I couldn't generate a response. "
                        "Please try again."
                    )

            except Exception as e:

                response = (
                    "Sorry, an error occurred while generating the response."
                )

                st.error(response)
                st.exception(e)

            finally:

                loader.empty()

    save_message(
        chat_id,
        "assistant",
        response,
        user_id=user_id
    )

    st.session_state.messages.append({
        "role": "assistant",
        "content": response
    })


# =====================================================
# SIDEBAR
# =====================================================

def render_sidebar(user, user_id):

    with st.sidebar:

        st.markdown(brand_html(), unsafe_allow_html=True)

        if st.button(
            "New Chat",
            icon=":material/add:",
            type="primary",
            key="new_chat"
        ):

            start_new_chat()

        # Admin panel toggle (admins only)

        if is_admin(user):

            in_admin = st.session_state.view == "admin"

            if st.button(
                "Back to Chat" if in_admin else "Admin Panel",
                icon=(
                    ":material/arrow_back:"
                    if in_admin
                    else ":material/admin_panel_settings:"
                ),
                key="toggle_admin"
            ):

                st.session_state.view = "chat" if in_admin else "admin"
                st.rerun()

        # Search

        st.markdown(
            side_label_html("Search Chat History"),
            unsafe_allow_html=True
        )

        st.text_input(
            "Search conversations",
            placeholder="Search chats...",
            label_visibility="collapsed",
            key="search_chat"
        )

        # Conversations

        st.markdown(
            side_label_html("Conversations"),
            unsafe_allow_html=True
        )

        chats = get_user_chats(
            user_id,
            search_text=st.session_state.search_chat
        )

        with st.container(height=290, key="history"):

            if not chats:

                st.caption("No conversations found.")

            for chat in chats:

                chat_id = get_chat_id(chat)
                title = get_chat_title(chat)

                col1, col2 = st.columns([5, 1.3], gap="small")

                with col1:

                    if st.button(
                        escape_markdown(short_title(title)),
                        key=f"chat_{chat_id}",
                        icon=":material/chat_bubble_outline:"
                    ):

                        load_chat(chat_id)

                with col2:

                    if st.button(
                        "🗑️",
                        key=f"delete_{chat_id}",
                        help="Delete conversation"
                    ):

                        st.session_state.confirm_delete = chat_id

                if st.session_state.confirm_delete == chat_id:

                    st.warning("Delete this conversation?")

                    yes_col, no_col = st.columns(2)

                    with yes_col:

                        if st.button("Yes", key=f"yes_{chat_id}"):

                            delete_chat(chat_id, user_id)

                            st.session_state.confirm_delete = None

                            if st.session_state.active_chat_id == chat_id:

                                st.session_state.active_chat_id = None
                                st.session_state.messages = []

                            st.rerun()

                    with no_col:

                        if st.button("No", key=f"no_{chat_id}"):

                            st.session_state.confirm_delete = None
                            st.rerun()

        # PDF

        with st.expander("📄 Upload PDF", expanded=False):

            pdf_upload_section()

        # Profile + logout

        st.markdown(
            profile_html(
                user.get("full_name", "User"),
                user.get("email", "")
            ),
            unsafe_allow_html=True
        )

        if st.button(
            "Log out",
            icon=":material/logout:",
            key="logout"
        ):

            for key in list(st.session_state.keys()):
                del st.session_state[key]

            st.rerun()

        st.caption(f"{MODEL} · Gemini · PostgreSQL")


# =====================================================
# MAIN CHAT AREA
# =====================================================

def queue_prompt(item):
    """Send a suggestion card's prompt as the next question."""

    if item.get("needs_pdf") and not st.session_state.pdf_text:

        st.toast(
            "Upload a PDF from the sidebar first.",
            icon="📄"
        )
        return

    st.session_state.pending_question = item["prompt"]
    st.rerun()


def render_welcome():

    st.markdown(welcome_html(), unsafe_allow_html=True)

    with st.container(key="suggestions"):

        for row_start in (0, 2):

            columns = st.columns(2, gap="medium")

            for column, item in zip(
                columns,
                SUGGESTIONS[row_start:row_start + 2]
            ):

                with column:

                    if st.button(
                        f"{item['icon']}  {item['title']}",
                        key=f"sg_{item['key']}"
                    ):

                        queue_prompt(item)


def chatbot_page():

    user = st.session_state.user
    user_id = get_user_id()

    apply_chat_style(
        st.session_state.active_chat_id,
        SUGGESTIONS
    )

    render_sidebar(user, user_id)

    if st.session_state.view == "admin":

        if is_admin(user):
            render_admin_page(user)
            return

        st.session_state.view = "chat"

    # A question queued by the composer or a suggestion card.

    question = st.session_state.pending_question
    st.session_state.pending_question = None

    if question and not st.session_state.active_chat_id:

        # Create the chat without a rerun, so the question is not lost.

        new_chat_id = create_chat(user_id)

        if new_chat_id is None:

            st.error("Could not create a new chat.")
            question = None

        else:

            st.session_state.active_chat_id = new_chat_id
            st.session_state.messages = []

    st.markdown(
        topbar_html(MODEL, st.session_state.pdf_name),
        unsafe_allow_html=True
    )

    # Containers fix the on-screen order: conversation first, composer last,
    # even though streaming output is written after the composer is created.

    chat_area = st.container(key="chat_area")
    composer_area = st.container(key="composer")

    with chat_area:

        if st.session_state.messages:

            for message in st.session_state.messages:

                with st.chat_message(message["role"]):

                    st.markdown(message["content"])

        elif not question:

            render_welcome()

    # Message composer

    with composer_area:

        with st.form(
            "message_form",
            clear_on_submit=True,
            border=False
        ):

            input_col, send_col = st.columns(
                [10, 1.6],
                gap="small",
                vertical_alignment="center"
            )

            with input_col:

                typed_question = st.text_input(
                    "Message My AI Assistant",
                    placeholder="Message My AI Assistant...",
                    label_visibility="collapsed",
                    key="composer_message"
                )

            with send_col:

                send_clicked = st.form_submit_button(
                    "Send  ➤",
                    type="primary"
                )

        st.markdown(COMPOSER_NOTE_HTML, unsafe_allow_html=True)

    if send_clicked and typed_question.strip():

        st.session_state.pending_question = typed_question.strip()
        st.rerun()

    if question:

        generate_response(question, chat_area)
        st.rerun()


# =====================================================
# APPLICATION ENTRY POINT
# =====================================================

if st.session_state.user is None:

    authentication_page()

else:

    chatbot_page()
