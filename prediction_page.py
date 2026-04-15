import streamlit as st
import pandas as pd
from utils.firebase_utils import expenses_col, weekly_plan_ref
from sklearn.ensemble import RandomForestRegressor
import numpy as np
import datetime
import plotly.express as px

def prediction_page():
    st.title("📈 Smart Spending Prediction")

    if "user" not in st.session_state or st.session_state["user"] is None:
        st.warning("⚠ Please setup profile first.")
        return

    uid = st.session_state["user"]

    # ---- Load historical expenses ----
    docs = expenses_col(uid).stream()
    data = [d.to_dict() for d in docs]

    if not data:
        st.info("No expenses found for prediction.")
        return

    df = pd.DataFrame(data)
    df['date'] = pd.to_datetime(df['date'])

    # Handle outliers: cap extreme amounts to 3x median
    median_amount = df['amount'].median()
    df['amount'] = df['amount'].clip(upper=3 * median_amount)

    # ---- Feature engineering ----
    df['weekday'] = df['date'].dt.weekday
    df['month'] = df['date'].dt.month
    min_date = df['date'].min()
    df['day_num'] = (df['date'] - min_date).dt.days

    # ---- Future 7 days ----
    future_days = [datetime.date.today() + datetime.timedelta(days=i) for i in range(7)]
    future_day_nums = [(pd.Timestamp(d) - min_date).days for d in future_days]
    future_weekdays = [d.weekday() for d in future_days]
    future_months = [d.month for d in future_days]

    X_future = pd.DataFrame({
        "day_num": future_day_nums,
        "weekday": future_weekdays,
        "month": future_months
    })

    # ---- Train model per category ----
    categories = df['category'].unique() if 'category' in df.columns else ['Total']
    pred_total = np.zeros(len(future_days))
    pred_df = pd.DataFrame({'Date': future_days})

    for cat in categories:
        if cat == 'Total':
            df_cat = df.copy()
        else:
            df_cat = df[df['category'] == cat]

        if df_cat.empty:
            continue

        daily_cat = df_cat.groupby(['day_num', 'weekday', 'month'])['amount'].sum().reset_index()
        X = daily_cat[['day_num', 'weekday', 'month']]
        y = daily_cat['amount']

        # ---- Random Forest ----
        model = RandomForestRegressor(n_estimators=200, random_state=42)
        model.fit(X, y)

        cat_pred = model.predict(X_future)
        pred_total += cat_pred
        if cat != 'Total':
            pred_df[cat] = cat_pred

    pred_df['Predicted Spend'] = pred_total

    # ---- Include weekly plans ----
    weekly_doc = weekly_plan_ref(uid).get()
    weekly_plans = weekly_doc.to_dict() if weekly_doc.exists else {}
    planned_costs = []

    for d in future_days:
        d_str = d.isoformat()
        planned_cost = weekly_plans.get(d_str, {}).get('cost', 0)
        planned_costs.append(planned_cost)

    pred_df['Planned Spend'] = planned_costs
    pred_df['Total Predicted'] = pred_df['Predicted Spend'] + pred_df['Planned Spend']

    # ---- Insights ----
    total_pred = pred_df['Total Predicted'].sum()
    avg_pred = pred_df['Total Predicted'].mean()

    st.subheader("📊 Next 7 Days Prediction (with weekly plans)")
    st.dataframe(pred_df.style.format({
        'Predicted Spend': '₹{:.2f}',
        'Planned Spend': '₹{:.2f}',
        'Total Predicted': '₹{:.2f}'
    }))
    st.markdown("ℹ️ Table shows your predicted spending for each day, broken down into **predicted from past habits** and **planned activities**.")

    # ---- Plotly Line Chart (colored) ----
    fig = px.line(
        pred_df,
        x='Date',
        y=['Predicted Spend', 'Planned Spend', 'Total Predicted'],
        labels={'value': 'Amount (₹)', 'variable': 'Type'},
        title='Next 7 Days Spending Prediction',
        color_discrete_map={
            'Predicted Spend': 'blue',
            'Planned Spend': 'orange',
            'Total Predicted': 'green'
        }
    )
    st.plotly_chart(fig, use_container_width=True)

    st.bar_chart(pred_df.set_index('Date')['Total Predicted'])
    st.markdown("📊 Each bar shows your **total predicted spending** for that day. Taller bars = higher spending → days to watch out for.")

    # ---- High-spending alerts ----
    high_thresh = avg_pred * 1.5
    high_days = pred_df[pred_df['Total Predicted'] > high_thresh]
    if not high_days.empty:
        st.warning("⚠ High-spending days predicted:")
        for _, row in high_days.iterrows():
            st.markdown(f"- **{row['Date']}** : ₹{row['Total Predicted']:.2f}")
        st.markdown("💡 These days are above your average spending. Try cutting optional costs here.")

    # ---- Historical category chart ----
    if 'category' in df.columns:
        st.subheader("📊 Historical Category Insights")
        category_sum = df.groupby('category')['amount'].sum()
        st.bar_chart(category_sum)
        st.markdown("📌 This chart shows **where your money went so far**. Taller bars = categories you spend most on (e.g., Food, Rent, Transport).")
