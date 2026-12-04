
"""Admin dashboard for My AI Assistant.

Only authenticated, active admins can access this page.
"""

import pandas as pd
import streamlit as st

from psycopg.rows import dict_row

from database import (
    get_connection,
    get_admin_stats,
    get_daily_activity,
    get_top_users,
    admin_list_users,
    admin_count_admins,
    admin_set_role,
    admin_set_active,
    admin_reset_password,
    admin_delete_user,
    admin_list_chats,
    admin_get_chat_messages,
)


# ==========================================
# ADMIN AUTHENTICATION
# ==========================================

def is_admin(user):
    """Verify current admin role and active status in PostgreSQL."""

    if not user or not user.get("user_id"):
        return False

    connection = get_connection()

    if connection is None:
        return False

    try:
        with connection.cursor(row_factory=dict_row) as cursor:

            cursor.execute(
                """
                SELECT role, is_active
                FROM users
                WHERE user_id = %s
                """,
                (user["user_id"],),
            )

            current = cursor.fetchone()

            return bool(
                current
                and current["role"] == "admin"
                and current["is_active"]
            )

    except Exception as exc:
        st.error(f"Could not verify admin access: {exc}")
        return False

    finally:
        connection.close()


# ==========================================
# DATE FORMATTING
# ==========================================

def _format_date(value, with_time=False):

    if not value:
        return "—"

    return value.strftime(
        "%d %b %Y, %I:%M %p"
        if with_time
        else "%d %b %Y"
    )


# ==========================================
# USER ACTIONS
# ==========================================

def _user_actions(user, current_user_id):

    user_id = user["user_id"]
    is_self = user_id == current_user_id

    st.markdown(f"**{user['full_name']}**")

    st.caption(
        f"{user['email']} · Role: {user['role']} · "
        f"Status: {'Active' if user['is_active'] else 'Disabled'}"
    )

    left, right = st.columns(2)

    with left:

        if user["role"] == "admin":

            if st.button(
                "Remove admin role",
                key=f"demote_{user_id}",
                disabled=is_self,
                use_container_width=True,
            ):

                if admin_count_admins() <= 1:

                    st.error(
                        "The last active admin cannot be demoted."
                    )

                elif admin_set_role(user_id, "user"):

                    st.success("Admin role removed.")
                    st.rerun()

        elif st.button(
            "Make admin",
            key=f"promote_{user_id}",
            use_container_width=True,
        ):

            if admin_set_role(user_id, "admin"):

                st.success("User promoted to admin.")
                st.rerun()

    with right:

        if user["is_active"]:

            if st.button(
                "Disable account",
                key=f"disable_{user_id}",
                disabled=is_self,
                use_container_width=True,
            ):

                if (
                    user["role"] == "admin"
                    and admin_count_admins() <= 1
                ):

                    st.error(
                        "The last active admin cannot be disabled."
                    )

                elif admin_set_active(user_id, False):

                    st.success("Account disabled.")
                    st.rerun()

        elif st.button(
            "Enable account",
            key=f"enable_{user_id}",
            use_container_width=True,
        ):

            if admin_set_active(user_id, True):

                st.success("Account enabled.")
                st.rerun()

    # Password reset

    with st.expander("Reset user password"):

        new_password = st.text_input(
            "New password (minimum 8 characters)",
            type="password",
            key=f"reset_password_{user_id}",
        )

        confirm_password = st.text_input(
            "Confirm new password",
            type="password",
            key=f"confirm_password_{user_id}",
        )

        if st.button(
            "Update password",
            key=f"save_password_{user_id}",
        ):

            if len(new_password) < 8:

                st.warning(
                    "Password must contain at least 8 characters."
                )

            elif new_password != confirm_password:

                st.error("Passwords do not match.")

            elif admin_reset_password(user_id, new_password):

                st.success("Password updated successfully.")
                st.rerun()

    # Delete user

    with st.expander("Delete user account"):

        st.warning(
            "This permanently deletes this account and its associated "
            "chat history. This action cannot be undone."
        )

        confirmed = st.checkbox(
            "I understand and want to permanently delete this account.",
            key=f"confirm_delete_{user_id}",
        )

        if st.button(
            "Permanently delete user",
            key=f"delete_user_{user_id}",
            disabled=is_self or not confirmed,
        ):

            if (
                user["role"] == "admin"
                and admin_count_admins() <= 1
            ):

                st.error(
                    "The last active admin cannot be deleted."
                )

            elif admin_delete_user(user_id):

                st.success("User account deleted.")
                st.rerun()

    if is_self:

        st.caption(
            "For security, you cannot disable or delete your own account."
        )


# ==========================================
# USER MANAGEMENT TAB
# ==========================================

def _users_tab(current_user_id):

    st.subheader("Registered users")

    users = admin_list_users("")

    if not users:
        st.info("No registered users found.")
        return

    search = st.text_input(
        "Search users",
        placeholder="Search by name or email...",
        key="admin_user_search",
    )

    filtered = admin_list_users(search)

    if not filtered:
        st.info("No users match your search.")
        return

    rows = [
        {
            "Name": u["full_name"],
            "Email": u["email"],
            "Role": u["role"],
            "Status": "Active" if u["is_active"] else "Disabled",
            "Chats": u["chats"],
            "Messages": u["messages"],
            "Joined": _format_date(u["created_at"]),
            "Last login": _format_date(u["last_login"]),
        }
        for u in filtered
    ]

    df = pd.DataFrame(rows)

    st.dataframe(
        df,
        hide_index=True,
        use_container_width=True,
    )

    st.download_button(
        "⬇️ Export users as CSV",
        data=df.to_csv(index=False).encode("utf-8-sig"),
        file_name="my_ai_assistant_users.csv",
        mime="text/csv",
        use_container_width=False,
    )

    st.divider()

    st.subheader("Manage an account")

    by_id = {
        u["user_id"]: u
        for u in filtered
    }

    selected_id = st.selectbox(
        "Select a user",
        options=list(by_id.keys()),
        format_func=lambda uid: (
            f"{by_id[uid]['full_name']} · "
            f"{by_id[uid]['email']}"
        ),
        key="admin_selected_user",
    )

    with st.container(border=True):

        _user_actions(
            by_id[selected_id],
            current_user_id,
        )


# ==========================================
# CHAT HISTORY TAB
# ==========================================

def _chat_history_tab():

    st.subheader("User chat history")

    st.caption(
        "Admins can review conversations for support and moderation. "
        "Handle users' private messages responsibly."
    )

    users = admin_list_users("")

    user_options = {
        0: "All users"
    }

    user_options.update({
        u["user_id"]: (
            f"{u['full_name']} · {u['email']}"
        )
        for u in users
    })

    selected_user = st.selectbox(
        "Filter by user",
        options=list(user_options.keys()),
        format_func=lambda uid: user_options[uid],
        key="admin_chat_user_filter",
    )

    search = st.text_input(
        "Search chat titles",
        placeholder="Enter a conversation title...",
        key="admin_chat_search",
    )

    chats = admin_list_chats(
        user_id=selected_user or None,
        search_text=search,
    )

    if not chats:
        st.info("No conversations found.")
        return

    chat_map = {
        c["chat_id"]: c
        for c in chats
    }

    selected_chat_id = st.selectbox(
        "Select conversation",
        options=list(chat_map.keys()),
        format_func=lambda cid: (
            f"{chat_map[cid]['chat_title']} · "
            f"{chat_map[cid]['full_name']} · "
            f"{chat_map[cid]['messages']} messages"
        ),
        key="admin_selected_chat",
    )

    chat = chat_map[selected_chat_id]

    st.caption(
        f"User: {chat['full_name']} ({chat['email']}) · "
        f"Created: {_format_date(chat['created_at'], True)} · "
        f"Last updated: {_format_date(chat['updated_at'], True)}"
    )

    messages = admin_get_chat_messages(selected_chat_id)

    if not messages:
        st.info("This conversation has no messages.")
        return

    for msg in messages:

        role = msg["role"]

        with st.chat_message(role):

            st.caption(
                f"{role.title()} · "
                f"{_format_date(msg['created_at'], True)}"
            )

            st.markdown(msg["message_text"])


# ==========================================
# ANALYTICS TAB
# ==========================================

def _analytics_tab():

    st.subheader("Usage analytics")

    stats = get_admin_stats()

    a, b, c = st.columns(3)

    a.metric(
        "New users · 7 days",
        stats.get("new_users_7d", 0),
    )

    b.metric(
        "Messages · 24 hours",
        stats.get("messages_24h", 0),
    )

    c.metric(
        "Total conversations",
        stats.get("total_chats", 0),
    )

    message_rows, signup_rows = get_daily_activity(14)

    days = pd.date_range(
        end=pd.Timestamp.today().normalize(),
        periods=14,
        freq="D",
    )

    activity = pd.DataFrame({
        "Date": days
    })

    if message_rows:

        mdf = pd.DataFrame(message_rows)

        mdf["day"] = pd.to_datetime(mdf["day"])

        activity = activity.merge(
            mdf.rename(
                columns={
                    "day": "Date",
                    "messages": "Messages",
                }
            ),
            on="Date",
            how="left",
        )

    else:

        activity["Messages"] = 0

    if signup_rows:

        sdf = pd.DataFrame(signup_rows)

        sdf["day"] = pd.to_datetime(sdf["day"])

        activity = activity.merge(
            sdf.rename(
                columns={
                    "day": "Date",
                    "signups": "New users",
                }
            ),
            on="Date",
            how="left",
        )

    else:

        activity["New users"] = 0

    for col in ("Messages", "New users"):

        if col not in activity:
            activity[col] = 0

        activity[col] = (
            activity[col]
            .fillna(0)
            .astype(int)
        )

    st.markdown("**Daily activity · Last 14 days**")

    st.line_chart(
        activity.set_index("Date")[
            ["Messages", "New users"]
        ]
    )

    top_users = get_top_users(5)

    st.markdown("**Most active users · User messages**")

    if top_users:

        top_df = pd.DataFrame([
            {
                "Name": u["full_name"],
                "Email": u["email"],
                "User messages": u["messages"],
            }
            for u in top_users
        ])

        st.bar_chart(
            top_df.set_index("Name")
        )

        st.dataframe(
            top_df,
            hide_index=True,
            use_container_width=True,
        )

    else:

        st.info("No user messages available yet.")


# ==========================================
# MAIN ADMIN DASHBOARD
# ==========================================

def render_admin_page(user):
    """Render the admin dashboard."""

    st.markdown(
        """
        <style>
        .stTabs [data-baseweb="tab-list"] {
            gap: 8px;
            border-bottom: 1px solid rgba(148,163,184,.22);
        }

        .stTabs [data-baseweb="tab"] {
            height: 46px;
            padding: 0 18px;
            border-radius: 12px 12px 0 0;
            background: rgba(30, 64, 175, .10);
            font-weight: 650;
        }

        .stTabs [aria-selected="true"] {
            background: rgba(37, 99, 235, .22) !important;
            border-bottom: 2px solid #60A5FA !important;
        }

        [data-testid="stMetric"] {
            background: linear-gradient(
                145deg,
                rgba(30,64,175,.24),
                rgba(15,23,42,.72)
            );
            border: 1px solid rgba(96,165,250,.28);
            border-radius: 16px;
            padding: 16px 18px;
            box-shadow: 0 8px 24px rgba(2,6,23,.16);
        }

        [data-testid="stMetricLabel"] {
            color: #BFDBFE;
            font-weight: 600;
        }

        [data-testid="stMetricValue"] {
            color: #F8FAFC;
            font-weight: 800;
        }

        div[data-testid="stDataFrame"] {
            border: 1px solid rgba(96,165,250,.20);
            border-radius: 14px;
            overflow: hidden;
        }

        div.stButton > button,
        div.stDownloadButton > button {
            border-radius: 10px;
            font-weight: 650;
            border: 1px solid rgba(96,165,250,.35);
            transition: all .18s ease;
        }

        div.stButton > button:hover,
        div.stDownloadButton > button:hover {
            border-color: #60A5FA;
            transform: translateY(-1px);
        }

        div[data-testid="stExpander"] {
            border: 1px solid rgba(96,165,250,.20);
            border-radius: 12px;
        }

        .admin-hero {
            padding: 22px 24px;
            margin: 4px 0 20px 0;
            border: 1px solid rgba(96,165,250,.32);
            border-radius: 18px;
            background:
                radial-gradient(
                    circle at 85% 15%,
                    rgba(59,130,246,.30),
                    transparent 35%
                ),
                linear-gradient(
                    120deg,
                    rgba(15,35,75,.98),
                    rgba(15,23,42,.96)
                );
            box-shadow: 0 12px 30px rgba(2,6,23,.20);
        }

        .admin-hero-title {
            color: #F8FAFC;
            font-size: 27px;
            line-height: 1.2;
            font-weight: 800;
            margin-bottom: 7px;
        }

        .admin-hero-subtitle {
            color: #BFDBFE;
            font-size: 14px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    if not is_admin(user):

        st.error(
            "Access denied. An active admin account is required."
        )

        return

    st.markdown(
        """
        <div class="admin-hero">
            <div class="admin-hero-title">
                🛡️ Admin Control Center
            </div>
            <div class="admin-hero-subtitle">
                Monitor platform activity, manage accounts, review conversations
                and understand how My AI Assistant is being used.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    stats = get_admin_stats()

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Registered users",
        stats.get("total_users", 0),
    )

    c2.metric(
        "Active accounts",
        stats.get("active_users", 0),
    )

    c3.metric(
        "Admin accounts",
        stats.get("admins", 0),
    )

    c4.metric(
        "Total messages",
        stats.get("total_messages", 0),
    )

    tabs = st.tabs([
        "Overview",
        "User Management",
        "Chat History",
        "Analytics",
    ])

    # Overview

    with tabs[0]:

        st.subheader("Platform overview")

        x1, x2, x3 = st.columns(3)

        x1.metric(
            "Total conversations",
            stats.get("total_chats", 0),
        )

        x2.metric(
            "New users · 7 days",
            stats.get("new_users_7d", 0),
        )

        x3.metric(
            "Messages · 24 hours",
            stats.get("messages_24h", 0),
        )

        users = admin_list_users("")

        if users:

            recent = pd.DataFrame([
                {
                    "Name": u["full_name"],
                    "Email": u["email"],
                    "Joined": _format_date(u["created_at"]),
                    "Role": u["role"],
                }
                for u in users[:5]
            ])

            st.markdown("**Recent registrations**")

            st.dataframe(
                recent,
                hide_index=True,
                use_container_width=True,
            )

        top_users = get_top_users(5)

        if top_users:

            st.markdown("**Most active users · User messages**")

            top_df = pd.DataFrame([
                {
                    "Name": u["full_name"],
                    "Messages": u["messages"],
                }
                for u in top_users
            ])

            st.bar_chart(
                top_df.set_index("Name")
            )

    # User management

    with tabs[1]:

        _users_tab(user["user_id"])

    # Chat history

    with tabs[2]:

        _chat_history_tab()

    # Analytics

    with tabs[3]:

        _analytics_tab()
