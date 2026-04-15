# summary_page.py
import streamlit as st
import pandas as pd
import plotly.express as px
from utils.firebase_utils import get_expenses, safe_get_profile, get_weekly_plan
import calendar, datetime

def summary_page():
    st.title("📊 Summary & Dashboard")
    user = st.session_state.get("user")
    if not user:
        st.warning("⚠ Please login first.")
        return
    uid = user  # now user is just the email

    data = get_expenses(uid)
    if not data:
        st.info("No expenses yet.")
        return

    df = pd.DataFrame(data)
    if "date" not in df:
        st.warning("⚠ No valid expense dates found.")
        return
    df['date'] = pd.to_datetime(df['date'])

    profile = safe_get_profile(uid) or {}
    weekly_plan = get_weekly_plan(uid) or {}

    total_spent = df['amount'].sum()
    st.metric("Total Spent", f"₹{total_spent:,.0f}")

    fig = px.pie(df, values="amount", names="category", title="Category-wise")
    st.plotly_chart(fig, use_container_width=True)

    # Last 30 days bar chart
    daily = df.groupby(df['date'].dt.date)['amount'].sum().reset_index().rename(columns={'date':'day'})
    daily['day'] = pd.to_datetime(daily['day'])
    st.subheader("Daily Spend (last 30 days)")
    last_30 = daily[daily['day'] >= (pd.Timestamp.today() - pd.Timedelta(days=30))]
    if not last_30.empty:
        st.bar_chart(last_30.set_index('day'))

    # Calendar
    st.subheader("Calendar View (red = overspent)")
    today = datetime.date.today()
    year = st.selectbox("Year", [today.year-1, today.year, today.year+1], index=1, key='cal_year')
    month = st.selectbox("Month", list(range(1,13)), index=today.month-1, key='cal_month')

    _, num_days = calendar.monthrange(year, month)
    day_totals = {}
    for d in range(1, num_days+1):
        dd = datetime.date(year, month, d)
        s = df[df['date'].dt.date == dd]['amount'].sum()
        day_totals[d] = float(s or 0.0)

    def budget_for_date(d: datetime.date):
        weekday = d.strftime('%A')
        plan_for_day = weekly_plan.get(weekday, {}) if weekly_plan else {}
        if plan_for_day:
            try:
                return sum([float(v or 0) for v in plan_for_day.values()])
            except:
                return None
        avail = profile.get('available_for_variable')
        if avail:
            return float(avail)/30.0
        return None

    cal_html = '<table style="border-collapse: collapse; width: 100%;">'
    cal_html += '<tr>' + ''.join([f'<th style="padding:4px;">{wd}</th>' for wd in ['Mon','Tue','Wed','Thu','Fri','Sat','Sun']]) + '</tr>'
    month_cal = calendar.monthcalendar(year, month)
    for week in month_cal:
        cal_html += '<tr>'
        for day in week:
            if day == 0:
                cal_html += '<td style="padding:6px; border:1px solid #eee; background:#f9f9f9;"></td>'
            else:
                ddate = datetime.date(year, month, day)
                spent = day_totals.get(day, 0.0)
                bud = budget_for_date(ddate)
                color = "#070b07"  # green-ish
                if bud is not None and spent > bud:
                    color = '#ffd6d6'  # red-ish
                tooltip = f"Spent: ₹{spent:.2f}" + (f" | Budget: ₹{bud:.2f}" if bud else "")
                cal_html += f'<td style="padding:6px; border:1px solid #ddd; background:{color}; vertical-align: top;">'
                cal_html += f'<div title="{tooltip}"><strong>{day}</strong><br/>₹{spent:.0f}</div></td>'
        cal_html += '</tr>'
    cal_html += '</table>'
    st.markdown(cal_html, unsafe_allow_html=True)

    sel_date = st.date_input("Select date to view transactions", value=datetime.date.today(), key='inspect_date')
    sel_rows = df[df['date'].dt.date == sel_date]
    if sel_rows.empty:
        st.info("No transactions on this date.")
    else:
        st.subheader(f"Transactions on {sel_date.isoformat()}")
        st.dataframe(sel_rows[['date','category','amount','description']].sort_values(by='date'))
